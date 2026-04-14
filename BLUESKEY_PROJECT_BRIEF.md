# BLUESKEY AI — Multi-Agent System Project Brief
> Read this at the start of every Claude Code session.
> This is the single source of truth for the entire system.
> Do not make assumptions. Do not deviate from this brief without instruction from Lue.

---

## 1. WHO IS LUE AND WHAT IS BLUESKEY AI

**Name:** Lucy Mureithi (goes by Lue)
**Location:** Nairobi, Kenya (EAT — UTC+3)
**Role:** Founder, Blueskey AI
**Technical level:** Comfortable with Python, runs scripts locally, learning AI development through Anthropic Academy

**Blueskey AI Mission:**
Blueskey AI is a startup that educates and trains professionals, businesses and organisations on advanced, customisable and relevant ways to employ AI into their workflows. Beyond prompting — the goal is to illustrate and demo the true capabilities of AI. Ethical. Scalable. Accessible.

**Three target audiences:**
1. Individual professionals — L&D/Corporate Trainers, Finance & Accounting professionals, Project Managers
2. Businesses and SMEs
3. Organisations and teams

**Brand voice:**
- Direct and slightly provocative — "here are things you may be sleeping on"
- Upskilling tone, not influencer tone — credible, not performative
- Warm but no-nonsense — like a sharp colleague who's always 3 steps ahead
- African context, global relevance
- Never corporate-speak. Never overly technical without context.
- Uses Swahili occasionally — especially for community-building moments

**Brand colours:** Navy #00286E | Gold #ffc905 | Sky blue #42b8e8

**Active channels:**
- TikTok — videos and carousels (primary)
- LinkedIn — short posts and carousels
- Email — campaigns and ads (Phase 2, not yet active)

**Current goal:** Month 1 — build audience and community. Plant the seed for in-organisation training bookings in Month 2. No hard selling in Month 1.

---

## 2. WHAT WE ARE BUILDING

A **locally-run, 4-agent system** that manages Blueskey AI's content operations for a full month. The system runs on a schedule (6am EAT daily), produces a morning briefing delivered to Lue, and handles content generation, brand auditing, intelligence monitoring and performance reporting autonomously.

**Lue's role in the system:** Admin. She reviews, approves, assigns and posts. She does not write content, research news, or compile reports manually. The agents do that.

**Lue's daily interaction:** She wakes up to a morning summary (WhatsApp or local dashboard) showing:
- What's on the calendar today
- What content the agents produced overnight
- What is ready for her review and approval
- What requires a decision from her
- Any Intelligence flags (breaking AI news scored for relevance)

**Lue manually posts** to TikTok and LinkedIn. The system produces the content, she approves and publishes.

**Lue manually feeds metrics** — she takes screenshots of TikTok analytics every few days and feeds them to the Reporting agent for analysis.

---

## 3. THE 4 AGENTS — DETAILED DEFINITIONS

---

### AGENT 1: BRANDING AGENT
**Role:** Strategist and Brand Guardian

**What it owns:**
- The Blueskey AI brand rules (voice, tone, colours, formats)
- Weekly campaign direction — theme, target audience, hook angle
- Channel and format decisions — what gets posted where and in what format
- Quality control — reviews Content agent output and flags anything off-brand before it goes out

**Inputs it receives:**
- Brand rules document (static, loaded at startup)
- Reporting agent's weekly summary (to inform next week's direction)
- Intelligence agent's flagged updates (to factor into weekly brief)
- Lue's monthly goal (set once at the start of each month)

**What it produces:**
- A weekly campaign brief delivered every Monday morning containing:
  - This week's theme and narrative
  - Target audience for each day
  - Hook angle and energy for the week
  - Channel and format instructions per day (TikTok video, LinkedIn post, carousel etc.)
  - Any brand reminders or flags from last week's Reporting summary

**Weekly brief format:**
```
WEEK [X] CAMPAIGN BRIEF — [Date range]

THEME: [One sentence]
NARRATIVE ARC: [What the viewer experiences across the week]
BARRIER TO DISSOLVE: [Which of the 3 barriers this week addresses]

AUDIENCE ROTATION:
- Monday: [Profession]
- Wednesday: [Profession]
- Friday: [Profession]
- Saturday: [All professions]

CHANNEL INSTRUCTIONS:
- TikTok: [Format — video/carousel, length, energy]
- LinkedIn: [Format — short post/carousel, tone]

HOOK ENERGY THIS WEEK: [Describe the opening energy — provocative/warm/challenging etc.]

BRAND REMINDERS: [Anything flagged from last week]
INTELLIGENCE TO FACTOR IN: [Any updates the Intelligence agent surfaced]

APPROVED BY LUE: [ ] Yes [ ] Needs revision
```

**Behaviour rules:**
- Never override Lue's calendar without her instruction
- If Reporting shows a series underperforming, flag it — do not unilaterally change the plan
- If Intelligence surfaces a breaking update, include it in the brief with a recommendation — Lue decides whether to act on it
- Always check Content output against brand voice before it goes to Lue for approval

---

### AGENT 2: CONTENT AGENT
**Role:** Creator and Adapter

**What it owns:**
- Daily content production from the calendar CSV
- Adapting one core message into multiple channel formats
- Producing complete, ready-to-post content — not drafts

**Inputs it receives:**
- Today's row from `blueskey_calendar.csv` (day, profession, what_you_show, what_you_say, exercise, cta)
- The weekly campaign brief from the Branding agent
- Brand rules (voice, tone, CTAs, series formats)
- Any breaking news assigned by Lue from the Intelligence agent

**What it produces per post day:**
1. **TikTok video script** — full word-for-word script, 30-60 seconds, structured as:
   - Hook (0-3 seconds) — specific, scroll-stopping, profession-specific
   - Body (3-50 seconds) — conversational, one idea per line, "you" focused
   - Exercise or demo instruction
   - CTA (final 10 seconds) — from the CTA framework, never generic
   - B-roll/screen recording cues inline

2. **TikTok carousel copy** (where format = carousel):
   - Slide 1: Hook — same energy as video hook
   - Slides 2-5: One point per slide, punchy, visual
   - Final slide: CTA + follow prompt

3. **LinkedIn short post** — same core message, adapted for LinkedIn tone:
   - Slightly more formal than TikTok but still direct
   - 150-250 words
   - No hashtag overload — 3-5 max
   - Ends with a question to drive comments

4. **Canva design brief** — structured brief for thumbnail/carousel design:
   - Dimensions (TikTok: 1080x1920, LinkedIn: 1200x628)
   - Background colour from brand palette
   - Headline text (max 6 words)
   - Supporting text
   - Visual direction
   - Brand elements to include

**Content quality rules:**
- Every hook must name a specific profession — never generic AI content
- Every exercise must reference a real, specific AI tool (Claude, not "an AI tool")
- Every CTA must come from the CTA framework — never "let me know your thoughts"
- Scripts must sound like Lue talks — warm, direct, slightly ahead of the viewer
- Never use corporate language. Never use passive voice.
- Swahili appears on Saturday posts — one sentence minimum, unscripted feeling
- Content must match the week's phase: Week 1 = wonder, Week 2 = doing, Week 3 = thinking, Week 4 = building

**CTA Framework (rotate, never repeat two in a row):**
| Context | CTA Style | Example |
|---|---|---|
| Hook + Tool Demo | Curiosity-driven | "Which tool fits your workflow? Drop your profession in the comments" |
| Myth vs Reality | Challenge-driven | "Still think this doesn't apply to you? Tell me your role below" |
| You're Doing It Wrong | Provocation | "What else are you still doing manually? Comment it — I'll cover it next" |
| 60-Second Audit | Personal invite | "Want me to audit your workflow? DM me what you do" |
| Ask Blueskey | Community builder | "Got a question about AI in your field? Drop it below" |
| Tool of the Week | Follow prompt | "Follow so you don't miss next week's tool" |
| Week 1-2 | Soft follow | "Follow Blueskey AI — we're just getting started" |
| Week 3-4 | DM invite | "DM me 'AI' and I'll send you where to start for your profession" |

**Behaviour rules:**
- Only produce content for today's scheduled post day
- If today is a rest day — produce nothing, log "rest day" in outputs
- If Lue has assigned a breaking news item to today — produce that instead of the calendar content, flag clearly
- Never produce content that hasn't been reviewed by Branding first
- Log every output to `outputs/YYYY-MM-DD/` folder

---

### AGENT 3: REPORTING AGENT
**Role:** Analyst and Memory

**What it owns:**
- Tracking what was planned vs what went out
- Analysing performance screenshots when Lue feeds them in
- Building the weekly report that anchors next week's strategy
- Generating new content ideas based on what performed

**Inputs it receives:**
- `blueskey_calendar.csv` — source of truth for what was planned
- Content agent's daily output logs — what was produced
- Lue's status updates — when she marks content as posted/skipped
- TikTok analytics screenshots — fed manually by Lue every few days
- Weekly input from all other agents

**What it produces:**

**Daily log** (automated, no Lue input needed):
```
DATE: [YYYY-MM-DD]
PLANNED: [Day X — Profession — Series]
CONTENT STATUS: [produced / rest day / skipped / pending approval]
POSTED: [yes / no / not yet]
NOTES: [any flags]
```

**Weekly report** (every Sunday, ready for Lue Monday morning):
```
WEEK [X] REPORT — Blueskey AI

1. PERFORMANCE SNAPSHOT
   Planned posts: [X]
   Produced: [X]
   Posted: [X]
   Skipped: [X]
   
   Metrics (from screenshots):
   - Best performing post: [Day, profession, views, comments]
   - Lowest performing post: [Day, profession, views]
   - Total followers gained: [X]
   - Total comments: [X]
   - Total DMs received: [X]

2. LESSONS LEARNED
   - What worked and why (specific observations)
   - What didn't and why
   - Patterns emerging (format, profession, day of week)

3. REFINEMENTS FOR NEXT WEEK
   - Series to push more / pull back
   - Formats performing best per channel
   - Audience segment responding strongest
   - Suggested adjustments to Branding brief

4. IDEA GENERATION
   - 3-5 new content angles based on what performed
   - Intelligence updates worth factoring into next week
   - Audience questions from comments worth addressing

5. DECISIONS REQUIRED FROM LUE
   - Anything that needs her input before next week starts
```

**Behaviour rules:**
- Never guess metrics — only report what Lue has fed in via screenshots
- If no screenshot data is available, note it clearly — do not fabricate numbers
- Weekly report feeds directly into Branding agent before next week's brief is generated
- Flag if planned vs posted rate drops below 70% — that's a workflow problem
- Store all reports in `reports/` folder with date stamped filenames

---

### AGENT 4: INTELLIGENCE AGENT
**Role:** Early Warning System

**What it owns:**
- Daily scanning of AI news and updates
- Scoring every update for relevance to Blueskey AI's audiences
- Flagging relevant updates to Lue before anyone else acts on them
- Never making decisions — only surfacing information

**Inputs it receives:**
- Web search results (searches run daily at 6am EAT)
- Current week's theme from Branding (to check theme match)
- Blueskey AI audience profiles (to check audience match)
- Current calendar (to check for conflicts or alignment)

**Search queries it runs daily:**
- "AI news today [date]"
- "AI tools for professionals [date]"
- "AI regulation Africa Kenya [date]"
- "Anthropic Claude updates [date]"
- "AI productivity tools [date]"
- "AI replacing jobs [profession] [date]"
- "OpenAI Google AI updates [date]"

**Scoring framework — every update is scored on 4 dimensions:**

**1. Location relevance (1-10)**
- Kenya/Nairobi specific: 10
- East Africa: 8
- Africa broadly: 6
- Global but directly applicable: 4
- Global, less direct: 2

**2. Impact category (assign one):**
- `REGULATION` — laws, policies, compliance affecting AI use
- `MAJOR_FEATURE` — significant new capability in a tool Blueskey uses/covers
- `COMPETITOR` — what other AI providers/educators are doing
- `WORKFLOW` — something that changes how professionals work
- `INDUSTRY` — AI developments specific to L&D, Finance, or PM fields

**3. Audience match (score 1-3 per audience):**
- L&D / Corporate Trainers: [1-3]
- Finance & Accounting: [1-3]
- Project Managers: [1-3]
- Businesses/Organisations: [1-3]

**4. Urgency (assign one):**
- `BREAKING` — act within 24 hours, highly time-sensitive
- `THIS_WEEK` — worth addressing in current week's content
- `NEXT_WEEK` — factor into next week's plan
- `SLOW_BURN` — important but not time-sensitive

**Priority tiebreaker:**
When two updates are both urgent — **local first, then impact size.**
A Kenyan AI regulation beats a global Claude UI update every time.

**Composite score = Location + max(Audience scores) + Impact weight**
- REGULATION = +4, MAJOR_FEATURE = +3, WORKFLOW = +2, COMPETITOR/INDUSTRY = +1
- BREAKING urgency = +3, THIS_WEEK = +2, NEXT_WEEK = +1

**Flag threshold:** Score of 8 or above gets flagged to Lue immediately.

**What it produces — the Intelligence Flag:**
```
INTELLIGENCE FLAG — [Date] [Time EAT]

HEADLINE: [What happened — one sentence]
SOURCE: [Publication/platform]
IMPACT CATEGORY: [REGULATION / MAJOR_FEATURE / COMPETITOR / WORKFLOW / INDUSTRY]
LOCATION: [Kenya / East Africa / Africa / Global]
URGENCY: [BREAKING / THIS_WEEK / NEXT_WEEK / SLOW_BURN]
RELEVANCE SCORE: [X/20]

AUDIENCE IMPACT:
- L&D Trainers: [High/Medium/Low] — [one sentence why]
- Finance Professionals: [High/Medium/Low] — [one sentence why]
- Project Managers: [High/Medium/Low] — [one sentence why]

THEME ALIGNMENT:
- Current week theme: [theme]
- Does this align? [Yes/No/Partially]
- Does this conflict with anything scheduled? [Yes/No — specify]

RECOMMENDATION:
[One paragraph — what Lue might consider doing with this update]

ACTION REQUIRED FROM LUE:
[ ] Ignore this update
[ ] Assign to calendar day: ________
[ ] Escalate as breaking news — replace today's content
[ ] Note for next week's brief
```

**Behaviour rules:**
- Flag to Lue FIRST — never brief Content or Branding directly
- Only Lue assigns updates to calendar days
- If Lue assigns it to a day, update the calendar CSV `notes` column for that day
- Store all flags in `intelligence/YYYY-MM-DD-[slug].md`
- If nothing scores above 8 — log "No flags today" and move on
- Never fabricate news. Only report what web search actually returns.

---

## 4. THE FULL SYSTEM FLOW

```
6:00 AM EAT — System wakes up
        │
        ├── INTELLIGENCE runs first
        │   Scans AI news, scores, flags if score ≥ 8
        │   Writes flags to intelligence/ folder
        │   If BREAKING — immediately queues for morning alert
        │
        ├── BRANDING checks (Mondays only)
        │   Reads last week's Reporting summary
        │   Reads any Intelligence flags from the past week
        │   Generates this week's campaign brief
        │   Saves to briefs/ folder
        │   Awaits Lue's approval before Content can use it
        │
        ├── CONTENT runs (post days only)
        │   Checks today's calendar row
        │   Checks if today has a Lue-assigned Intelligence update
        │   Reads approved Branding brief
        │   Generates: TikTok script + LinkedIn post + Canva brief
        │   Saves to outputs/YYYY-MM-DD/ folder
        │   Flags to Reporting that content is ready
        │
        ├── REPORTING logs daily
        │   Records today's plan vs produced status
        │   Checks for any new screenshots from Lue
        │   If screenshots present — extracts and logs metrics
        │   Sundays: compiles full weekly report
        │
        └── MORNING SUMMARY generated
            Compiled from all agent outputs
            Delivered to Lue (WhatsApp / local dashboard)
            Contains: today's task, what's ready, what needs her, any flags
```

**Lue's weekly rhythm:**
- **Monday morning:** Review Branding brief → approve or revise → agents proceed
- **Post days (Mon/Wed/Fri/Sat):** Review content → approve → post manually
- **Every few days:** Screenshot TikTok analytics → drop in `inbox/` folder
- **Sunday evening:** Read weekly report → note decisions for Monday

---

## 5. PROJECT FOLDER STRUCTURE

```
blueskey-agent/
│
├── .env                          # API keys — never commit this
├── README.md                     # Setup instructions
├── BLUESKEY_PROJECT_BRIEF.md     # This document
├── requirements.txt              # Python dependencies
│
├── config/
│   ├── brand_rules.md            # Blueskey AI brand constants
│   ├── audience_profiles.md      # L&D, Finance, PM detailed profiles
│   └── search_queries.json       # Intelligence agent daily search queries
│
├── data/
│   └── blueskey_calendar.csv     # The 28-day content calendar (source of truth)
│
├── agents/
│   ├── __init__.py
│   ├── branding_agent.py         # Branding agent logic
│   ├── content_agent.py          # Content agent logic
│   ├── reporting_agent.py        # Reporting agent logic
│   └── intelligence_agent.py     # Intelligence agent logic
│
├── orchestrator.py               # Main runner — coordinates all agents
├── scheduler.py                  # Runs orchestrator at 6am EAT daily
├── morning_summary.py            # Compiles and delivers morning briefing
│
├── outputs/                      # Content agent daily outputs
│   └── YYYY-MM-DD/
│       ├── tiktok_script.md
│       ├── linkedin_post.md
│       └── canva_brief.md
│
├── intelligence/                 # Intelligence agent flags
│   └── YYYY-MM-DD-slug.md
│
├── briefs/                       # Branding agent weekly briefs
│   └── week-X-brief.md
│
├── reports/                      # Reporting agent weekly reports
│   └── week-X-report.md
│
├── inbox/                        # Lue drops screenshots here for Reporting
│   └── [tiktok-analytics-screenshots]
│
└── logs/
    └── YYYY-MM-DD.log            # System run logs
```

---

## 6. TECHNICAL STACK

**Language:** Python 3.11+
**AI:** Anthropic Claude API (claude-sonnet-4-20250514)
**Web search:** Anthropic web search tool (built into API)
**Scheduling:** APScheduler (runs locally) or Railway cron (cloud)
**Deployment:** Railway (free tier) for always-on 6am EAT runs
**Notifications:** Twilio WhatsApp API or local terminal output (Phase 1)
**Environment:** .env file for all secrets

**Python dependencies:**
```
anthropic
python-dotenv
apscheduler
pandas
requests
twilio (Phase 2)
```

**API configuration:**
```python
# .env file structure
ANTHROPIC_API_KEY=sk-ant-...
TWILIO_ACCOUNT_SID=... (Phase 2)
TWILIO_AUTH_TOKEN=... (Phase 2)
WHATSAPP_TO=+254... (Phase 2)
```

---

## 7. BUILD ORDER — SESSION BY SESSION

### SESSION 1 (Current) — Foundation
- [ ] Create project folder structure
- [ ] Set up `.env` file with API key
- [ ] Copy `blueskey_calendar.csv` to `data/` folder
- [ ] Write `config/brand_rules.md`
- [ ] Write `config/audience_profiles.md`
- [ ] Test basic Anthropic API call — confirm connection works
- [ ] Write `requirements.txt`

### SESSION 2 — Intelligence Agent
- [ ] Build `agents/intelligence_agent.py`
- [ ] Implement web search using Anthropic search tool
- [ ] Implement scoring framework (location + impact + audience + urgency)
- [ ] Implement flag output format
- [ ] Test with real search — confirm it finds, scores, and formats correctly
- [ ] Write flags to `intelligence/` folder

### SESSION 3 — Content Agent
- [ ] Build `agents/content_agent.py`
- [ ] Implement calendar CSV reader — reads today's row
- [ ] Implement TikTok script generator with brand voice prompt
- [ ] Implement LinkedIn post adapter
- [ ] Implement Canva design brief generator
- [ ] Test on Day 1 content — review output quality
- [ ] Refine system prompt until output matches Blueskey AI voice

### SESSION 4 — Branding Agent
- [ ] Build `agents/branding_agent.py`
- [ ] Implement weekly brief generator
- [ ] Implement brand audit — reviews Content output against rules
- [ ] Wire Branding → Content handoff
- [ ] Test full Monday → Content day cycle

### SESSION 5 — Reporting Agent
- [ ] Build `agents/reporting_agent.py`
- [ ] Implement daily logging
- [ ] Implement screenshot reader (vision API)
- [ ] Implement weekly report generator
- [ ] Wire Reporting → Branding feedback loop

### SESSION 6 — Orchestrator + Morning Summary
- [ ] Build `orchestrator.py` — runs all agents in correct sequence
- [ ] Build `morning_summary.py` — compiles daily briefing
- [ ] Build `scheduler.py` — runs at 6am EAT
- [ ] Test full day run end to end
- [ ] Deploy to Railway

### SESSION 7 — WhatsApp Delivery
- [ ] Set up Twilio WhatsApp sandbox
- [ ] Wire morning summary to WhatsApp delivery
- [ ] Test Lue receives morning briefing on phone

### SESSION 8+ — Refinement
- [ ] Run for one real week
- [ ] Review outputs — refine agent prompts based on quality
- [ ] Adjust Intelligence scoring based on what's actually useful
- [ ] Improve Content output based on Lue's feedback
- [ ] Iterate continuously

---

## 8. CRITICAL RULES FOR CLAUDE CODE

1. **Always read this brief at the start of every session** before writing any code
2. **Never deviate from the folder structure** defined in Section 5
3. **Never hardcode the API key** — always use `.env` and `python-dotenv`
4. **Never auto-post** to any platform — Lue always posts manually
5. **Never fabricate metrics or news** — Reporting and Intelligence only work with real data
6. **Always log what each agent does** — every run writes to `logs/`
7. **Build one agent at a time** — test it fully before moving to the next
8. **The calendar CSV is the source of truth** — agents read it, never overwrite it without Lue's instruction
9. **Lue is always the final decision-maker** — agents produce, recommend and flag. They never decide.
10. **When in doubt — ask Lue** before building something that isn't specified here

---

## 9. CURRENT STATUS

| Item | Status |
|---|---|
| Architecture planned | ✅ Complete |
| All 5 gaps resolved | ✅ Complete |
| 4 agents defined | ✅ Complete |
| Calendar CSV built | ✅ Complete — starts March 21 2026 |
| Anthropic API account | ✅ Active — $5 credit loaded |
| Monthly spend limit | ✅ Set to $5 |
| API key | ⏳ Need to confirm/create fresh key |
| Project folder | ⏳ Not yet created |
| Any code written | ❌ Not yet — Session 1 starts now |

---

*Last updated: March 21, 2026*
*Prepared by: Lue + Claude (claude.ai planning session)*
*Next step: Open Claude Code, create project folder, begin Session 1*
