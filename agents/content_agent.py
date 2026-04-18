"""
AGENT 2: CONTENT AGENT
Role: Creator and Adapter

Reads today's row from blueskey_calendar.csv and produces complete,
ready-to-post content for every active channel. Never produces drafts.
Lue reviews, approves, and posts manually.

Run: python3 -m agents.content_agent
"""

import os
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

EAT = timezone(timedelta(hours=3))
logger = logging.getLogger(__name__)


class ContentAgent:

    MODEL = "claude-sonnet-4-6"

    def __init__(self, date_override: str | None = None):
        self.client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self.now_eat = datetime.now(EAT)
        self.date_str = date_override if date_override else self.now_eat.strftime("%Y-%m-%d")
        self._setup_logging()

        # Load static configs
        self.brand_rules = Path("config/brand_rules.md").read_text()
        self.audience_profiles = Path("config/audience_profiles.md").read_text()
        self.lue_voice = self._load_lue_voice()

        # Load today's calendar row
        self.today = self._load_today_calendar()

        # Load approved branding brief if one exists for this week
        self.branding_brief = self._load_branding_brief()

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
            logger.warning(f"No calendar row found for {self.date_str}.")
            return {}
        return rows.iloc[0].to_dict()

    def _load_lue_voice(self) -> str:
        """Load config/lue_voice.md. Warns and returns empty string if missing or unfilled."""
        voice_path = Path("config/lue_voice.md")
        if not voice_path.exists():
            logger.warning("Voice reference not found — content quality will be reduced")
            return ""
        text = voice_path.read_text().strip()
        # Treat the file as empty if every non-header line is a placeholder
        non_header_lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
        if all("[Fill in" in l for l in non_header_lines):
            logger.warning("Voice reference not found — content quality will be reduced")
            return ""
        return text

    def _load_branding_brief(self) -> str:
        """Load this week's brief only if Lue has approved it."""
        briefs_dir = Path("briefs")
        if not briefs_dir.exists():
            return ""
        week_num = self.today.get("week", "")
        brief_path = briefs_dir / f"week-{week_num}-brief.md"
        if brief_path.exists():
            return brief_path.read_text()
        # Fallback: most recent brief
        all_briefs = sorted(briefs_dir.glob("week-*-brief.md"))
        return all_briefs[-1].read_text() if all_briefs else ""

    def _brief_is_approved(self) -> bool:
        """Returns True only if Lue has approved this week's brief."""
        week_num = self.today.get("week", "")
        approval_path = Path("briefs") / f"week-{week_num}-approval.json"
        if not approval_path.exists():
            return False
        brief_path = Path("briefs") / f"week-{week_num}-brief.md"
        if brief_path.exists() and "[x] Yes" in brief_path.read_text():
            return True
        return False

    # ------------------------------------------------------------------
    # Guard checks
    # ------------------------------------------------------------------

    def _is_rest_day(self) -> bool:
        return str(self.today.get("profession", "")).strip().lower() == "rest day"

    def _has_intelligence_override(self) -> str | None:
        """Returns the intelligence note if Lue has assigned one, else None."""
        notes = str(self.today.get("notes", "")).strip()
        if notes and notes.lower() not in ("nan", "", "none"):
            return notes
        return None

    # ------------------------------------------------------------------
    # Shared system context for all Claude calls
    # ------------------------------------------------------------------

    def _build_system_prompt(self) -> str:
        if self.lue_voice:
            voice_section = f"""LUE'S VOICE REFERENCE:
The following is Lue's actual voice guide — her phrases, hooks, CTAs, and example scripts.
Study it carefully and match her style exactly before writing anything.

{self.lue_voice}"""
        else:
            voice_section = """LUE'S VOICE (fallback — fill in config/lue_voice.md for better results):
- Direct and slightly provocative — "here are things you may be sleeping on"
- Warm but no-nonsense — like a sharp colleague who is always 3 steps ahead
- Upskilling tone, not influencer tone — credible, not performative
- African context, global relevance
- Never corporate-speak. Never passive voice. Never "let me know your thoughts."
- Speaks to ONE specific profession at a time — never generic
- Shows the work — doesn't just describe it"""

        return f"""You are the Content Agent for Blueskey AI — an AI training startup founded by Lucy Mureithi (Lue), based in Nairobi, Kenya.

Your job is to write complete, ready-to-post content that sounds exactly like Lue.

{voice_section}

BRAND RULES:
{self.brand_rules}

AUDIENCE PROFILES:
{self.audience_profiles}

{"BRANDING BRIEF THIS WEEK:" + chr(10) + self.branding_brief if self.branding_brief else ""}

CRITICAL RULES:
- Every hook names a specific profession
- Every exercise uses a real, named AI tool (Claude — not "an AI tool")
- Every CTA comes from the CTA framework — never generic
- Content must be complete and ready-to-post — not a draft
- Match the week phase energy exactly{self._layer_instructions()}"""

    def _layer_instructions(self) -> str:
        layer = str(self.today.get("layer", "")).strip().upper()
        if layer.startswith("A"):
            return """

LAYER — AI NEWS:
This is an AI NEWS post. Lead with what just happened. Filter it through what it means for Kenya/Africa professionals. You are not reporting the news — you are translating it for a specific audience. Use the Intelligence Agent context if available in the calendar notes column."""
        if layer.startswith("B"):
            return """

LAYER — THINGS YOU DIDN'T KNOW:
This is a THINGS YOU DIDNT KNOW post. Lead with the surprise. The viewer assumes this is too technical or not possible — prove them wrong immediately. Accessible, no jargon, immediately practical."""
        if layer.startswith("C"):
            return """

LAYER — PROFESSION WORKFLOW:
This is a PROFESSION WORKFLOW post. Be specific to the profession named. Show the work — do not describe it. Every exercise must use a real named tool."""
        if layer.startswith("D"):
            return """

LAYER — DEVELOPER BUILD:
This is a DEVELOPER BUILD post. This is Lue showing her own work — not a tutorial for beginners. Outcome-led. Technical but not intimidating. The viewer is watching someone build, not being taught how to build."""
        return ""

    def _build_calendar_context(self, override_note: str | None = None) -> str:
        t = self.today
        if override_note:
            return f"""INTELLIGENCE OVERRIDE — Lue has assigned a breaking update to today's content.
This replaces the scheduled calendar content. Flag this clearly in the output.

BREAKING UPDATE ASSIGNED BY LUE:
{override_note}

Original scheduled content (for reference only):
Profession: {t.get('profession', '')}
Phase: {t.get('phase', '')}"""

        return f"""TODAY'S CALENDAR ROW:
Day: {t.get('day', '')} | Date: {t.get('date', '')} | Week: {t.get('week', '')}
Phase: {t.get('phase', '')}
Barrier to dissolve: {t.get('barrier', '')}
Profession: {t.get('profession', '')}
What you show: {t.get('what_you_show', '')}
What you say: {t.get('what_you_say', '')}
Exercise: {t.get('exercise', '')}
CTA: {t.get('cta', '')}
Channel: {t.get('channel', '')}
Format: {t.get('format', '')}
Filming note: {t.get('filming_note', '')}"""

    # ------------------------------------------------------------------
    # TikTok script (video)
    # ------------------------------------------------------------------

    def _generate_tiktok_script(self, calendar_context: str) -> str:
        is_saturday = str(self.today.get("profession", "")).strip().lower() == "all professions"
        swahili_note = "\n- Include at least one Swahili sentence — natural, unscripted feeling" if is_saturday else ""

        prompt = f"""{calendar_context}

Write a complete TikTok VIDEO SCRIPT for Blueskey AI. Word-for-word. Ready to read on camera.

STRUCTURE (strictly in this order):
1. HOOK (0-3 seconds) — One sharp, specific line. Names the profession. Scroll-stopping. No preamble.
2. BODY (3-50 seconds) — Conversational. One idea per line. "You" focused. Lead with the problem, then the shift.
3. EXERCISE — Tell the viewer exactly what to do. Name Claude specifically. Make it something they can do today on a real task — not hypothetical.
4. CTA (final 10 seconds) — Use the CTA from the calendar row. Never say "let me know your thoughts."{swahili_note}

FORMAT:
- Label each section clearly: [HOOK], [BODY], [EXERCISE], [CTA]
- Add B-roll/screen recording cues inline in italics like this: *[Show screen: open Claude.ai]*
- Target length: 30-60 seconds when read aloud at a natural pace
- Do not write stage directions outside of the inline cues
- Do not add a title or preamble — start directly with [HOOK]"""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=1024,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    # ------------------------------------------------------------------
    # TikTok carousel
    # ------------------------------------------------------------------

    def _generate_tiktok_carousel(self, calendar_context: str) -> str:
        is_saturday = str(self.today.get("profession", "")).strip().lower() == "all professions"
        swahili_note = "\n- Final slide must include at least one Swahili sentence" if is_saturday else ""

        prompt = f"""{calendar_context}

Write complete TikTok CAROUSEL COPY for Blueskey AI. Every slide is ready to design.

STRUCTURE:
- SLIDE 1 (Hook): Same energy as a video hook. One sharp line. Names the profession. Makes them swipe.
- SLIDES 2-5 (Body): One point per slide. Punchy. Visual. Each slide = one idea, max 2 lines.
- FINAL SLIDE (CTA): CTA from the calendar row + "Follow Blueskey AI" prompt.{swahili_note}

FORMAT:
Label each slide clearly:
SLIDE 1 — HOOK
[text]

SLIDE 2
[text]

...and so on through to the final slide.
Keep each slide's copy short enough to fit on a visual card."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=768,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    # ------------------------------------------------------------------
    # LinkedIn post
    # ------------------------------------------------------------------

    def _generate_linkedin_post(self, calendar_context: str) -> str:
        is_saturday = str(self.today.get("profession", "")).strip().lower() == "all professions"
        swahili_note = "\n- Include one Swahili sentence naturally within the post" if is_saturday else ""

        prompt = f"""{calendar_context}

Write a complete LinkedIn POST for Blueskey AI. Same core message as the TikTok content — adapted for LinkedIn.

RULES:
- 150-250 words
- Slightly more formal than TikTok but still direct — no corporate language
- Open with a strong first line (no "I am excited to share...")
- Same profession-specific angle — never generic
- Reference the same exercise/tool as the TikTok content
- End with one question that drives comments
- 3-5 hashtags maximum — placed at the end{swahili_note}

Do not add a title or preamble. Start directly with the opening line."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=512,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    # ------------------------------------------------------------------
    # LinkedIn carousel
    # ------------------------------------------------------------------

    def _generate_linkedin_carousel(self, calendar_context: str) -> str:
        is_saturday = str(self.today.get("profession", "")).strip().lower() == "all professions"
        swahili_note = "\n- One slide must include at least one Swahili sentence naturally" if is_saturday else ""

        prompt = f"""{calendar_context}

Write a LinkedIn CAROUSEL COPY BRIEF for Blueskey AI. This is structured slide-by-slide copy, ready to paste directly into a Canva template.

VOICE:
- Lue's voice — direct, warm, slightly provocative. Same energy as the TikTok script but adapted for LinkedIn's professional register.
- LinkedIn readers pause and read. They don't scroll as fast. Each slide can breathe slightly more than TikTok.
- Still no corporate language. Still no passive voice. Still profession-specific throughout.{swahili_note}

SLIDE STRUCTURE (maximum 8 slides):
- SLIDE 1 — HOOK: One sharp line. Names the profession. Makes them swipe. No preamble.
- SLIDE 2 — PROBLEM: The pain point or assumption you're dissolving. One idea, 2-3 lines max.
- SLIDES 3–6 — BODY: One point per slide. Each = one idea. Build on the previous. Max 3 short lines per slide.
- SLIDE 7 — EXERCISE: Exactly what to do. Name Claude specifically. Real task, not hypothetical.
- SLIDE 8 — CTA: Close with the CTA from the calendar row. One question that drives comments.

RULES:
- Each slide must stand alone — readable without context from surrounding slides
- Label every slide with its role (HOOK, PROBLEM, BODY, EXERCISE, CTA)
- Keep copy tight — this goes on visual cards, not a blog post
- Name Claude specifically in the exercise slide — never "an AI tool"
- No preamble, no title — start directly with SLIDE 1

AFTER THE SLIDES, ADD:

CAPTION:
[LinkedIn post caption — 2-4 sentences summarising the carousel, written in Lue's voice. End with a question. Include 3-5 hashtags at the end.]

CANVA NOTES:
[One line per slide where emphasis or tone needs to be flagged for the designer — e.g. "Slide 1: bold contrast, short line dominates the card" or "Slide 7: screen recording visual works here"]

FORMAT — use this exactly:

SLIDE 1 — HOOK
[text]

SLIDE 2 — PROBLEM
[text]

SLIDE 3 — [role]
[text]

...

CAPTION:
[text]

CANVA NOTES:
[text]"""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=1500,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    # ------------------------------------------------------------------
    # Canva design brief
    # ------------------------------------------------------------------

    def _generate_canva_brief(self, calendar_context: str) -> str:
        fmt = str(self.today.get("format", "Video")).strip()
        profession = str(self.today.get("profession", "")).strip()

        prompt = f"""{calendar_context}

Write a CANVA DESIGN BRIEF for the Blueskey AI content team.

The post format is: {fmt}
The profession being addressed: {profession}

BRAND COLOURS: Navy #00286E | Gold #ffc905 | Sky Blue #ffffff

INCLUDE THESE SECTIONS:

TIKTOK ASSET (1080x1920)
- Background colour: [pick from brand palette — specify hex]
- Headline text: [max 6 words — the hook distilled]
- Supporting text: [1 short line if needed]
- Visual direction: [what should be shown or illustrated]
- Brand elements: [logo placement, colour accents]

LINKEDIN ASSET (1200x628)
- Background colour: [pick from brand palette — specify hex]
- Headline text: [max 6 words — adapted for LinkedIn]
- Supporting text: [1 short line]
- Visual direction: [adapted for landscape format]
- Brand elements: [logo placement, colour accents]

Keep the brief practical and specific — the designer should be able to execute without asking questions."""

        message = self.client.messages.create(
            model=self.MODEL,
            max_tokens=1024,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()

    # ------------------------------------------------------------------
    # Hashtag validation
    # ------------------------------------------------------------------

    def _fix_hashtags(self, text: str) -> str:
        """Ensure #BlueskeyAI is always spelled correctly."""
        import re
        # Catch any case-variant or typo of BlueskeyAI
        return re.sub(r"#[Bb]lu[ea]?s?[ck]e?y\s?[Aa][Ii]", "#BlueskeyAI", text)

    # ------------------------------------------------------------------
    # Save outputs
    # ------------------------------------------------------------------

    def _save_outputs(self, tiktok: str, linkedin: str | None = None, overridden: bool = False) -> Path:
        output_dir = Path("outputs") / self.date_str
        output_dir.mkdir(parents=True, exist_ok=True)

        override_banner = "⚠️  INTELLIGENCE OVERRIDE — This replaces today's scheduled content. Lue assigned this.\n\n" if overridden else ""

        (output_dir / "tiktok_script.md").write_text(override_banner + self._fix_hashtags(tiktok))
        if linkedin is not None:
            (output_dir / "linkedin_copy_brief.md").write_text(override_banner + self._fix_hashtags(linkedin))

        logger.info(f"Outputs saved to {output_dir}/")
        return output_dir

    # ------------------------------------------------------------------
    # Main daily run
    # ------------------------------------------------------------------

    def run_daily(self) -> dict:
        logger.info(f"=== Content Agent — Daily Run — {self.date_str} ===")

        if not self.today:
            logger.error("No calendar row found. Cannot produce content.")
            return {"date": self.date_str, "status": "error", "reason": "No calendar row found."}

        # Rest day — do nothing
        if self._is_rest_day():
            logger.info("Rest day — no content produced.")
            return {"date": self.date_str, "status": "rest_day"}

        # Approval gate — brief must be approved by Lue before content can be generated
        if not self._brief_is_approved():
            week_num = self.today.get("week", "?")
            logger.warning(
                f"Week {week_num} brief has not been approved. "
                f"Run `python3 approve_brief.py {week_num}` to unblock content generation."
            )
            return {"date": self.date_str, "status": "blocked", "reason": f"Week {week_num} brief not approved."}

        # Check for intelligence override from Lue
        override_note = self._has_intelligence_override()
        overridden = override_note is not None
        if overridden:
            logger.info(f"Intelligence override active: {override_note[:80]}...")

        calendar_context = self._build_calendar_context(override_note)
        fmt = str(self.today.get("format", "Video")).strip().lower()

        # Generate TikTok content (video or carousel)
        logger.info("Generating TikTok content...")
        if "carousel" in fmt:
            tiktok = self._generate_tiktok_carousel(calendar_context)
        else:
            tiktok = self._generate_tiktok_script(calendar_context)

        # Generate LinkedIn carousel (only if scheduled in calendar)
        linkedin_scheduled = str(self.today.get("linkedin", "")).strip().lower() == "yes"
        if linkedin_scheduled:
            logger.info("Generating LinkedIn carousel...")
            linkedin = self._generate_linkedin_carousel(calendar_context)
        else:
            linkedin = None
            logger.info(f"LinkedIn skipped for {self.date_str} — not scheduled in calendar.")

        # Save all outputs
        output_dir = self._save_outputs(tiktok, linkedin, overridden)

        logger.info(f"=== Content Agent complete — outputs in {output_dir} ===")

        return {
            "date": self.date_str,
            "status": "produced",
            "overridden": overridden,
            "profession": self.today.get("profession", ""),
            "format": fmt,
            "linkedin": linkedin_scheduled,
            "output_dir": str(output_dir),
        }


# ------------------------------------------------------------------
# Direct run
# ------------------------------------------------------------------

if __name__ == "__main__":
    agent = ContentAgent()
    result = agent.run_daily()

    print(f"\n--- CONTENT AGENT SUMMARY ---")
    print(f"Date:       {result['date']}")
    print(f"Status:     {result['status']}")

    if result["status"] == "produced":
        print(f"Profession: {result['profession']}")
        print(f"Format:     {result['format']}")
        if result.get("overridden"):
            print("NOTE: Intelligence override active — scheduled content replaced.")
        print(f"\nOutputs written to: {result['output_dir']}/")
        print("  - tiktok_script.md")
        print("  - linkedin_copy_brief.md")
        print("  - canva_brief.md")
