"""
ORCHESTRATOR
Coordinates all 4 agents in the correct daily sequence:
  Intelligence → Branding → Content → Reporting → Morning Summary

Run manually: python3 orchestrator.py
Scheduled:   via scheduler.py at 6am EAT daily
"""

import json
import logging
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))
logger = logging.getLogger(__name__)


def _setup_logging(date_str: str) -> None:
    Path("logs").mkdir(exist_ok=True)
    log_file = Path("logs") / f"{date_str}.log"
    handler = logging.FileHandler(log_file)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(console)


def _now_eat() -> datetime:
    return datetime.now(EAT)


def _run_agent(name: str, fn) -> dict:
    """Call fn(), log start/end with EAT timestamps, catch any exception."""
    start = _now_eat()
    logger.info(f"--- {name} starting at {start.strftime('%H:%M:%S')} EAT ---")
    try:
        result = fn()
        end = _now_eat()
        logger.info(f"--- {name} complete at {end.strftime('%H:%M:%S')} EAT ---")
        return result
    except Exception as e:
        end = _now_eat()
        logger.error(f"--- {name} FAILED at {end.strftime('%H:%M:%S')} EAT: {e} ---")
        logger.debug(traceback.format_exc())
        return {"status": "error", "error": str(e)}


def run(date_override: str | None = None) -> dict:
    from agents.intelligence_agent import IntelligenceAgent
    from agents.branding_agent import BrandingAgent
    from agents.content_agent import ContentAgent
    from agents.reporting_agent import ReportingAgent
    from morning_summary import MorningSummary

    now_eat = _now_eat()
    date_str = date_override if date_override else now_eat.strftime("%Y-%m-%d")

    _setup_logging(date_str)
    logger.info(f"=== Orchestrator starting — {date_str} at {now_eat.strftime('%H:%M:%S')} EAT ===")

    run_summary: dict = {
        "date": date_str,
        "started_at": now_eat.isoformat(),
        "agents": {},
    }

    # ------------------------------------------------------------------
    # 1. Intelligence Agent — always runs
    # ------------------------------------------------------------------
    run_summary["agents"]["intelligence"] = _run_agent(
        "Intelligence Agent",
        lambda: IntelligenceAgent(date_override=date_str).run_daily(),
    )

    # ------------------------------------------------------------------
    # 2. Branding Agent — always runs
    # ------------------------------------------------------------------
    logger.info("Waiting 60s for rate limit bucket to refill before Branding Agent...")
    time.sleep(60)
    run_summary["agents"]["branding"] = _run_agent(
        "Branding Agent",
        lambda: BrandingAgent(date_override=date_str).run_daily(),
    )

    # ------------------------------------------------------------------
    # 3. Content Agent — skipped on rest days or if brief not approved
    # ------------------------------------------------------------------
    content_agent = ContentAgent(date_override=date_str)

    if content_agent._is_rest_day():
        logger.info("Content Agent skipped — rest day.")
        content_result: dict = {"status": "rest_day"}
    elif not content_agent._brief_is_approved():
        week_num = content_agent.today.get("week", "?")
        logger.warning(
            f"Content Agent skipped — Week {week_num} brief not approved. "
            f"Run `python3 approve_brief.py {week_num}` to unblock."
        )
        content_result = {"status": "blocked", "reason": f"Week {week_num} brief not approved."}
    else:
        content_result = _run_agent(
            "Content Agent",
            lambda: content_agent.run_daily(),
        )
        if content_result.get("status") == "blocked":
            logger.warning(f"Content Agent returned blocked: {content_result.get('reason', '')}")

    run_summary["agents"]["content"] = content_result

    # ------------------------------------------------------------------
    # 4. Reporting Agent — always runs
    # ------------------------------------------------------------------
    run_summary["agents"]["reporting"] = _run_agent(
        "Reporting Agent",
        lambda: ReportingAgent(date_override=date_str).run_daily(),
    )

    # ------------------------------------------------------------------
    # Write run summary to disk
    # ------------------------------------------------------------------
    finished_at = _now_eat()
    run_summary["finished_at"] = finished_at.isoformat()

    summary_path = Path("logs") / f"{date_str}-orchestrator.json"
    summary_path.write_text(json.dumps(run_summary, indent=2, default=str))
    logger.info(f"Run summary written to {summary_path}")

    # ------------------------------------------------------------------
    # Terminal output
    # ------------------------------------------------------------------
    print(f"\n{'=' * 51}")
    print(f"BLUESKEY AI — {date_str}")
    print(f"{'=' * 51}")
    for agent_name, result in run_summary["agents"].items():
        if "error" in result:
            status = "error"
        elif result.get("status") in ("rest_day", "blocked"):
            status = result["status"]
        else:
            status = "ok"
        print(f"  {agent_name.capitalize():<16} {status}")
    print(f"{'=' * 51}")
    print(f"Started:   {run_summary['started_at']}")
    print(f"Finished:  {run_summary['finished_at']}")
    print(f"Log:       {summary_path}\n")

    # ------------------------------------------------------------------
    # Morning Summary — runs after all agents complete
    # ------------------------------------------------------------------
    logger.info("--- Morning Summary starting ---")
    try:
        MorningSummary(date_override=date_str).run()
    except Exception as e:
        logger.error(f"Morning Summary failed: {e}")
        logger.debug(traceback.format_exc())

    logger.info(f"=== Orchestrator complete — {finished_at.strftime('%H:%M:%S')} EAT ===")

    return run_summary


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    run()
