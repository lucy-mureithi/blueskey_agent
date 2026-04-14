# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Blueskey AI** — A multi-agent Python system that automates content operations for Lucy Mureithi's AI training startup. Four agents run in sequence at 6am EAT daily, producing social media content (TikTok + LinkedIn) and intelligence briefs. Lue reviews and manually posts everything — no auto-posting ever.

**Build State:** Session 5 of 8 complete. All 4 agents implemented. Missing: Orchestrator, Scheduler, Morning Summary, WhatsApp integration.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Test API connection
python3 test_connection.py

# Run agents individually (in order)
python3 -m agents.intelligence_agent
python3 -m agents.branding_agent
python3 -m agents.content_agent

# Approve the weekly brief (Lue runs this before content can be generated)
python3 approve_brief.py [week_number]

# Mark a day's content as posted (Lue runs this after posting)
python3 mark_posted.py              # today
python3 mark_posted.py 2026-03-21   # specific date
```

## Architecture

### Agent Execution Order

```
Intelligence Agent → Branding Agent → Content Agent → Reporting Agent [TODO]
       ↓                    ↓                ↓
  intelligence/        briefs/           outputs/
  YYYY-MM-DD-*.md   week-X-brief.md   YYYY-MM-DD/
                    YYYY-MM-DD-audit  {tiktok_script.md
                                       linkedin_post.md
                                       canva_brief.md}
```

### The Four Agents

| Agent | File | Status | Runs When |
|-------|------|--------|-----------|
| Intelligence | `agents/intelligence_agent.py` | ✓ Done | Daily |
| Branding | `agents/branding_agent.py` | ✓ Done | Monday (brief) + post days (audit) |
| Content | `agents/content_agent.py` | ✓ Done | Post days only |
| Reporting | `agents/reporting_agent.py` | ✓ Done | Daily + weekly (Sundays) |

**Intelligence Agent:** Runs 7 web search queries (from `config/search_queries.json`), scores each result on 4 dimensions (location, impact, audience, urgency; max 20), writes markdown flag files for anything ≥8 to `intelligence/`.

**Branding Agent:** Mondays → generates weekly campaign brief from calendar + intelligence flags. Post days → audits Content output against 10 brand checklist items. Content is blocked until brief is approved via `approve_brief.py`.

**Content Agent:** Reads today's row from `data/blueskey_calendar.csv`, generates TikTok script/carousel + LinkedIn post/carousel + Canva brief. Blocked if brief not approved. Saturdays require Swahili.

**Reporting Agent:** Runs daily. Logs planned vs. produced status to `reports/daily/YYYY-MM-DD.md`. Scans `inbox/` for TikTok analytics screenshots → extracts metrics via vision API → saves to `reports/metrics/YYYY-MM-DD-metrics.json`. Sundays: generates full weekly report → `reports/week-X-report.md`, which feeds into Branding Agent's next Monday brief.

### Missing Components (Sessions 6–7)

- `orchestrator.py` — runs all agents in sequence with error handling
- `scheduler.py` — APScheduler runner for 6am EAT (Africa/Nairobi timezone)
- `morning_summary.py` — compiles a single briefing for Lue
- WhatsApp delivery via Twilio (Phase 2)

### Key Configuration Files

- `config/brand_rules.md` — Brand identity, Lue's voice, CTA framework. Non-negotiable for all content.
- `config/audience_profiles.md` — Three target professions: L&D Trainers, Finance professionals, Project Managers.
- `config/search_queries.json` — 7 templated queries (injected with `{date}`, `{profession}`) used by Intelligence Agent.
- `data/blueskey_calendar.csv` — 28-day content calendar; source of truth. **Never modify programmatically.**

### Output Structure

```
outputs/YYYY-MM-DD/        # Content Agent outputs
  tiktok_script.md
  linkedin_post.md
  canva_brief.md
  status.json              # Branding audit results

intelligence/              # Intelligence Agent flags (score ≥8)
  YYYY-MM-DD-[slug].md

briefs/                    # Branding Agent outputs
  week-X-brief.md
  week-X-approval.json     # Written by approve_brief.py
  YYYY-MM-DD-audit.md

logs/YYYY-MM-DD.log        # All agent activity
```

## Critical Business Rules

1. **No auto-posting** — Agents produce content; Lue always reviews and posts manually.
2. **Approval gate** — Content Agent is blocked until `approve_brief.py` has been run for that week.
3. **Calendar CSV is read-only** — Agents read it; never write to it.
4. **No fabricated data** — Intelligence only reports real search results; never invent news.
5. **Profession-specific always** — Every post targets exactly one profession + context. Never generic AI content.
6. **Swahili on Saturdays** — At least one sentence on all Saturday posts.
7. **#BlueskeyAI spelling** — Enforced by `_fix_hashtags()` in Content Agent; never `#Blueskey` or `#blueskey`.
8. **Sequence is strict** — Intelligence → Branding → Content → Reporting → Morning Summary.

## Known Issues

- **Rate limiting:** Intelligence Agent hits 429 errors after ~2 queries. Needs exponential backoff or reduced prompt size (30K tokens/min limit).
- **Content audit failures:** First run failed 6/10 brand checks (passive voice, corporate language, CTA mismatch). Content Agent system prompt needs tightening.
- **Environment:** `ANTHROPIC_API_KEY` is in `.env` — do not commit it.
