"""
Lue runs this to mark a content day as posted.

Usage:
    python3 mark_posted.py YYYY-MM-DD
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

EAT = timezone(timedelta(hours=3))

if len(sys.argv) < 2:
    print("Usage: python3 mark_posted.py YYYY-MM-DD")
    sys.exit(1)

date_str = sys.argv[1]

status_file = Path("outputs") / date_str / "status.json"

if not status_file.exists():
    print(f"No status.json found for {date_str}. Has content been generated for this date?")
    sys.exit(1)

data = json.loads(status_file.read_text())

if data.get("posted") is True:
    print("Already marked as posted.")
    sys.exit(0)

data["posted"] = True
data["posted_at"] = datetime.now(EAT).isoformat()
status_file.write_text(json.dumps(data, indent=2))

print(f"Marked {date_str} as posted.")
