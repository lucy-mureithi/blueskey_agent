"""
AGENT 3: REPORTING AGENT
Role: Analyst and Memory

Runs daily after Content and Branding agents:
  - Logs today's planned vs produced status to reports/daily/YYYY-MM-DD.md
  - Scans inbox/ for TikTok analytics screenshots → extracts metrics via vision API
  - Sundays: generates full weekly report → reports/week-X-report.md
    (feeds directly into Branding Agent's next Monday brief)

Lue feeds in metrics by dropping TikTok screenshot files into inbox/.
Lue marks content as posted by adding "posted": true to outputs/YYYY-MM-DD/status.json,
or by running: python3 mark_posted.py YYYY-MM-DD

Run: python3 -m agents.reporting_agent
"""

import base64
import json
import logging
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))
logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


class ReportingAgent:

    MODEL = "claude-sonnet-4-6"

    def __init__(self, date_override: str | None = None):
        self.client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self.now_eat = datetime.now(EAT)
        self.date_str = date_override if date_override else self.now_eat.strftime("%Y-%m-%d")
        self._setup_logging()
        self.today = self._load_today_calendar()
        self.week_num = int(self.today.get("week", 1)) if self.today else 1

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
        return df[df["week"] == week_num].to_dict(orient="records")

    # ------------------------------------------------------------------
    # Daily log
    # ------------------------------------------------------------------

    def log_daily(self) -> dict:
        """Record today's planned vs produced content status."""
        Path("reports/daily").mkdir(parents=True, exist_ok=True)

        if not self.today:
            log_data = {
                "date": self.date_str,
                "planned": "No calendar entry",
                "content_status": "no_calendar_entry",
                "posted": "no",
                "notes": "Date not found in blueskey_calendar.csv",
            }
            self._write_daily_log(log_data)
            return log_data

        profession = str(self.today.get("profession", "")).strip()
        day_num = self.today.get("day", "?")
        series = str(self.today.get("what_you_say", "")).strip()[:60]  # short label
        is_rest = profession.lower() == "rest day"

        if is_rest:
            log_data = {
                "date": self.date_str,
                "planned": f"Day {day_num} — Rest Day",
                "content_status": "rest_day",
                "posted": "n/a",
                "notes": "Scheduled rest day — no content produced",
            }
            self._write_daily_log(log_data)
            logger.info(f"Daily log: rest day — {self.date_str}")
            return log_data

        # Check what the Content agent produced
        output_dir = Path("outputs") / self.date_str
        status_file = output_dir / "status.json"
        tiktok_file = output_dir / "tiktok_script.md"

        content_status = "not_produced"
        posted = "not yet"
        audit_result = None
        notes_parts = []

        if output_dir.exists() and tiktok_file.exists():
            content_status = "produced"

        if status_file.exists():
            try:
                status_data = json.loads(status_file.read_text())
                audit_result = status_data.get("audit_result", "")
                # Lue can add "posted": true to status.json manually
                if status_data.get("posted") is True:
                    posted = "yes"
                if audit_result == "FAIL":
                    flag_count = len(status_data.get("flags", []))
                    notes_parts.append(f"Brand audit FAILED ({flag_count} flag(s)) — needs revision before posting")
                elif audit_result == "PASS":
                    notes_parts.append("Brand audit PASSED — ready for Lue review")
                if status_data.get("status") == "needs_revision":
                    content_status = "needs_revision"
            except (json.JSONDecodeError, ValueError):
                notes_parts.append("status.json could not be parsed")
        else:
            notes_parts.append("No status.json — Branding audit may not have run yet")

        if not output_dir.exists():
            content_status = "not_produced"
            notes_parts.append("No output folder found — Content Agent may not have run")

        engagement = self._load_engagement(output_dir)

        log_data = {
            "date": self.date_str,
            "planned": f"Day {day_num} — {profession} — {series}",
            "content_status": content_status,
            "posted": posted,
            "notes": "; ".join(notes_parts) if notes_parts else "—",
            "engagement": engagement,
        }
        self._write_daily_log(log_data)
        logger.info(f"Daily log written: {self.date_str} | status={content_status} | posted={posted}")
        if engagement:
            logger.info(f"  Engagement data logged: {len(engagement)} metric(s)")
        return log_data

    def _load_engagement(self, output_dir: Path) -> list[dict]:
        """Read engagement.txt from the output folder if it exists.

        Expected format — one metric per line:
            platform, metric, value
        e.g.
            tiktok, views, 1240
            linkedin, likes, 34
        Lines starting with # are ignored. Malformed lines are skipped with a warning.
        """
        engagement_file = output_dir / "engagement.txt"
        if not engagement_file.exists():
            return []

        records = []
        for i, line in enumerate(engagement_file.read_text().splitlines(), start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) != 3:
                logger.warning(f"engagement.txt line {i} skipped — expected 3 fields, got {len(parts)}: {line!r}")
                continue
            records.append({"platform": parts[0], "metric": parts[1], "value": parts[2]})

        return records

    def _write_daily_log(self, data: dict):
        log_path = Path("reports/daily") / f"{self.date_str}.md"
        lines = [
            f"DATE: {data['date']}",
            f"PLANNED: {data['planned']}",
            f"CONTENT STATUS: {data['content_status']}",
            f"POSTED: {data['posted']}",
            f"NOTES: {data['notes']}",
        ]
        if data.get("engagement"):
            lines.append("ENGAGEMENT:")
            for e in data["engagement"]:
                lines.append(f"  {e['platform']}, {e['metric']}, {e['value']}")
        log_path.write_text("\n".join(lines) + "\n")

    # ------------------------------------------------------------------
    # Screenshot processor (vision API)
    # ------------------------------------------------------------------

    def process_screenshots(self) -> list[dict]:
        """
        Scan inbox/ for analytics screenshots. Each file should be named:
          YYYY-MM-DD-[platform]-[optional-label].png/jpg
          e.g. 2026-03-21-tiktok-analytics.png

        Extracts metrics via vision API and saves to reports/metrics/YYYY-MM-DD-metrics.json.
        Returns list of extracted metric records.
        """
        inbox = Path("inbox")
        if not inbox.exists():
            inbox.mkdir(exist_ok=True)
            logger.info("inbox/ folder created. Drop TikTok analytics screenshots here.")
            return []

        screenshots = [
            f for f in inbox.iterdir()
            if f.suffix.lower() in SUPPORTED_IMAGE_TYPES and not f.name.startswith(".")
        ]

        if not screenshots:
            logger.info("No screenshots in inbox/ — skipping metrics extraction.")
            return []

        Path("reports/metrics").mkdir(parents=True, exist_ok=True)
        extracted = []

        for img_path in sorted(screenshots):
            logger.info(f"Processing screenshot: {img_path.name}")
            try:
                metrics = self._extract_metrics_from_screenshot(img_path)
                if metrics:
                    # Save metrics
                    # Infer date from filename prefix (YYYY-MM-DD)
                    file_date = img_path.name[:10] if len(img_path.name) >= 10 else self.date_str
                    metrics["source_file"] = img_path.name
                    metrics["processed_at"] = self.date_str
                    metrics["content_date"] = file_date

                    metric_path = Path("reports/metrics") / f"{file_date}-metrics.json"
                    # Merge if file already exists (multiple screenshots for same day)
                    existing = []
                    if metric_path.exists():
                        try:
                            existing = json.loads(metric_path.read_text())
                            if not isinstance(existing, list):
                                existing = [existing]
                        except (json.JSONDecodeError, ValueError):
                            existing = []
                    existing.append(metrics)
                    metric_path.write_text(json.dumps(existing, indent=2))

                    extracted.append(metrics)
                    logger.info(f"  Metrics saved → reports/metrics/{file_date}-metrics.json")

                    # Move processed screenshot to reports/metrics/processed/
                    processed_dir = Path("reports/metrics/processed")
                    processed_dir.mkdir(exist_ok=True)
                    img_path.rename(processed_dir / img_path.name)
                    logger.info(f"  Screenshot moved to reports/metrics/processed/")

            except Exception as e:
                logger.error(f"  Failed to process {img_path.name}: {e}")

        return extracted

    def _extract_metrics_from_screenshot(self, img_path: Path) -> dict:
        """Use Claude vision to extract TikTok analytics metrics from a screenshot."""
        mime_type = SUPPORTED_IMAGE_TYPES[img_path.suffix.lower()]
        image_data = base64.standard_b64encode(img_path.read_bytes()).decode("utf-8")

        prompt = """You are extracting analytics data from a TikTok analytics screenshot for Blueskey AI.

Extract every metric you can see in this screenshot. Return a JSON object with these fields (use null if not visible):

{
  "platform": "tiktok",
  "views": null,
  "likes": null,
  "comments": null,
  "shares": null,
  "saves": null,
  "profile_visits": null,
  "followers_gained": null,
  "watch_time_seconds": null,
  "average_watch_percent": null,
  "reach": null,
  "impressions": null,
  "date_range": null,
  "post_description": null,
  "notes": "any other useful context visible in the screenshot"
}

Return valid JSON only — no markdown, no extra text. Extract exactly what you see — never guess or fabricate numbers."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": mime_type,
                            "data": image_data,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }],
        )

        raw = message.content[0].text.strip()
        import re
        cleaned = re.sub(r"```json\n?|\n?```", "", raw).strip()
        return json.loads(cleaned)

    # ------------------------------------------------------------------
    # Weekly summary (Sundays) — plain-text table for morning email
    # ------------------------------------------------------------------

    def _load_pipeline_this_week(self) -> list[dict]:
        """Read pipeline/leads_log.md and return rows whose Date falls within the last 7 days.

        Parses the markdown table. Skips the header, separator, and any row containing
        '[EXAMPLE'. Returns a list of dicts keyed by column name.
        """
        log_path = Path("pipeline") / "leads_log.md"
        if not log_path.exists():
            return []

        cutoff = (self.now_eat - timedelta(days=7)).date()
        rows = []

        for line in log_path.read_text().splitlines():
            line = line.strip()
            # Only process table data rows (start and end with |, not separator lines)
            if not (line.startswith("|") and line.endswith("|")):
                continue
            if set(line.replace("|", "").replace("-", "").replace(" ", "")) == set():
                continue  # separator row

            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 6:
                continue
            if cells[0].lower() == "date":
                continue  # header row
            if "[EXAMPLE" in cells[1]:
                continue  # example row

            try:
                row_date = datetime.strptime(cells[0], "%Y-%m-%d").date()
            except ValueError:
                continue

            if row_date >= cutoff:
                rows.append({
                    "date": cells[0],
                    "organisation": cells[1],
                    "source": cells[2],
                    "action_taken": cells[3],
                    "status": cells[4],
                    "notes": cells[5] if len(cells) > 5 else "",
                })

        return rows

    def generate_weekly_summary(self) -> str:
        """Write reports/weekly_summary.md — one row per post day this week,
        plus a pipeline section.

        Saved to reports/weekly_summary.md (overwritten each Sunday).
        Returns the file path as a string.
        """
        week_rows = self._load_week_calendar(self.week_num)
        post_rows = [r for r in week_rows if str(r.get("profession", "")).strip().lower() != "rest day"]

        lines = []
        lines.append(f"WEEK {self.week_num} SUMMARY — Blueskey AI")
        lines.append(f"Period: {week_rows[0]['date'] if week_rows else '?'} to {week_rows[-1]['date'] if week_rows else '?'}")
        lines.append("")

        for row in post_rows:
            date = str(row.get("date", ""))
            profession = str(row.get("profession", "")).strip()
            output_dir = Path("outputs") / date

            produced = "yes" if (output_dir / "tiktok_script.md").exists() else "no"

            posted = "no"
            status_file = output_dir / "status.json"
            if status_file.exists():
                try:
                    status_data = json.loads(status_file.read_text())
                    if status_data.get("posted") is True:
                        posted = "yes"
                except (json.JSONDecodeError, ValueError):
                    pass

            engagement = self._load_engagement(output_dir)

            lines.append(f"{date} | {profession}")
            lines.append(f"  Produced: {produced}  |  Posted: {posted}")
            if engagement:
                for e in engagement:
                    lines.append(f"  {e['platform']}, {e['metric']}, {e['value']}")
            else:
                lines.append("  No engagement data")
            lines.append("")

        # Pipeline section
        lines.append("PIPELINE THIS WEEK")
        lines.append("-" * 18)
        pipeline_rows = self._load_pipeline_this_week()
        if pipeline_rows:
            for r in pipeline_rows:
                lines.append(f"{r['date']} | {r['organisation']} | {r['source']}")
                lines.append(f"  Action: {r['action_taken']}")
                lines.append(f"  Status: {r['status']}")
                if r["notes"]:
                    lines.append(f"  Notes:  {r['notes']}")
                lines.append("")
        else:
            lines.append("No pipeline activity logged this week.")
            lines.append("")

        Path("reports").mkdir(exist_ok=True)
        summary_path = Path("reports") / "weekly_summary.md"
        summary_path.write_text("\n".join(lines))
        logger.info(f"Weekly summary saved: {summary_path}")
        return str(summary_path)

    # ------------------------------------------------------------------
    # Weekly report generator (Sundays)
    # ------------------------------------------------------------------

    def generate_weekly_report(self) -> str:
        """Generate full weekly report for Lue. Saves to reports/week-X-report.md."""
        week_rows = self._load_week_calendar(self.week_num)
        daily_logs = self._load_week_daily_logs(week_rows)
        metrics_summary = self._load_week_metrics(week_rows)
        intelligence_flags = self._load_intelligence_flags()

        # Compute planned/produced/posted/skipped counts
        planned = [r for r in week_rows if str(r.get("profession", "")).strip().lower() != "rest day"]
        produced = [d for d in daily_logs if d["content_status"] in ("produced", "needs_revision", "ready")]
        posted = [d for d in daily_logs if d["posted"] == "yes"]
        skipped = [d for d in daily_logs if d["content_status"] in ("not_produced", "skipped")]

        prompt = f"""You are the Reporting Agent for Blueskey AI — a multi-agent content system for Lucy Mureithi (Lue), founder of Blueskey AI in Nairobi, Kenya.

Generate the complete Week {self.week_num} report. Be analytical, specific, and honest. Never fabricate metrics.

WEEK {self.week_num} DAILY LOG DATA:
{json.dumps(daily_logs, indent=2)}

PLANNED VS PRODUCED SUMMARY:
- Planned post days: {len(planned)}
- Produced: {len(produced)}
- Posted (confirmed by Lue): {len(posted)}
- Not produced or skipped: {len(skipped)}

METRICS FROM SCREENSHOTS:
{metrics_summary}

INTELLIGENCE FLAGS THIS WEEK:
{intelligence_flags}

Generate the report in EXACTLY this format — no deviations:

WEEK {self.week_num} REPORT — Blueskey AI
Period: {week_rows[0]['date'] if week_rows else 'unknown'} to {week_rows[-1]['date'] if week_rows else 'unknown'}

1. PERFORMANCE SNAPSHOT
   Planned posts: {len(planned)}
   Produced: {len(produced)}
   Posted: {len(posted)}
   Skipped: {len(skipped)}
   Completion rate: [calculate: posted/planned as percentage]

   Metrics (from screenshots):
   [If no screenshots were provided, write: "No analytics screenshots provided this week. Lue: drop TikTok screenshots into inbox/ and re-run to populate this section."]
   [If screenshots available: list best post, worst post, total followers gained, total comments, total DMs if visible]

2. LESSONS LEARNED
   [Specific observations about what worked and what didn't — based ONLY on data provided, not assumptions]
   [If no metric data: note what content was produced and flag areas to watch based on audit results]

3. REFINEMENTS FOR NEXT WEEK
   [Specific, actionable suggestions for the Branding Agent's next brief]
   [Format: "→ [what to adjust] — [why, based on this week's data]"]

4. IDEA GENERATION
   [3-5 specific new content angles based on this week's data and intelligence flags]
   [Each idea: one line — profession + hook angle + why it's timely]

5. DECISIONS REQUIRED FROM LUE
   [Anything that needs Lue's input before next week starts]
   [Include: any content that failed brand audit and wasn't revised, any intelligence flags she hasn't actioned]

RULES:
- Never invent metrics. If no screenshot data, say so clearly.
- Be direct and specific — this feeds into next week's Branding brief.
- Flag the completion rate clearly. If below 70%, note it as a workflow problem.
- Keep it scannable — Lue reads this Sunday evening before Monday."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=3000,
            messages=[{"role": "user", "content": prompt}],
        )
        report = message.content[0].text.strip()

        Path("reports").mkdir(exist_ok=True)
        report_path = Path("reports") / f"week-{self.week_num}-report.md"
        report_path.write_text(report)
        logger.info(f"Weekly report saved: {report_path}")
        return report

    def _load_week_daily_logs(self, week_rows: list[dict]) -> list[dict]:
        """Load all daily log files for the given week rows."""
        logs = []
        for row in week_rows:
            date = row.get("date", "")
            log_path = Path("reports/daily") / f"{date}.md"
            if log_path.exists():
                # Parse the structured log back into a dict
                entry = self._parse_daily_log(log_path.read_text(), date)
            else:
                # Log file missing — infer from output folder
                output_exists = (Path("outputs") / date).exists()
                entry = {
                    "date": date,
                    "planned": f"Day {row.get('day')} — {row.get('profession', '')}",
                    "content_status": "produced" if output_exists else "not_produced",
                    "posted": "unknown",
                    "notes": "Daily log not found — status inferred from output folder",
                }
            logs.append(entry)
        return logs

    def _parse_daily_log(self, text: str, date: str) -> dict:
        """Parse a daily log markdown file back into a dict."""
        result = {"date": date, "planned": "", "content_status": "", "posted": "", "notes": "", "engagement": []}
        in_engagement = False
        for line in text.splitlines():
            if line.startswith("DATE:"):
                result["date"] = line[5:].strip()
                in_engagement = False
            elif line.startswith("PLANNED:"):
                result["planned"] = line[8:].strip()
                in_engagement = False
            elif line.startswith("CONTENT STATUS:"):
                result["content_status"] = line[15:].strip()
                in_engagement = False
            elif line.startswith("POSTED:"):
                result["posted"] = line[7:].strip()
                in_engagement = False
            elif line.startswith("NOTES:"):
                result["notes"] = line[6:].strip()
                in_engagement = False
            elif line.startswith("ENGAGEMENT:"):
                in_engagement = True
            elif in_engagement and line.startswith("  "):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) == 3:
                    result["engagement"].append({"platform": parts[0], "metric": parts[1], "value": parts[2]})
        return result

    def _load_week_metrics(self, week_rows: list[dict]) -> str:
        """Load all metric JSON files for this week's dates."""
        metrics_dir = Path("reports/metrics")
        if not metrics_dir.exists():
            return "No metrics data available."

        week_dates = {str(row.get("date", "")) for row in week_rows}
        all_metrics = []

        for date in sorted(week_dates):
            metric_file = metrics_dir / f"{date}-metrics.json"
            if metric_file.exists():
                try:
                    data = json.loads(metric_file.read_text())
                    if isinstance(data, list):
                        all_metrics.extend(data)
                    else:
                        all_metrics.append(data)
                except (json.JSONDecodeError, ValueError):
                    continue

        if not all_metrics:
            return "No analytics screenshots processed this week."

        return json.dumps(all_metrics, indent=2)

    def _load_intelligence_flags(self, days_back: int = 7) -> str:
        intel_dir = Path("intelligence")
        if not intel_dir.exists():
            return "No Intelligence flags."
        cutoff = self.now_eat - timedelta(days=days_back)
        flags = []
        for f in sorted(intel_dir.glob("*.md")):
            try:
                file_date = datetime.strptime(f.name[:10], "%Y-%m-%d").replace(tzinfo=EAT)
                if file_date >= cutoff:
                    flags.append(f.name + ": " + f.read_text()[:300] + "...")
            except ValueError:
                continue
        return "\n\n".join(flags) if flags else "No flags this week."

    # ------------------------------------------------------------------
    # Main daily run
    # ------------------------------------------------------------------

    def run_daily(self) -> dict:
        logger.info(f"=== Reporting Agent — Daily Run — {self.date_str} ===")

        result = {
            "date": self.date_str,
            "daily_log": None,
            "screenshots_processed": 0,
            "weekly_report_generated": False,
        }

        # 1. Always log today's status
        log_data = self.log_daily()
        result["daily_log"] = log_data

        # 2. Process any screenshots Lue dropped in inbox/
        extracted = self.process_screenshots()
        result["screenshots_processed"] = len(extracted)
        if extracted:
            logger.info(f"Processed {len(extracted)} screenshot(s) from inbox/")

        # 3. Sundays: generate weekly summary + full weekly report
        is_sunday = self.now_eat.weekday() == 6
        if is_sunday:
            logger.info("Sunday detected — generating weekly summary and weekly report.")
            self.generate_weekly_summary()
            self.generate_weekly_report()
            result["weekly_report_generated"] = True

        logger.info(f"=== Reporting Agent complete ===")
        return result


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    agent = ReportingAgent()
    result = agent.run_daily()

    print(f"\nDaily log: {result['daily_log']['content_status'].upper()} — {result['daily_log']['planned']}")
    if result["screenshots_processed"]:
        print(f"Screenshots processed: {result['screenshots_processed']}")
    if result["weekly_report_generated"]:
        print(f"Weekly report saved: reports/week-{agent.week_num}-report.md")
    if not result["weekly_report_generated"] and not result["screenshots_processed"]:
        print("Tip: Drop TikTok analytics screenshots into inbox/ and re-run to extract metrics.")
