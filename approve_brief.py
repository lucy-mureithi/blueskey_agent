"""
Lue runs this to approve the weekly campaign brief.
Once approved, the Content agent is unblocked for the week.

Usage:
  python3 approve_brief.py          # approves the current week's brief
  python3 approve_brief.py 2        # approves week 2's brief specifically
"""

import sys
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))


def get_current_week() -> int:
    today = datetime.now(EAT).strftime("%Y-%m-%d")
    df = pd.read_csv("data/blueskey_calendar.csv")
    rows = df[df["date"] == today]
    if not rows.empty:
        return int(rows.iloc[0]["week"])
    return 1


def approve_brief(week_num: int):
    brief_path = Path("briefs") / f"week-{week_num}-brief.md"

    if not brief_path.exists():
        print(f"ERROR: No brief found at {brief_path}")
        print(f"Run the Branding agent first: python3 -m agents.branding_agent")
        sys.exit(1)

    content = brief_path.read_text()

    if "[x] Yes" in content:
        print(f"Week {week_num} brief is already approved.")
        return

    if "[ ] Yes" not in content:
        print(f"ERROR: Could not find approval checkbox in {brief_path}")
        print("The brief may be malformed. Re-generate it with the Branding agent.")
        sys.exit(1)

    # Mark approved
    updated = content.replace("[ ] Yes", "[x] Yes", 1)
    brief_path.write_text(updated)

    # Write an approval record
    approval_record = {
        "week": week_num,
        "brief_file": str(brief_path),
        "approved_at": datetime.now(EAT).isoformat(),
        "approved_by": "Lue",
    }
    approval_path = Path("briefs") / f"week-{week_num}-approval.json"
    approval_path.write_text(json.dumps(approval_record, indent=2))

    print(f"\nWeek {week_num} brief approved.")
    print(f"Content agent is now unblocked for Week {week_num}.")
    print(f"Approval recorded: {approval_path}")


def main():
    if len(sys.argv) > 1:
        try:
            week_num = int(sys.argv[1])
        except ValueError:
            print("Usage: python3 approve_brief.py [week_number]")
            sys.exit(1)
    else:
        week_num = get_current_week()
        print(f"Approving current week (Week {week_num})...")

    approve_brief(week_num)


if __name__ == "__main__":
    main()
