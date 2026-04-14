"""
AGENT 1: BRANDING AGENT
Role: Strategist and Brand Guardian

Sunday: Generates the weekly campaign brief from the calendar, Intelligence flags,
and last week's Reporting summary. Saves to briefs/week-X-brief.md.
Awaits Lue's approval via approve_brief.py before Content can run on Monday.

Post days: Audits Content agent output against brand rules. Sets status to
'ready' or 'needs_revision' in outputs/YYYY-MM-DD/status.json.

Run: python3 -m agents.branding_agent
"""

import os
import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))
logger = logging.getLogger(__name__)


class BrandingAgent:

    MODEL = "claude-sonnet-4-6"

    def __init__(self, date_override: str | None = None):
        self.client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self.now_eat = datetime.now(EAT)
        self.date_str = date_override if date_override else self.now_eat.strftime("%Y-%m-%d")
        self._setup_logging()

        self.brand_rules = Path("config/brand_rules.md").read_text()
        self.audience_profiles = Path("config/audience_profiles.md").read_text()
        self.today = self._load_today_calendar()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _setup_logging(self):
        Path("logs").mkdir(exist_ok=True)
        handler = logging.FileHandler(Path("logs") / f"{self.date_str}.log")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(console)

    def _load_today_calendar(self) -> dict:
        df = pd.read_csv("data/blueskey_calendar.csv")
        rows = df[df["date"] == self.date_str]
        return rows.iloc[0].to_dict() if not rows.empty else {}

    def _load_week_calendar(self, week_num: int) -> list[dict]:
        df = pd.read_csv("data/blueskey_calendar.csv")
        rows = df[df["week"] == week_num]
        return rows.to_dict(orient="records")

    def _load_intelligence_flags(self, days_back: int = 7) -> str:
        intel_dir = Path("intelligence")
        if not intel_dir.exists():
            return "No Intelligence flags found."
        cutoff = self.now_eat - timedelta(days=days_back)
        flags = []
        for f in sorted(intel_dir.glob("*.md")):
            try:
                file_date = datetime.strptime(f.name[:10], "%Y-%m-%d").replace(tzinfo=EAT)
                if file_date >= cutoff:
                    flags.append(f.read_text())
            except ValueError:
                continue
        return "\n\n---\n\n".join(flags) if flags else "No Intelligence flags this week."

    def _load_last_reporting_summary(self) -> str:
        reports_dir = Path("reports")
        if not reports_dir.exists():
            return "No Reporting summary available — this is Week 1."
        reports = sorted(reports_dir.glob("week-*-report.md"))
        if not reports:
            return "No Reporting summary available — this is Week 1."
        return reports[-1].read_text()

    # ------------------------------------------------------------------
    # Weekly brief generator (Mondays only)
    # ------------------------------------------------------------------

    def generate_weekly_brief(self) -> str:
        week_num = int(self.today.get("week", 1))
        week_rows = self._load_week_calendar(week_num)
        intel_flags = self._load_intelligence_flags()
        reporting_summary = self._load_last_reporting_summary()

        # Build the week schedule for the prompt
        post_days = [r for r in week_rows if str(r.get("profession", "")).strip().lower() != "rest day"]
        schedule_lines = []
        for r in post_days:
            schedule_lines.append(
                f"  Day {r['day']} ({r['date']}) — {r['profession']} — Phase: {r['phase']} — Format: {r['format']}"
            )
        schedule_text = "\n".join(schedule_lines)

        # Date range for the week
        dates = [r["date"] for r in week_rows if r.get("date")]
        date_range = f"{dates[0]} to {dates[-1]}" if dates else f"Week {week_num}"

        prompt = f"""You are the Branding Agent for Blueskey AI — an AI training startup based in Nairobi, Kenya, founded by Lucy Mureithi (Lue).

Your job is to produce this week's campaign brief. The brief directs the Content agent and is reviewed by Lue before anything is produced.

BRAND RULES:
{self.brand_rules}

AUDIENCE PROFILES:
{self.audience_profiles}

THIS WEEK'S CALENDAR:
Week {week_num} | {date_range}
Post days:
{schedule_text}

LAST WEEK'S REPORTING SUMMARY:
{reporting_summary}

INTELLIGENCE FLAGS THIS WEEK:
{intel_flags}

Produce the campaign brief in EXACTLY this format — no deviations:

WEEK {week_num} CAMPAIGN BRIEF — {date_range}

THEME: [One sentence — the single idea this week hangs on]
NARRATIVE ARC: [What the viewer experiences across the week — how does Monday connect to Saturday?]
BARRIER TO DISSOLVE: [Which barrier this week addresses — reference the calendar's barrier column]

AUDIENCE ROTATION:
[List each post day, profession, and date — pull directly from the calendar]

CHANNEL INSTRUCTIONS:
- TikTok: [Format — video/carousel, target length, energy direction for this week]
- LinkedIn: [Format — short post/carousel, tone direction for this week]

HOOK ENERGY THIS WEEK: [Describe the opening energy — provocative / warm / challenging / wonder-driven etc. Be specific about what "feels like" for this week]

BRAND REMINDERS: [Any issues from last week's Reporting summary worth flagging. If Week 1, write: No prior week data — focus on establishing voice.]
INTELLIGENCE TO FACTOR IN: [Summarise the most relevant Intelligence flags. If none flagged, write: No flags this week.]

APPROVED BY LUE: [ ] Yes [ ] Needs revision

RULES:
- Never override the calendar — pull audience rotation directly from the CSV data above
- If Reporting flagged an underperforming series, include it under BRAND REMINDERS — do not change the calendar
- If Intelligence has a BREAKING or THIS_WEEK item, include it under INTELLIGENCE TO FACTOR IN with a one-line recommendation for Lue
- Be specific and directive — the Content agent reads this before writing anything"""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        brief = message.content[0].text.strip()

        # Ensure approval checkbox is always present at the end
        if "APPROVED BY LUE" not in brief:
            brief += "\n\nAPPROVED BY LUE: [ ] Yes [ ] Needs revision"

        # Save to briefs/
        Path("briefs").mkdir(exist_ok=True)
        brief_path = Path("briefs") / f"week-{week_num}-brief.md"
        brief_path.write_text(brief)
        logger.info(f"Weekly brief saved: {brief_path}")
        return brief

    # ------------------------------------------------------------------
    # Brand auditor (post days — runs after Content)
    # ------------------------------------------------------------------

    def audit_content_output(self) -> dict:
        output_dir = Path("outputs") / self.date_str
        if not output_dir.exists():
            logger.warning(f"No content output found for {self.date_str}. Nothing to audit.")
            return {"status": "no_content", "flags": []}

        # Read all three output files
        tiktok = (output_dir / "tiktok_script.md").read_text() if (output_dir / "tiktok_script.md").exists() else ""
        linkedin = (output_dir / "linkedin_post.md").read_text() if (output_dir / "linkedin_post.md").exists() else ""
        canva = (output_dir / "canva_brief.md").read_text() if (output_dir / "canva_brief.md").exists() else ""

        profession = str(self.today.get("profession", ""))
        phase = str(self.today.get("phase", ""))
        is_saturday = profession.strip().lower() == "all professions"

        prompt = f"""You are the Brand Auditor for Blueskey AI.

Review the content below against the Blueskey AI brand rules. Be strict — this content goes to Lue for final approval and must be ready to post.

BRAND RULES:
{self.brand_rules}

TODAY'S CONTEXT:
- Date: {self.date_str}
- Profession: {profession}
- Week phase: {phase}
- Saturday post (Swahili required): {is_saturday}

CONTENT TO AUDIT:

--- TIKTOK SCRIPT ---
{tiktok}

--- LINKEDIN POST ---
{linkedin}

--- CANVA BRIEF ---
{canva}

QUALITY CHECKLIST — check every item:
1. Hook names a specific profession — never generic
2. Exercise uses a real, named AI tool (must say "Claude" not "an AI tool" or "AI")
3. CTA comes from the CTA framework — never "let me know your thoughts" or equivalent
4. Voice matches Lue — warm, direct, slightly ahead of the viewer
5. No passive voice anywhere
6. No corporate language (leverage, synergise, ecosystem, stakeholder alignment, etc.)
7. Content matches the week phase energy ({phase})
8. Saturday posts include at least one Swahili sentence (only applies if Saturday: {is_saturday})
9. #BlueskeyAI is spelled correctly wherever it appears
10. Content is complete and ready-to-post — not a draft, no placeholders

Return a JSON object in this exact structure:
{{
  "result": "PASS" or "FAIL",
  "flags": [
    {{
      "item": "checklist item number and name",
      "file": "tiktok_script / linkedin_post / canva_brief",
      "issue": "specific description of what is wrong",
      "fix": "specific suggested fix"
    }}
  ],
  "summary": "One sentence overall verdict"
}}

If all items pass, return "result": "PASS" and an empty "flags" array.
Return valid JSON only — no markdown, no extra text."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = message.content[0].text.strip()
        try:
            import re
            cleaned = re.sub(r"```json\n?|\n?```", "", raw).strip()
            audit_result = json.loads(cleaned)
        except (json.JSONDecodeError, ValueError):
            logger.warning(f"Could not parse audit response as JSON. Raw: {raw[:300]}")
            audit_result = {"result": "FAIL", "flags": [], "summary": "Audit response could not be parsed."}

        # Determine content status
        passed = audit_result.get("result", "FAIL") == "PASS"
        status = "ready" if passed else "needs_revision"

        # Write status.json to output folder
        status_data = {
            "date": self.date_str,
            "status": status,
            "audit_result": audit_result.get("result"),
            "flags": audit_result.get("flags", []),
            "summary": audit_result.get("summary", ""),
        }
        (output_dir / "status.json").write_text(json.dumps(status_data, indent=2))

        # Write human-readable audit report to briefs/
        Path("briefs").mkdir(exist_ok=True)
        audit_md = self._format_audit_report(audit_result, status)
        audit_path = Path("briefs") / f"{self.date_str}-audit.md"
        audit_path.write_text(audit_md)

        if passed:
            logger.info(f"Brand audit PASSED — content marked ready. ({audit_path.name})")
        else:
            flag_count = len(audit_result.get("flags", []))
            logger.warning(f"Brand audit FAILED — {flag_count} issue(s) found. Content marked needs_revision. ({audit_path.name})")

        return status_data

    def _format_audit_report(self, audit_result: dict, status: str) -> str:
        lines = [
            f"BRAND AUDIT — {self.date_str}",
            f"RESULT: {audit_result.get('result', 'FAIL')}",
            f"CONTENT STATUS: {status.upper()}",
            f"SUMMARY: {audit_result.get('summary', '')}",
            "",
        ]
        flags = audit_result.get("flags", [])
        if flags:
            lines.append("FLAGS:")
            for f in flags:
                lines.append(f"  [{f.get('file', '')}] {f.get('item', '')}")
                lines.append(f"  Issue: {f.get('issue', '')}")
                lines.append(f"  Fix:   {f.get('fix', '')}")
                lines.append("")
        else:
            lines.append("No issues found. All checklist items passed.")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Main daily run
    # ------------------------------------------------------------------

    def run_daily(self) -> dict:
        logger.info(f"=== Branding Agent — Daily Run — {self.date_str} ===")

        is_sunday = self.now_eat.weekday() == 6
        is_rest = str(self.today.get("profession", "")).strip().lower() == "rest day"

        result = {"date": self.date_str, "brief_generated": False, "audit": None}

        if is_sunday:
            logger.info("Sunday detected — generating weekly brief.")
            self.generate_weekly_brief()
            result["brief_generated"] = True

        if not is_rest:
            logger.info("Post day — auditing content output.")
            audit = self.audit_content_output()
            result["audit"] = audit

        logger.info(f"=== Branding Agent complete ===")
        return result


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    agent = BrandingAgent()
    result = agent.run_daily()

    if result.get("brief_generated"):
        week_num = agent.today.get("week", "?")
        print(f"\nWeekly brief saved: briefs/week-{week_num}-brief.md")
        print("Run 'python3 approve_brief.py' to approve it before Content runs.")

    if result.get("audit"):
        audit = result["audit"]
        print(f"\nBrand audit: {audit.get('audit_result')} — Content status: {audit.get('status').upper()}")
        if audit.get("flags"):
            print("Flags:")
            for f in audit["flags"]:
                print(f"  [{f.get('file')}] {f.get('issue')}")
