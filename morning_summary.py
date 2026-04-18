"""
MORNING SUMMARY
Compiles a single morning briefing for Lue: today's schedule, content status,
brief approval, intelligence flags, and weekly snapshot.

Runs after all agents have completed (final step in daily sequence).
Output saved to logs/YYYY-MM-DD-morning-summary.txt and sent via email.

HOW TO SET UP GMAIL EMAIL DELIVERY:
  1. Go to myaccount.google.com
  2. Security → 2-Step Verification → App Passwords
  3. Generate one for "Mail" and paste it into .env as GMAIL_APP_PASSWORD
  4. Never use your real Gmail password here — App Password only

Run: python3 morning_summary.py
"""

import json
import logging
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))
logger = logging.getLogger(__name__)


class MorningSummary:

    def __init__(self, date_override: str | None = None):
        self.now_eat = datetime.now(EAT)
        self.date_str = date_override if date_override else self.now_eat.strftime("%Y-%m-%d")
        self._setup_logging()
        self.today = self._load_today_calendar()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _setup_logging(self):
        Path("logs").mkdir(exist_ok=True)
        log_file = Path("logs") / f"{self.date_str}.log"
        handler = logging.FileHandler(log_file)
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(console)

    def _load_today_calendar(self) -> dict:
        df = pd.read_csv("data/blueskey_calendar.csv")
        rows = df[df["date"] == self.date_str]
        if rows.empty:
            return {}
        return rows.iloc[0].to_dict()

    # ------------------------------------------------------------------
    # Data gathering
    # ------------------------------------------------------------------

    def _is_rest_day(self) -> bool:
        return str(self.today.get("profession", "")).strip().lower() == "rest day"

    def _brief_approval_status(self) -> tuple[bool, str]:
        """Returns (is_approved, week_label)."""
        week_num = self.today.get("week", "?")
        approval_path = Path("briefs") / f"week-{week_num}-approval.json"
        return approval_path.exists(), f"Week {week_num}"

    def _content_status(self) -> dict:
        """Returns content production status for today."""
        output_dir = Path("outputs") / self.date_str
        if not output_dir.exists():
            return {"status": "not_produced", "files": [], "output_dir": str(output_dir)}

        files = [f for f in ["tiktok_script.md", "linkedin_copy_brief.md"] if (output_dir / f).exists()]

        audit = None
        status_json = output_dir / "status.json"
        if status_json.exists():
            try:
                audit = json.loads(status_json.read_text())
            except Exception:
                pass

        return {
            "status": "produced" if files else "not_produced",
            "files": files,
            "audit": audit,
            "output_dir": str(output_dir),
        }

    def _intelligence_flags(self) -> list[dict]:
        """Returns today's intelligence flags."""
        intel_dir = Path("intelligence")
        if not intel_dir.exists():
            return []

        flags = []
        for path in sorted(intel_dir.glob(f"{self.date_str}-*.md")):
            score = None
            for line in path.read_text().splitlines()[:5]:
                if "score" in line.lower() and "/" in line:
                    try:
                        score = line.split(":")[-1].strip()
                    except Exception:
                        pass
            flags.append({"slug": path.stem[len(self.date_str) + 1:], "score": score})

        return flags

    def _content_files_text(self) -> str:
        """Return the full text of today's TikTok script and LinkedIn post, if they exist."""
        output_dir = Path("outputs") / self.date_str
        sections = []

        for filename, label in [
            ("tiktok_script.md", "TIKTOK SCRIPT"),
            ("linkedin_copy_brief.md", "LINKEDIN COPY BRIEF"),
        ]:
            path = output_dir / filename
            if path.exists():
                sections.append(f"{label}\n{'-' * len(label)}\n{path.read_text().strip()}")

        return "\n\n".join(sections)

    def _is_monday(self) -> bool:
        return self.now_eat.weekday() == 0

    def _is_friday(self) -> bool:
        return self.now_eat.weekday() == 4

    def _linkedin_signals_text(self) -> str | None:
        """Read today's LinkedIn signals file if it exists. Returns None if missing."""
        path = Path("intelligence") / f"{self.date_str}-linkedin-signals.md"
        if not path.exists():
            return None
        return path.read_text().strip()

    def _is_sunday(self) -> bool:
        return self.now_eat.weekday() == 6

    def _weekly_summary_text(self) -> str | None:
        """Read reports/weekly_summary.md if it exists. Returns None if not found."""
        path = Path("reports") / "weekly_summary.md"
        if not path.exists():
            return None
        return path.read_text().strip()

    def _weekly_snapshot(self) -> dict:
        """Counts produced/posted days so far this week."""
        week_num = self.today.get("week", "")
        if not week_num:
            return {}

        try:
            df = pd.read_csv("data/blueskey_calendar.csv")
            week_rows = df[df["week"] == int(week_num)]
        except Exception:
            return {}

        post_days = week_rows[~week_rows["profession"].str.strip().str.lower().eq("rest day")]
        produced = 0
        posted = 0

        for _, row in post_days.iterrows():
            d = str(row.get("date", ""))
            if d <= self.date_str:
                output_dir = Path("outputs") / d
                if output_dir.exists() and any(output_dir.glob("*.md")):
                    produced += 1
                if str(row.get("status", "")).strip().lower() == "posted":
                    posted += 1

        return {
            "week": week_num,
            "total_post_days": len(post_days),
            "produced_so_far": produced,
            "posted_so_far": posted,
        }

    # ------------------------------------------------------------------
    # Compile summary
    # ------------------------------------------------------------------

    def compile(self) -> str:
        date_obj = datetime.fromisoformat(self.date_str).replace(tzinfo=EAT)
        day_name = date_obj.strftime("%A")
        date_formatted = date_obj.strftime("%-d %B %Y")

        lines = []
        lines.append("=" * 51)
        lines.append("BLUESKEY AI — MORNING BRIEFING")
        lines.append(f"{day_name}, {date_formatted}")
        lines.append("=" * 51)

        # --- Today at a glance ---
        lines.append("")
        lines.append("TODAY AT A GLANCE")
        lines.append("-" * 17)

        if not self.today:
            lines.append("No calendar row found for today.")
        else:
            t = self.today
            lines.append(f"Week:       {t.get('week', '?')}  |  Phase: {t.get('phase', '?')}")
            if self._is_rest_day():
                lines.append("Scheduled:  Rest day — no post today")
            else:
                lines.append(f"Scheduled:  {t.get('profession', '?')}")
                lines.append(f"Format:     {t.get('format', '?')}")
                lines.append(f"Layer:      {t.get('layer', '?')}")
                lines.append(f"CTA:        {t.get('cta', '?')}")

        # --- Brief status ---
        lines.append("")
        lines.append("BRIEF STATUS")
        lines.append("-" * 12)
        approved, week_label = self._brief_approval_status()
        if approved:
            lines.append(f"{week_label} brief: APPROVED")
        else:
            lines.append(
                f"{week_label} brief: NOT YET APPROVED — run approve_brief.py to unblock content"
            )

        # --- Content status (post days only) ---
        if self.today and not self._is_rest_day():
            lines.append("")
            lines.append("CONTENT STATUS")
            lines.append("-" * 14)
            cs = self._content_status()
            if cs["status"] == "produced":
                lines.append("Status:  Produced")
                for f in cs["files"]:
                    lines.append(f"  {cs['output_dir']}/{f}")
                if cs.get("audit"):
                    audit = cs["audit"]
                    lines.append(f"Audit:   {audit.get('audit_result', 'N/A')} — {audit.get('summary', '')}")
                    flags = audit.get("flags", [])
                    if flags:
                        lines.append(f"Flags ({len(flags)}):")
                        for flag in flags:
                            lines.append(
                                f"  [{flag.get('file', '')}] {flag.get('item', '')} — {flag.get('issue', '')}"
                            )
            else:
                lines.append("Status:  Not yet produced")
                if not approved:
                    lines.append("         (blocked — brief not approved)")

        # --- Intelligence flags ---
        lines.append("")
        lines.append("INTELLIGENCE FLAGS")
        lines.append("-" * 18)
        flags = self._intelligence_flags()
        if flags:
            lines.append(f"{len(flags)} flag(s) written today:")
            for flag in flags:
                score_str = f"  (score: {flag['score']})" if flag["score"] else ""
                lines.append(f"  - {flag['slug']}{score_str}")
        else:
            lines.append("No intelligence flags written today.")

        # --- LinkedIn opportunities (Mondays only) ---
        if self._is_monday():
            linkedin_text = self._linkedin_signals_text()
            if linkedin_text:
                lines.append("")
                lines.append("LINKEDIN OPPORTUNITIES THIS WEEK")
                lines.append("-" * 32)
                lines.append(linkedin_text)

        # --- Weekly snapshot ---
        snap = self._weekly_snapshot()
        if snap:
            lines.append("")
            lines.append(f"WEEK {snap['week']} SNAPSHOT")
            lines.append("-" * 16)
            lines.append(f"Produced so far:  {snap['produced_so_far']} / {snap['total_post_days']} post days")
            lines.append(f"Posted so far:    {snap['posted_so_far']} / {snap['total_post_days']} post days")

        # --- IP extract reminder (Fridays only) ---
        if self._is_friday():
            lines.append("")
            lines.append("IP EXTRACT — check ip/weekly_extracts.md for this week's framework insight.")

        # --- This week at a glance (Sundays only) ---
        if self._is_sunday():
            lines.append("")
            lines.append("THIS WEEK AT A GLANCE")
            lines.append("-" * 21)
            weekly_text = self._weekly_summary_text()
            if weekly_text:
                lines.append(weekly_text)
            else:
                lines.append("weekly_summary.md not found — Reporting Agent may not have run yet.")

        lines.append("")
        lines.append("=" * 51)

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Email delivery
    # ------------------------------------------------------------------

    def send_email(self, subject: str, body: str) -> None:
        sender = os.environ.get("GMAIL_SENDER")
        password = os.environ.get("GMAIL_APP_PASSWORD")
        recipient = os.environ.get("GMAIL_RECIPIENT")

        if not all([sender, password, recipient]):
            logger.warning(
                "Email skipped — GMAIL_SENDER, GMAIL_APP_PASSWORD, or GMAIL_RECIPIENT missing from .env"
            )
            return

        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = recipient
            msg.set_content(body)

            with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.login(sender, password)
                smtp.send_message(msg)

            logger.info(f"Morning summary emailed to {recipient}")
        except Exception as e:
            logger.error(f"Email delivery failed — {e}")

    # ------------------------------------------------------------------
    # Main run
    # ------------------------------------------------------------------

    def run(self) -> dict:
        logger.info(f"=== Morning Summary — {self.date_str} ===")

        summary_text = self.compile()

        # Print to terminal
        print(summary_text)

        # Save to file
        summary_path = Path("logs") / f"{self.date_str}-morning-summary.txt"
        summary_path.write_text(summary_text)
        logger.info(f"Morning summary saved to {summary_path}")

        # Send email — append full content files inline so they are readable from the inbox
        day_name = self.now_eat.strftime("%A")
        date_formatted = self.now_eat.strftime("%-d %B")
        subject = f"Blueskey AI — {day_name} {date_formatted} Morning Briefing"

        content_text = self._content_files_text()
        if content_text:
            email_body = (
                summary_text
                + "\n\n"
                + "=" * 51
                + "\nCONTENT — READY TO REVIEW\n"
                + "=" * 51
                + "\n\n"
                + content_text
            )
        else:
            email_body = summary_text

        self.send_email(subject, email_body)

        return {"date": self.date_str, "summary_path": str(summary_path)}


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    ms = MorningSummary()
    result = ms.run()
    print(f"\nSummary saved to: {result['summary_path']}")
