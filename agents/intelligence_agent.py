"""
AGENT 4: INTELLIGENCE AGENT
Role: Early Warning System

Scans AI news daily using Anthropic's web search tool, scores every result
against the Blueskey AI scoring framework, and writes flag files for anything
scoring 8 or above. Never makes decisions — only surfaces information to Lue.

Run: python3 -m agents.intelligence_agent
"""

import os
import json
import logging
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

import time

import anthropic
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# East Africa Time = UTC+3
EAT = timezone(timedelta(hours=3))

logger = logging.getLogger(__name__)


class IntelligenceAgent:

    MODEL = "claude-sonnet-4-6"
    FLAG_THRESHOLD = 8

    def __init__(self, date_override: str | None = None):
        self.client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self.now_eat = datetime.now(EAT)
        self.date_str = date_override if date_override else self.now_eat.strftime("%Y-%m-%d")
        self.time_str = self.now_eat.strftime("%H:%M EAT")
        self._setup_logging()

        # Load static configs
        self.brand_rules = Path("config/brand_rules.md").read_text()
        self.audience_profiles = Path("config/audience_profiles.md").read_text()
        with open("config/search_queries.json") as f:
            self.query_config = json.load(f)

        # Load today's calendar row for context
        self.today_context = self._load_today_calendar()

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
        # Also log to console during development
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(console)

    def _load_today_calendar(self) -> dict:
        df = pd.read_csv("data/blueskey_calendar.csv")
        today_rows = df[df["date"] == self.date_str]
        if not today_rows.empty:
            return today_rows.iloc[0].to_dict()
        # Fallback: use first post day for theme/profession context
        post_rows = df[df["profession"] != "Rest day"]
        if not post_rows.empty:
            return post_rows.iloc[0].to_dict()
        return {}

    # ------------------------------------------------------------------
    # Query building
    # ------------------------------------------------------------------

    def _build_queries(self) -> list[str]:
        profession = str(self.today_context.get("profession", "business professional"))
        is_rest_day = profession.lower() == "rest day" or self.now_eat.weekday() in (1, 6)  # Tuesday=1, Sunday=6
        if profession.lower() == "rest day" or not profession:
            profession = "business professional"

        templates = (
            self.query_config["rest_day_queries"]
            if is_rest_day
            else self.query_config["post_day_queries"]
        )
        return [
            q.replace("{date}", self.date_str).replace("{profession}", profession)
            for q in templates
        ]

    # ------------------------------------------------------------------
    # Web search + scoring (single Claude call per query)
    # ------------------------------------------------------------------

    def _run_with_web_search(self, messages: list) -> str:
        """Agentic loop with Anthropic web search tool."""
        for _ in range(6):  # safety cap
            response = self.client.messages.create(
                model=self.MODEL,
                max_tokens=2048,
                tools=[{"type": "web_search_20250305", "name": "web_search"}],
                messages=messages,
            )

            if response.stop_reason == "end_turn":
                return "".join(
                    b.text for b in response.content if hasattr(b, "text")
                )

            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                tool_results = [
                    {
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": "",
                    }
                    for b in response.content
                    if hasattr(b, "type") and b.type == "tool_use"
                ]
                if tool_results:
                    messages.append({"role": "user", "content": tool_results})

        logger.warning("Web search loop hit iteration cap without end_turn.")
        return ""

    def search_and_score(self, query: str) -> list[dict]:
        """Search one query, score all results using the brief's framework."""
        week_theme = self.today_context.get("phase", "")
        today_topic = str(self.today_context.get("what_you_say", "Rest day"))[:200]

        prompt = f"""You are the Intelligence agent for Blueskey AI, an AI training startup based in Nairobi, Kenya.
Blueskey trains professionals (L&D trainers, finance teams, project managers) to use AI in their real work.

TODAY: {self.date_str}
CURRENT WEEK THEME: {week_theme}
TODAY'S SCHEDULED CONTENT: {today_topic}

YOUR TASK:
1. Search the web for: "{query}"
2. From the real results, identify up to 3 distinct AI news items
3. Score each using the framework below
4. Return a valid JSON array only — no markdown, no extra text

SCORING FRAMEWORK:

Location relevance (pick one score):
  Kenya/Nairobi specific = 10
  East Africa = 8
  Africa broadly = 6
  Global but directly applicable to Blueskey audiences = 4
  Global, less direct = 2

Impact category (pick one) + its weight:
  REGULATION (laws, policies, AI compliance) = +4
  MAJOR_FEATURE (significant new AI tool capability) = +3
  WORKFLOW (changes how professionals actually work) = +2
  COMPETITOR (other AI educators/providers moving) = +1
  INDUSTRY (L&D, Finance, or PM specific AI news) = +1

Audience match — score each audience 1 to 3:
  1 = marginal relevance
  2 = relevant
  3 = highly relevant
  Audiences: L&D / Corporate Trainers | Finance & Accounting | Project Managers | Businesses/Organisations

Urgency (pick one) + its weight:
  BREAKING (act within 24 hours) = +3
  THIS_WEEK (worth addressing this week) = +2
  NEXT_WEEK (factor into next week's plan) = +1
  SLOW_BURN (important but not time-sensitive) = +0

Composite score = location_score + max(audience_scores) + impact_weight + urgency_weight
Max possible = 20. Flag threshold = 8.

RETURN this exact JSON array (empty array [] if no relevant news found):
[
  {{
    "headline": "One sentence — what actually happened",
    "source": "Publication or platform name",
    "url": "article URL if available, else empty string",
    "location": "Kenya|East Africa|Africa|Global",
    "location_score": <number>,
    "impact_category": "REGULATION|MAJOR_FEATURE|WORKFLOW|COMPETITOR|INDUSTRY",
    "impact_weight": <number>,
    "audience_scores": {{
      "ld_trainers": <1-3>,
      "finance": <1-3>,
      "project_managers": <1-3>,
      "businesses": <1-3>
    }},
    "urgency": "BREAKING|THIS_WEEK|NEXT_WEEK|SLOW_BURN",
    "urgency_weight": <number>,
    "composite_score": <number>,
    "flag_for_lue": <true if composite_score >= 8, else false>,
    "audience_impact": {{
      "ld_trainers": {{"level": "High|Medium|Low", "reason": "one sentence"}},
      "finance": {{"level": "High|Medium|Low", "reason": "one sentence"}},
      "project_managers": {{"level": "High|Medium|Low", "reason": "one sentence"}}
    }},
    "theme_alignment": {{
      "aligns": true,
      "conflicts_with_scheduled": false,
      "conflict_detail": ""
    }},
    "recommendation": "One paragraph — what Lue might consider doing with this update"
  }}
]

CRITICAL: Only report real news from actual search results. Never fabricate headlines or sources."""

        messages = [{"role": "user", "content": prompt}]
        raw = self._run_with_web_search(messages)

        # Parse JSON from response
        try:
            cleaned = re.sub(r"```json\n?|\n?```", "", raw).strip()
            start = cleaned.find("[")
            end = cleaned.rfind("]") + 1
            if start >= 0 and end > start:
                return json.loads(cleaned[start:end])
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Could not parse response as JSON: {e}\nRaw: {raw[:400]}")

        return []

    # ------------------------------------------------------------------
    # Flag writing
    # ------------------------------------------------------------------

    def _write_flag(self, item: dict) -> str:
        """Write flag file in the exact format defined in the brief."""
        slug = re.sub(r"[^a-z0-9]+", "-", item.get("headline", "update")[:50].lower()).strip("-")
        filepath = Path("intelligence") / f"{self.date_str}-{slug}.md"
        Path("intelligence").mkdir(exist_ok=True)

        audience = item.get("audience_impact", {})
        ld = audience.get("ld_trainers", {})
        fin = audience.get("finance", {})
        pm = audience.get("project_managers", {})

        theme = item.get("theme_alignment", {})
        week_theme = self.today_context.get("phase", "—")
        aligns_raw = theme.get("aligns", False)
        aligns_str = "Yes" if aligns_raw is True else ("Partially" if str(aligns_raw).lower() == "partially" else "No")
        conflicts = theme.get("conflicts_with_scheduled", False)
        conflict_str = theme.get("conflict_detail", "") if conflicts else "No"

        flag = f"""INTELLIGENCE FLAG — {self.date_str} {self.time_str}

HEADLINE: {item.get("headline", "")}
SOURCE: {item.get("source", "")}
URL: {item.get("url", "")}
IMPACT CATEGORY: {item.get("impact_category", "")}
LOCATION: {item.get("location", "")}
URGENCY: {item.get("urgency", "")}
RELEVANCE SCORE: {item.get("composite_score", 0)}/20

AUDIENCE IMPACT:
- L&D Trainers: {ld.get("level", "—")} — {ld.get("reason", "")}
- Finance Professionals: {fin.get("level", "—")} — {fin.get("reason", "")}
- Project Managers: {pm.get("level", "—")} — {pm.get("reason", "")}

THEME ALIGNMENT:
- Current week theme: {week_theme}
- Does this align? {aligns_str}
- Does this conflict with anything scheduled? {conflict_str}

RECOMMENDATION:
{item.get("recommendation", "")}

ACTION REQUIRED FROM LUE:
[ ] Ignore this update
[ ] Assign to calendar day: ________
[ ] Escalate as breaking news — replace today's content
[ ] Note for next week's brief
"""
        filepath.write_text(flag)
        logger.info(f"Flag written: {filepath.name} (score: {item.get('composite_score', 0)}/20)")
        return str(filepath)

    # ------------------------------------------------------------------
    # LinkedIn signal scan (Mondays only)
    # ------------------------------------------------------------------

    LINKEDIN_QUERIES = [
        "Kenya AI adoption organisations LinkedIn 2026",
        "East Africa AI training workplace LinkedIn site:linkedin.com",
        "AI integration Kenya jobs hiring 2026",
        "Africa AI digital transformation LinkedIn discussions 2026",
    ]

    def _scan_linkedin_signals(self) -> str:
        """Run 4 LinkedIn-targeted searches and save results to
        intelligence/YYYY-MM-DD-linkedin-signals.md.
        Returns the file path as a string.
        """
        logger.info("Monday detected — running LinkedIn signal scan.")
        results = []

        for i, query in enumerate(self.LINKEDIN_QUERIES):
            if i > 0:
                time.sleep(30)
            logger.info(f"LinkedIn search: {query}")

            prompt = f"""You are the Intelligence Agent for Blueskey AI — an AI training and consulting startup based in Nairobi, Kenya. Blueskey trains professionals (L&D trainers, finance teams, project managers) and organisations to use AI in real work.

TODAY: {self.date_str}

YOUR TASK:
1. Search the web for: "{query}"
2. From the real results, identify up to 3 distinct signals — organisations, job postings, LinkedIn discussions, or posts that are relevant to Blueskey AI's work.
3. For each signal return a JSON object as specified below.

Only report real results you actually found. If nothing relevant is found, return an empty array [].

Return a valid JSON array only — no markdown, no extra text:
[
  {{
    "source": "Organisation name, person, or publication",
    "summary": "One sentence — what they posted, shared, or announced",
    "relevance": "One sentence — why this matters to Blueskey AI (training angle, consulting opportunity, competitor move, audience signal)",
    "action": "comment|connect|DM"
  }}
]"""

            messages = [{"role": "user", "content": prompt}]
            raw = self._run_with_web_search(messages)

            try:
                cleaned = re.sub(r"```json\n?|\n?```", "", raw).strip()
                start = cleaned.find("[")
                end = cleaned.rfind("]") + 1
                if start >= 0 and end > start:
                    items = json.loads(cleaned[start:end])
                    results.extend(items)
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"Could not parse LinkedIn search response: {e}\nRaw: {raw[:300]}")

        # Write output file
        Path("intelligence").mkdir(exist_ok=True)
        output_path = Path("intelligence") / f"{self.date_str}-linkedin-signals.md"

        lines = [f"# LinkedIn Signals — {self.date_str}", ""]

        if results:
            for item in results:
                lines.append(f"## {item.get('source', 'Unknown')}")
                lines.append(f"Summary: {item.get('summary', '')}")
                lines.append(f"Relevance: {item.get('relevance', '')}")
                lines.append(f"Action: {item.get('action', '')}")
                lines.append("")
        else:
            lines.append("No LinkedIn signals found today.")
            lines.append("")

        output_path.write_text("\n".join(lines))
        logger.info(f"LinkedIn signals saved: {output_path.name} ({len(results)} result(s))")
        return str(output_path)

    # ------------------------------------------------------------------
    # IP extraction (Fridays only)
    # ------------------------------------------------------------------

    def _extract_ip_insight(self) -> None:
        """Read this week's TikTok scripts and extract one reusable framework or
        principle. Appends the result to ip/weekly_extracts.md.
        """
        logger.info("Friday detected — running IP extraction.")

        # Collect tiktok scripts from this week's output folders
        week_rows = self._load_today_calendar()  # gives us week number context
        df = pd.read_csv("data/blueskey_calendar.csv")
        week_num = self.today_context.get("week")
        if week_num:
            week_dates = df[df["week"] == int(week_num)]["date"].tolist()
        else:
            # Fallback: last 7 days
            week_dates = [
                (self.now_eat - timedelta(days=i)).strftime("%Y-%m-%d")
                for i in range(7)
            ]

        scripts = {}
        for date in week_dates:
            script_path = Path("outputs") / str(date) / "tiktok_script.md"
            if script_path.exists():
                scripts[str(date)] = script_path.read_text().strip()

        Path("ip").mkdir(exist_ok=True)
        extracts_path = Path("ip") / "weekly_extracts.md"

        week_label = f"Week of {self.date_str}"

        if not scripts:
            logger.info("No TikTok scripts found this week — logging empty extract.")
            entry = f"\n## {week_label}\nNo content found for IP extraction this week.\n"
            with open(extracts_path, "a") as f:
                f.write(entry)
            return

        scripts_block = "\n\n---\n\n".join(
            f"[{date}]\n{text}" for date, text in sorted(scripts.items())
        )

        prompt = f"""You are analysing content created by Lue, founder of Blueskey Tech, an AI consulting company in Nairobi. Read these TikTok scripts and identify ONE reusable framework, principle, or methodology demonstrated across them. Describe it in one clear paragraph. Be specific — name the framework if one is implied. Do not invent content that is not in the scripts.

SCRIPTS:

{scripts_block}"""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        insight = message.content[0].text.strip()
        source_dates = ", ".join(sorted(scripts.keys()))

        entry = (
            f"\n## {week_label}\n"
            f"{insight}\n"
            f"Source content: {source_dates}\n"
        )

        with open(extracts_path, "a") as f:
            f.write(entry)

        logger.info(f"IP extract appended to {extracts_path}")

    # ------------------------------------------------------------------
    # Main daily run
    # ------------------------------------------------------------------

    def run_daily(self) -> dict:
        """
        Full daily run:
        1. Build queries for today (2 on rest days, 4 on post days)
        2. Search + score each query via Claude web search
        3. Deduplicate results
        4. Write flag files for items scoring >= 8
        5. Return summary dict for orchestrator
        """
        logger.info(f"=== Intelligence Agent — Daily Run — {self.date_str} ===")

        queries = self._build_queries()
        all_items = []
        seen = set()

        for i, query in enumerate(queries):
            if i > 0:
                time.sleep(30)  # stay within 30K tokens/min rate limit
            logger.info(f"Searching: {query}")
            try:
                items = self.search_and_score(query)
            except Exception as e:
                if "429" in str(e):
                    logger.warning(f"Rate limited on query '{query}' — waiting 60s then retrying once.")
                    time.sleep(60)
                    try:
                        items = self.search_and_score(query)
                    except Exception as retry_e:
                        logger.error(f"Retry failed for query '{query}': {retry_e}")
                        items = []
                else:
                    logger.error(f"Error on query '{query}': {e}")
                    items = []
            for item in items:
                key = item.get("headline", "").lower()[:60]
                if key and key not in seen:
                    seen.add(key)
                    all_items.append(item)

        # Sort by score
        all_items.sort(key=lambda x: x.get("composite_score", 0), reverse=True)

        # Flag high-scoring items
        flagged = [
            i for i in all_items
            if i.get("flag_for_lue") or i.get("composite_score", 0) >= self.FLAG_THRESHOLD
        ]
        flag_paths = [self._write_flag(item) for item in flagged]

        if flagged:
            logger.info(f"{len(flagged)} item(s) flagged for Lue.")
        else:
            logger.info("No flags today — nothing scored 8 or above.")

        # LinkedIn signal scan — Mondays only
        linkedin_signal_file = None
        is_monday = self.now_eat.weekday() == 0
        if is_monday:
            try:
                linkedin_signal_file = self._scan_linkedin_signals()
            except Exception as e:
                logger.error(f"LinkedIn signal scan failed: {e}")

        # IP extraction — Fridays only
        ip_extract_written = False
        is_friday = self.now_eat.weekday() == 4
        if is_friday:
            try:
                self._extract_ip_insight()
                ip_extract_written = True
            except Exception as e:
                logger.error(f"IP extraction failed: {e}")

        summary = {
            "date": self.date_str,
            "queries_run": len(queries),
            "items_found": len(all_items),
            "items_flagged": len(flagged),
            "flag_files": flag_paths,
            "all_items": all_items,
            "linkedin_signals_file": linkedin_signal_file,
            "ip_extract_written": ip_extract_written,
        }

        logger.info(f"=== Run complete: {len(all_items)} found, {len(flagged)} flagged ===")
        return summary


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    agent = IntelligenceAgent()
    result = agent.run_daily()

    print(f"\n--- INTELLIGENCE AGENT SUMMARY ---")
    print(f"Date:          {result['date']}")
    print(f"Queries run:   {result['queries_run']}")
    print(f"Items found:   {result['items_found']}")
    print(f"Items flagged: {result['items_flagged']}")

    if result["flag_files"]:
        print(f"\nFlag files written:")
        for f in result["flag_files"]:
            print(f"  {f}")
    else:
        print("\nNo flags today.")
