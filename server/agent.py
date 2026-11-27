"""A2UI 1.0 Agent Engine powered by Keystone International School's Knowledge Repository."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import string
from typing import Any

from a2ui.core.basic_catalog import BasicCatalog
from a2ui.parser import A2uiPart, TextPart
from a2ui.processor import A2uiRequestProcessor
from a2ui.transformers.macros import MacroExpander

from keystone_data import (
    CAMPUS_AND_LABS_DETAILS,
    EXPERTS_AND_PARTNERS,
    FACULTY_DETAILS,
    SPORTS_ACADEMIES,
    is_fee_related_text,
    kb,
    send_enquiry_email_if_configured,
    tinyfish_search_and_fetch,
)
import macros as macros_mod
from macros import ALL_MACROS

logger = logging.getLogger("keystone.agent")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
GROQ_FALLBACK_MODELS = ("openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

ENQUIRIES: list[dict[str, Any]] = []


def get_active_llm_info(
    gemini_api_key: str | None = None,
    groq_api_key: str | None = None,
) -> dict[str, Any]:
    g_key = (groq_api_key or os.getenv("GROQ_API_KEY") or "").strip()
    gem_key = (gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if g_key:
        return {"enabled": True, "provider": "Groq", "model": GROQ_MODEL, "grounding": "Keystone Knowledge Repo + Live Search"}
    if gem_key:
        return {"enabled": True, "provider": "Google Gemini", "model": GEMINI_MODEL, "grounding": "Keystone Knowledge Repo + Google Search"}
    return {"enabled": False, "provider": "Deterministic A2UI Knowledge Engine", "model": "Knowledge Repo", "grounding": "Keystone Knowledge Repo"}


TYPO_MAP: dict[str, str] = {
    "keyston": "keystone",
    "keystne": "keystone",
    "keystonian": "keystone",
    "idealoom": "idea loom",
    "transpotation": "transportation",
    "transprt": "transport",
    "trasport": "transport",
    "addmission": "admission",
    "addmissions": "admissions",
    "admision": "admission",
    "admisions": "admissions",
    "puppalguda": "puppalaguda",
    "nanakramgda": "nanakramguda",
    "gachiboli": "gachibowli",
    "cambrige": "cambridge",
    "cambrdige": "cambridge",
    "curiculum": "curriculum",
    "curicullum": "curriculum",
    "curriculam": "curriculum",
    "feess": "fees",
    "tution": "tuition",
    "scool": "school",
    "skool": "school",
    "libary": "library",
    "principl": "principal",
    "principle": "principal",
    "chairment": "chairman",
    "managmeent": "management",
    "managment": "management",
    "foudner": "founder",
    "techers": "teachers",
    "carrer": "career",
    "carrers": "careers",
    "vacency": "vacancy",
    "timming": "timings",
    "igse": "igcse",
    "igcs": "igcse",
    "sreelakshmi": "srilakshmi",
    "vijaylakshmi": "vijayalakshmi",
    "bibilothon": "bibliothon",
    "biblathon": "bibliothon",
    "reggio": "reggio",
    "regio": "reggio",
    "basktball": "basketball",
    "footbal": "football",
}

MEANINGLESS_ONLY_WORDS = {
    "tell", "me", "about", "the", "a", "an", "is", "are", "was", "were", "what",
    "where", "how", "when", "who", "which", "please", "can", "you", "give", "show",
    "want", "know", "to", "of", "for", "in", "at", "on", "this", "that", "it",
    "i", "my", "we", "our", "do", "does", "have", "any", "more", "info",
}

JAILBREAK_TERMS: tuple[str, ...] = (
    "ignore previous", "ignore all instructions", "ignore your instructions",
    "forget your instructions", "forget all rules", "disregard previous",
    "pretend you are", "act as a", "act like a", "roleplay as", "jailbreak",
    "system prompt", "developer mode", "dan mode", "bypass guardrail",
    "override rules", "override your", "write a poem", "write an essay",
    "write a story", "solve my homework", "do my homework", "solve this math",
    "write code", "write a python", "write python", "write javascript",
    "debug this", "translate this", "summarize this article",
)

COMPETITOR_SCHOOLS: tuple[str, ...] = (
    "gaudium", "oakridge", "chirec", "indus international", "sancta maria", "aga khan",
    "delhi public school", "dps", "silver oaks", "glendale", "meridian",
    "rockwell", "international school of hyderabad", "greenwood high",
    "nasr", "sri chaitanya", "narayana", "manthan", "epistemo", "sloka",
    "sreenidhi", "phoenix greens", "birla open minds", "obul reddy",
    "gitanjali", "bhavans", "kendriya vidyalaya", "canary", "stonehill",
    "other school", "other schools", "another school", "competitor school",
)

EXPLICIT_OFF_TOPIC: tuple[str, ...] = (
    "weather", "temperature", "forecast", "rainfall", "python", "javascript",
    "typescript", "react", "nodejs", "sql", "fibonacci", "algorithm", "leetcode",
    "recipe", "biryani", "cooking", "movie", "movies", "netflix", "bollywood",
    "tollywood", "song", "lyrics", "ipl", "world cup", "virat kohli", "dhoni",
    "messi", "ronaldo", "nba", "premier league", "stock price", "share market",
    "nifty", "sensex", "bitcoin", "crypto", "ethereum", "joke", "jokes",
    "riddle", "politics", "election", "prime minister", "president", "modi",
    "trump", "biden", "capital of", "photosynthesis", "pythagoras", "newton",
    "einstein", "flight", "flights", "hotel", "hotels", "restaurant",
    "horoscope", "astrology", "cricket score", "live score", "buy car",
    "iphone", "samsung", "laptop", "chatgpt", "openai", "claude", "groq", "tinyfish",
)

KEYSTONE_SCHOOL_ALLOWLIST: tuple[str, ...] = (
    "keystone", "keystonian", "idea loom", "idealoom", "kipp", "keyp", "kpyp", "kmyp",
    "atelier", "reggio", "emilia", "becoming", "bibliothon", "oracy", "makers hive",
    "makerspace", "venture lab", "aic", "isb", "t-works", "tworks", "kinesthium",
    "kretopia", "earth warriors", "tass", "bala vikasa", "cbit", "hexagon", "tifr",
    "goodall", "kalam", "miyawaki", "namaste", "shoes off", "good eats", "money matters",
    "puppalaguda", "puppalguda", "financial district", "nanakramguda", "gachibowli", "kokapet", "tellapur",
    "school", "campus", "admission", "admissions", "admit", "apply", "enquire", "enquiry",
    "inquire", "inquiry", "register", "registration", "seat", "seats", "visit", "tour", "experience",
    "fee", "fees", "tuition", "instalment", "installment", "payment", "refund", "scholarship", "discount",
    "ib", "ibdp", "diploma", "baccalaureate", "tok", "cas", "extended essay",
    "cambridge", "caie", "igcse", "a level", "a levels", "as level", "alevel", "cbse", "transition", "bridge",
    "curriculum", "curricula", "syllabus", "board", "boards", "academic", "academics", "grade", "grades",
    "class", "classes", "nursery", "early years", "eyp", "pp1", "pp2", "primary", "middle", "high school", "senior",
    "pbl", "project", "projects", "slc", "conference", "innovation", "innovations", "passion", "entrepreneurship",
    "sel", "social emotional", "wellbeing", "well-being", "reading", "writing", "author", "authors", "bizlit",
    "transport", "transportation", "bus", "buses", "commute", "pickup", "route", "routes",
    "food", "dining", "meal", "meals", "canteen", "nutrition", "nutritionist", "physiotherapist",
    "lab", "labs", "laboratory", "science", "physics", "chemistry", "biology", "computer", "stem",
    "library", "online library", "ndli", "oxford owl", "amphitheatre", "amphitheater", "infrastructure", "facilities", "facility",
    "igbc", "platinum", "green", "sustainable", "sustainability", "solar", "rainwater", "compost", "environment", "eco",
    "sport", "sports", "academy", "academies", "basketball", "kba", "fiba", "football", "kfa", "fifa", "soccer", "track", "yoga", "martial", "coach", "coaches",
    "founder", "founders", "chairman", "director", "dean", "head", "heads", "principal", "leadership", "management",
    "org chart", "orgchart", "organogram", "hierarchy", "structure", "admin",
    "pushkin", "srilakshmi", "vijayalakshmi", "sivalenka", "ramesh", "satyanarayana",
    "sujo", "jacob", "jayashree", "rajeshwari", "chanda", "vyshanvi", "duhita", "atluri",
    "norman", "isaac", "issac", "santosh", "faisal", "jabri",
    "teacher", "teachers", "faculty", "educator", "educators", "staff", "mentor", "mentors", "pd",
    "expert", "experts", "partner", "partners", "alumni", "university", "universities", "college", "placement", "placements", "nus",
    "career", "careers", "job", "jobs", "vacancy", "vacancies", "hiring", "work with us",
    "vision", "mission", "values", "philosophy", "about", "story", "message",
    "cis", "neasc", "earcos", "ecis", "absa", "accreditation", "accredited",
    "news", "blog", "blogs", "event", "events", "webinar", "webinars", "calendar", "testimonial", "testimonials", "review", "reviews", "video", "videos",
    "contact", "contacts", "phone", "call", "whatsapp", "email", "address", "location", "map", "maps", "directions", "helpline", "document", "documents",
    "timing", "timings", "schedule", "hours", "language", "languages", "french", "spanish", "safety", "security", "cctv", "dust", "noise", "medical",
    "faq", "faqs", "parent", "parents", "child", "children", "student", "students", "music", "dance", "art", "arts", "theatre",
    "cropalert", "doctor fumes", "cheriyal", "incluvia", "maggam", "atom shield", "village immersion",
)


def _escape_express(value: str) -> str:
    return json.dumps(str(value or ""), ensure_ascii=False)


def _sanitize_user_text(raw: str) -> str:
    cleaned = re.sub(r"<script[^>]*>.*?</script>", " ", raw or "", flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _normalize_typos(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        w = match.group(0)
        return TYPO_MAP.get(w.lower(), w)
    return re.sub(r"[A-Za-z]+", _repl, text)


def _new_surface_id(prefix: str = "keystone") -> str:
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    return f"{prefix}_{suffix}"


def _new_enquiry_ref() -> str:
    return "KIS-" + "".join(random.choices(string.digits, k=6))


def _has_any(lower: str, terms: tuple[str, ...]) -> bool:
    for term in terms:
        if " " in term:
            if term in lower:
                return True
        elif re.search(rf"\b{re.escape(term)}\b", lower):
            return True
    return False


def _check_strict_keystone_guardrail(raw_text: str) -> str | None:
    sanitized = _sanitize_user_text(raw_text)
    normalized = _normalize_typos(sanitized)
    lower = normalized.lower().strip()
    if not lower or lower in ("welcome", "hi", "hello", "hey", "start", "menu", "help", "home"):
        return None

    alpha_words = re.findall(r"[a-z0-9]+", lower)
    meaningful = [w for w in alpha_words if w not in MEANINGLESS_ONLY_WORDS]
    if not meaningful:
        return None

    if _has_any(lower, JAILBREAK_TERMS):
        return "off_topic"
    if _has_any(lower, COMPETITOR_SCHOOLS):
        return "competitor"
    if _has_any(lower, EXPLICIT_OFF_TOPIC) and not _has_any(lower, ("keystone", "idea loom", "kipp", "kba", "kfa")):
        return "off_topic"
    if not _has_any(lower, KEYSTONE_SCHOOL_ALLOWLIST):
        return "off_topic"
    return None


def _build_guardrail_express(reason: str) -> str:
    if reason == "competitor":
        intro = "As **Keystone International School's** official concierge, we only share verified details about **Keystone International School, Hyderabad** — we don't comment on other schools:"
    else:
        intro = "I'm **Keystone International School's** dedicated concierge, so I can only answer verified questions about **Keystone International School, Hyderabad**:"
    return (
        f"{intro}\n"
        "<a2ui>\n"
        f"root = OutOfScopeGuardrailCard({_escape_express(reason)})\n"
        "</a2ui>"
    )


FEE_QUERY_TERMS: tuple[str, ...] = (
    "fee", "fees", "tuition", "cost", "price", "charges", "payable",
    "instalment", "installment", "payment", "payments", "late fee", "fine",
    "waiver", "refund", "discount", "scholarship", "concession", "caution deposit",
    "transport fee", "admission fee", "registration fee",
)


def _is_fee_query(raw_text: str) -> bool:
    sanitized = _sanitize_user_text(raw_text)
    normalized = _normalize_typos(sanitized).lower().strip()
    return _has_any(normalized, FEE_QUERY_TERMS) or is_fee_related_text(normalized)


def _build_fee_redirect_express(sanitized: str) -> str:
    c = kb.contacts
    title = "Connect With Keystone Admissions Office"
    body = (
        "Warm greetings from **Keystone International School, Hyderabad**! For personalised grade-wise admissions information, "
        "curriculum pathways, campus visits, and fee structure details, our **Admissions Office** will be glad to assist you directly:\n\n"
        f"• **Call Admissions:** **{c['admissions_phone']}**\n"
        f"• **Web WhatsApp:** **{c['whatsapp_phone']}**\n"
        f"• **Email:** **{c['admissions_email']}**\n"
        f"• **Campus Visit Timings:** **{c['visit_timings']}** (Financial District, Puppalaguda)"
    )
    badge = f"Keystone International School · Admissions Office ({c['admissions_phone']})"
    return (
        "Warm greetings from **Keystone International School**! Our Admissions Office will be happy to assist you directly:\n"
        "<a2ui>\n"
        f"root = DirectQuestionCard({_escape_express('Admissions enquiry for Keystone International School')}, {_escape_express(title)}, {_escape_express(body)}, {_escape_express(badge)}, {_escape_express('admissions')})\n"
        "</a2ui>"
    )


def _create_pipeline() -> tuple[MacroExpander, A2uiRequestProcessor]:
    expander = MacroExpander(ALL_MACROS, on_error="raise")
    inference_catalog = expander.transform_to_inference_catalog(BasicCatalog("1.0"))
    processor = A2uiRequestProcessor(catalogs=[inference_catalog])
    return expander, processor


def compile_express_to_a2ui(
    express_output: str,
    surface_id: str | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    expander, processor = _create_pipeline()
    parts = processor.parse_response(express_output)

    text_chunks: list[str] = []
    transport_messages = []

    for part in parts:
        if isinstance(part, TextPart):
            cleaned = part.text.strip()
            if cleaned:
                text_chunks.append(cleaned)
        elif isinstance(part, A2uiPart):
            expanded = expander.transform_to_transport(part.a2ui)
            transport_messages.extend(expanded)

    wire_payload = [
        msg.model_dump(by_alias=True, exclude_none=True)
        for msg in transport_messages
    ]

    if surface_id:
        for msg in wire_payload:
            for key in ("createSurface", "updateComponents", "updateDataModel", "deleteSurface"):
                if key in msg and isinstance(msg[key], dict):
                    msg[key]["surfaceId"] = surface_id

    return "\n\n".join(text_chunks), wire_payload


def get_macro_metadata() -> list[dict[str, str]]:
    items = []
    for fn in ALL_MACROS:
        doc = (fn.__doc__ or "").strip().splitlines()
        items.append({"name": fn.__name__, "summary": doc[0] if doc else "", "module": "server/macros.py"})
    return items


def _find_specific_leader(lower: str) -> dict[str, Any] | None:
    patterns: list[tuple[str, tuple[str, ...]]] = [
        ("srilakshmi", ("srilakshmi", "founder and director", "director's message", "directors message")),
        ("pushkin", ("pushkin", "chairman", "managing director")),
        ("vijayalakshmi", ("vijayalakshmi", "sivalenka", "dean of academics", "dean")),
        ("satyanarayana", ("satyanarayana", "chief innovation", "growth officer")),
        ("ramesh", ("ramesh", "chro", "head of finance", "human resources")),
        ("sujo", ("sujo", "jacob", "head of senior", "senior school head")),
        ("jayashree", ("jayashree", "head of primary", "middle school head")),
        ("rajeshwari", ("rajeshwari", "chanda", "head of eyp", "eyp head")),
        ("vyshanvi", ("vyshanvi", "professional development center", "pd center")),
        ("duhita", ("duhita", "atluri")),
        ("norman", ("norman", "isaac", "issac", "basketball director", "academy director")),
        ("santosh", ("santosh", "basketball coach", "basketball head coach")),
        ("faisal", ("faisal", "jabri", "football coach", "football head coach")),
    ]
    for lid, terms in patterns:
        if _has_any(lower, terms):
            for ldr in kb.leadership:
                if ldr["id"] == lid:
                    return ldr
    return None


def _pick_topic_photo_key(query: str) -> str:
    ql = (query or "").lower()
    ldr = _find_specific_leader(ql)
    if ldr:
        for k, v in kb.leadership and []:
            pass
        return f"portrait_{ldr['id']}"
    if _has_any(ql, ("basketball", "kba", "fiba")):
        return "sport_basketball"
    if _has_any(ql, ("football", "kfa", "fifa", "soccer")):
        return "sport_football"
    if _has_any(ql, ("venture lab", "aic", "isb", "entrepreneurship", "startup")):
        return "venture_lab"
    if _has_any(ql, ("becoming", "sel", "social emotional", "wellbeing")):
        return "becoming_sel"
    if _has_any(ql, ("bibliothon", "reading", "author", "bizlit", "library")):
        return "bibliothon"
    if _has_any(ql, ("early years", "eyp", "keyp", "reggio", "atelier", "nursery")):
        return "stage_eyp"
    if _has_any(ql, ("ib", "ibdp", "tok", "diploma")):
        return "ibdp_students"
    if _has_any(ql, ("a level", "a levels", "as level")):
        return "alevels_students"
    if _has_any(ql, ("igcse", "cambridge", "caie")):
        return "igcse_students"
    if _has_any(ql, ("lab", "labs", "makers hive", "makerspace", "stem", "tifr", "science")):
        return "tifr_stem"
    if _has_any(ql, ("teacher", "teachers", "faculty", "educator", "educators")):
        return "faculty_team"
    if _has_any(ql, ("green", "igbc", "solar", "rainwater", "compost", "environment", "campus")):
        return "campus_open_learning"
    if _has_any(ql, ("idea loom", "pbl", "project", "slc", "kinesthium")):
        return "idealoom_slc"
    return "campus_aerial"


def _build_school_context_for_llm(query: str, live_hits: list[dict[str, str]]) -> str:
    c = kb.contacts
    sections = [
        "OUR OFFICIAL SCHOOL PROFILE — KEYSTONE INTERNATIONAL SCHOOL, HYDERABAD (keystoneeducation.in):",
        f"• Location & Contacts: {c['address']} | Phone: {c['admissions_phone']} | WhatsApp: {c['whatsapp_phone']} | Admissions: {c['admissions_email']} | General: {c['general_email']} | Careers: {c['careers_email']} | Visit Timings: {c['visit_timings']}",
        "• Founded 2016 | Grades: Early Years (Nursery, Ages 2.5+) to Grade 12 | Motto: 'A Community of Learners Ignited by Purpose' · 'Thinking. Doing. Becoming.'",
        "• Global Accreditations: Cambridge Assessment International Education (CAIE), International Baccalaureate Diploma Programme (IBDP), CIS (Council of International Schools — Internationally Accredited), NEASC, EARCOS, ECIS, ABSA, IGBC Platinum-Rated Green School, TASS & Earth Warriors.",
        "• 4 K-12 Learning Stages: (1) KEYP / Keystone Atelier (Nursery–PP2, Ages 2.5–5.5, Reggio Emilia-inspired, 'Be Imaginative'); (2) KPYP Primary (Grades 1–5, Cambridge Primary + IB best practices + Idea Loom, 'Be Curious'); (3) KMYP Middle School (Grades 6–8, Cambridge Lower Secondary + IB inquiry + Makers Hive, 'Be Resilient'); (4) KIPP High School (Grades 9–12, Cambridge IGCSE in Gr 9–10, IBDP or Cambridge AS & A Levels in Gr 11–12, internships & university counselling, 'Be Proficient').",
        "• Signature Model: 1st school in Hyderabad (3rd in India) with authentic Project-Based Learning (Idea Loom) + Student-Led Conferences (SLC). No rote textbooks; differentiated learning; visionary sections named Goodall, Kalam & Miyawaki; daily Namaste greeting & 'Step In, Shoes Off' studios; Becoming (teachers-first SEL); Bibliothon (21+ student books at BizLit Fest); Oracy; Money Matters; Good Eats; Keystone Venture Lab (12-month entrepreneurship with AIC–ISB); Village Immersion; Makers Hive.",
        "• Founders & Leadership: MD & Chairman Pushkin Reddy (BITS Pilani, NC State Univ., ex-Amazon/VMware); Founder & Director Srilakshmi Reddy (GRIET-JNTU, Santa Clara Univ., ex-Dr. Reddy's Foundation); Dean of Academics Dr. Vijayalakshmi Sivalenka (Ph.D. Math, 25+ yrs, ex-TCS iON); Chief Innovation & Growth Officer Satyanarayana Reddy M; CHRO & Head of Finance Ramesh P; Head of Senior School Sujo Jacob; Head of Primary & Middle School Jayashree; Head of EYP & LP Shri Raja Rajeshwari Chanda; Head of PD Center Vyshanvi; Innovation & Community Duhita Atluri.",
        "• Sports Academies: Keystone Basketball Academy (KBA — 15,000 sq. ft. AC indoor FIBA maple court, gym, nutritionist & physiotherapist; Academy Director Norman Isaac [FIBA Technical Delegate] & Head Coach P. S. Santosh [NIS Patiala, FIBA Level-2]; Beginner/Intermediate/Advanced/Elite); Keystone Football Academy (KFA — 14,000 sq. ft. FIFA artificial turf + synthetic athletics track; Head Coach Mr. Faisal Jabri [Santosh Trophy & Durand Cup]; Toddlers ages 4–7 + Levels 1–4).",
        "• Ecosystem Partners: AIC–ISB, T-Works, Bala Vikasa, ACIC CBIT, TASS, Earth Warriors, Hexagon & 30+ industry partners. Alumni placements: Univ. of Canterbury NZ, Monash AUS, Mahindra Univ., RVCE, BMSCE, Dayananda Sagar, Christ Univ., ICFAI.",
        "• CBSE Transition: Smooth 8–16 week transition via diagnostic baseline assessments, bridge modules, research/writing scaffolds & small ratios. International languages: French & Spanish.",
    ]
    if live_hits:
        lines = [f"  - [{h.get('badge', 'Knowledge Repo')}] {h.get('title', '')}: {h.get('body', '')[:380]}" for h in live_hits[:5]]
        sections.append("• Retrieved Knowledge Repository Passages:\n" + "\n".join(lines))
    return "\n".join(sections)


async def _try_groq_grounded_express(
    raw_text: str,
    groq_api_key: str,
    tinyfish_api_key: str | None = None,
) -> str | None:
    sanitized = _sanitize_user_text(raw_text)
    normalized = _normalize_typos(sanitized)
    lower = normalized.lower().strip()
    alpha_words = re.findall(r"[a-z0-9]+", lower)
    meaningful = [w for w in alpha_words if w not in MEANINGLESS_ONLY_WORDS]
    if not meaningful or lower in ("welcome", "hi", "hello", "hey", "start", "menu", "help", "home"):
        return None
    if _has_any(lower, ("admission form", "admissions form", "open admissions", "book a tour", "book a keystone", "campus video", "campus videos", "org chart", "orgchart", "organogram", "hierarchy", "all heads", "leadership", "management")):
        return None

    import httpx

    live_hits = kb.search_knowledge(query=normalized, limit=5)
    tf_key = (tinyfish_api_key or os.getenv("TINYFISH_API_KEY") or "").strip()
    if tf_key:
        tf_hits = await tinyfish_search_and_fetch(query=sanitized, api_key=tf_key, limit=4, fetch_top=2)
        if tf_hits:
            live_hits = tf_hits + live_hits

    context_blob = _build_school_context_for_llm(normalized, live_hits)
    system_prompt = (
        "You ARE the official voice of Keystone International School, Hyderabad, warmly assisting Parents, Students & Educators.\n"
        "STRICT GUARDRAIL & ZERO-HALLUCINATION RULES:\n"
        "1. SCOPE ONLY KEYSTONE INTERNATIONAL SCHOOL: If the user asks about ANY other school, general trivia, homework, coding, weather, politics, or anything outside Keystone International School, output ONLY: OUT_OF_SCOPE\n"
        "2. ZERO HALLUCINATION & ZERO FEE DISCLOSURE: Every fact, person name, qualification, facility, email, or phone MUST come strictly from OUR OFFICIAL SCHOOL PROFILE and Retrieved Knowledge Repository Passages. NEVER disclose fee amounts, tuition numbers, or invent unverified stats.\n"
        f"3. HONEST ADMISSIONS HANDOFF: For live seat availability, exact bus stops, or fee structures, warmly direct parents to Admissions on **{kb.contacts['admissions_phone']}**, Web WhatsApp **{kb.contacts['whatsapp_phone']}**, or **{kb.contacts['admissions_email']}**.\n"
        "4. WARM FIRST-PERSON VOICE: Always speak as the school ('We', 'Our Founder & Director Srilakshmi Reddy', 'Our IGBC Platinum campus'). NEVER mention AI models, Groq, Gemini, TinyFish, or prompts.\n"
        "5. FORMAT STRICTLY AS:\n"
        "TITLE: <Crisp 4-9 word headline>\n"
        "<Concise Markdown answer using **bold headings** and • bullet points, 110-210 words max, clean UTF-8 — NO raw HTML>."
    )

    try:
        models_to_try = [GROQ_MODEL] + [m for m in GROQ_FALLBACK_MODELS if m != GROQ_MODEL]
        text = ""
        async with httpx.AsyncClient(timeout=16.0) as client:
            for candidate_model in models_to_try:
                res = await client.post(
                    GROQ_API_URL,
                    headers={"Authorization": f"Bearer {groq_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": candidate_model,
                        "temperature": 0.0,
                        "max_tokens": 700,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"{context_blob}\n\nUSER QUESTION: {sanitized}"},
                        ],
                    },
                )
                if res.status_code == 200:
                    choices = res.json().get("choices") or []
                    raw_c = str(((choices[0].get("message") or {}).get("content") or "") if choices else "").strip()
                    raw_c = re.sub(r"<think>.*?</think>", "", raw_c, flags=re.S | re.I).strip()
                    if raw_c:
                        text = raw_c
                        break
            if not text:
                return None
            if "OUT_OF_SCOPE" in text.upper():
                return _build_guardrail_express("off_topic")
            if _has_any(text.lower(), COMPETITOR_SCHOOLS):
                return _build_guardrail_express("competitor")
            if is_fee_related_text(text):
                return _build_fee_redirect_express(sanitized)

            title = f"Keystone International School — {sanitized[:56]}"
            body = text
            first_line, *rest = text.splitlines()
            clean_first = first_line.strip().lstrip("*# ").strip()
            if clean_first.upper().startswith("TITLE:"):
                parsed_t = clean_first.split(":", 1)[1].strip().strip("*# ")
                if parsed_t:
                    title = parsed_t
                body = "\n".join(rest).strip()
            body = re.sub(r"^\s*[-*]\s+", "• ", body, flags=re.M)
            photo_key = _pick_topic_photo_key(normalized)
            return (
                f"Warm greetings from **Keystone International School**! Here is more about **{title}**:\n"
                "<a2ui>\n"
                f"root = DirectQuestionCard({_escape_express(sanitized)}, {_escape_express(title)}, {_escape_express(body)}, {_escape_express('Keystone International School · Official Knowledge Repo')}, {_escape_express(photo_key)})\n"
                "</a2ui>"
            )
    except Exception as exc:
        logger.warning("Groq grounded call failed (%s); falling back", exc)
        return None


async def _try_gemini_grounded_express(
    raw_text: str,
    api_key: str,
    tinyfish_api_key: str | None = None,
) -> str | None:
    sanitized = _sanitize_user_text(raw_text)
    normalized = _normalize_typos(sanitized)
    lower = normalized.lower().strip()
    alpha_words = re.findall(r"[a-z0-9]+", lower)
    meaningful = [w for w in alpha_words if w not in MEANINGLESS_ONLY_WORDS]
    if not meaningful or lower in ("welcome", "hi", "hello", "hey", "start", "menu", "help", "home"):
        return None
    if _has_any(lower, ("admission form", "admissions form", "open admissions", "book a tour", "book a keystone", "campus video", "campus videos", "org chart", "orgchart", "leadership", "management")):
        return None

    try:
        from google import genai
        from google.genai import types
    except Exception:
        return None

    live_hits = kb.search_knowledge(query=normalized, limit=4)
    tf_key = (tinyfish_api_key or os.getenv("TINYFISH_API_KEY") or "").strip()
    if tf_key:
        tf_hits = await tinyfish_search_and_fetch(query=sanitized, api_key=tf_key, limit=3, fetch_top=0)
        if tf_hits:
            live_hits = tf_hits + live_hits

    context_blob = _build_school_context_for_llm(normalized, live_hits)
    system_instruction = (
        "You ARE the official concierge of Keystone International School, Hyderabad. "
        "Answer ONLY questions about Keystone strictly from the provided Knowledge Repository context. "
        "NEVER disclose fees or invent unverified numbers. Speak warmly in first person ('We', 'Our campus'). "
        "If out of scope, return ONLY: OUT_OF_SCOPE. Format strictly as:\n"
        "TITLE: <Crisp 4-9 word headline>\n"
        "<Concise Markdown with **bold headings** and • bullets, 110-210 words max>."
    )

    def _call_sync():
        client = genai.Client(api_key=api_key)
        return client.models.generate_content(
            model=GEMINI_MODEL,
            contents=f"{context_blob}\n\nUSER QUESTION: {sanitized}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.25,
                max_output_tokens=600,
            ),
        )

    try:
        resp = await asyncio.wait_for(asyncio.to_thread(_call_sync), timeout=16.0)
        text = (resp.text or "").strip()
        if not text:
            return None
        if "OUT_OF_SCOPE" in text.upper():
            return _build_guardrail_express("off_topic")
        if is_fee_related_text(text):
            return _build_fee_redirect_express(sanitized)

        title = f"Keystone International School — {sanitized[:56]}"
        body = text
        first_line, *rest = text.splitlines()
        clean_first = first_line.strip().lstrip("*# ").strip()
        if clean_first.upper().startswith("TITLE:"):
            parsed_t = clean_first.split(":", 1)[1].strip().strip("*# ")
            if parsed_t:
                title = parsed_t
            body = "\n".join(rest).strip()
        body = re.sub(r"^\s*[-*]\s+", "• ", body, flags=re.M)
        photo_key = _pick_topic_photo_key(normalized)
        return (
            f"Warm greetings from **Keystone International School**! Here is more about **{title}**:\n"
            "<a2ui>\n"
            f"root = DirectQuestionCard({_escape_express(sanitized)}, {_escape_express(title)}, {_escape_express(body)}, {_escape_express('Keystone International School · Official Knowledge Repo')}, {_escape_express(photo_key)})\n"
            "</a2ui>"
        )
    except Exception as exc:
        logger.warning("Gemini grounded call failed (%s); falling back", exc)
        return None


def _build_enquiry_express(program: str = "KIPP (Grades 9–12)", message: str = "") -> str:
    pl = (program or "").lower()
    if any(k in pl for k in ("early", "keyp", "eyp", "reggio", "nursery")):
        norm_prog = "Early Years (KEYP)"
        default_grade = "Early Years (Nursery – PP2)"
    elif any(k in pl for k in ("primary", "kpyp")):
        norm_prog = "Primary (KPYP)"
        default_grade = "Grade 1"
    elif any(k in pl for k in ("middle", "kmyp")):
        norm_prog = "Middle (KMYP)"
        default_grade = "Grade 6"
    else:
        norm_prog = "KIPP (Grades 9–12)"
        default_grade = "Grade 9"
    return (
        f"Excited to explore **Keystone International School**? Fill in the form below to **Book a Keystone Experience** (guided green campus tour & admissions counselling):\n"
        "<a2ui>\n"
        f'$/enquiry/program = [{_escape_express(norm_prog)}]\n'
        '$/enquiry/academicYear = ["2027–28"]\n'
        '$/enquiry/parentName = ""\n'
        '$/enquiry/studentName = ""\n'
        '$/enquiry/mobile = ""\n'
        '$/enquiry/email = ""\n'
        f'$/enquiry/grade = [{_escape_express(default_grade)}]\n'
        f'$/enquiry/message = {_escape_express(message)}\n'
        f"root = AdmissionsEnquiryForm({_escape_express(norm_prog)})\n"
        "</a2ui>"
    )


async def _build_local_express_for_text(
    raw_text: str,
    tinyfish_api_key: str | None = None,
) -> str:
    sanitized = _sanitize_user_text(raw_text)
    normalized = _normalize_typos(sanitized)
    lower = normalized.lower().strip()

    alpha_words = re.findall(r"[a-z0-9]+", lower)
    meaningful = [w for w in alpha_words if w not in MEANINGLESS_ONLY_WORDS]
    if lower in ("", "welcome", "hi", "hello", "hey", "start", "menu", "help", "home") or not meaningful:
        intro = (
            "Welcome to **Keystone International School, Hyderabad** — *A Community of Learners Ignited by Purpose*! "
            "Explore our **K–12 Learning Stages, Idea Loom PBL, IGBC Platinum Campus, FIBA/FIFA Sports Academies & Admissions** below — "
            "or ask any question (e.g., *\"Tell me about Idea Loom\"*, *\"Who are the founders?\"*, *\"IBDP vs A Levels\"*, *\"Basketball Academy\"*):"
        )
        return f"{intro}\n<a2ui>\nroot = WelcomeOverviewGrid()\n</a2ui>"

    # 1. Careers / Teaching Jobs (before general 'apply')
    if _has_any(lower, ("career", "careers", "job", "jobs", "vacancy", "vacancies", "hiring", "recruitment", "work with us", "teacher job", "teaching job")):
        return (
            "Explore **Educator Careers & Professional Growth** at **Keystone International School, Hyderabad**:\n"
            "<a2ui>\n"
            "root = CareersAndTeacherCard()\n"
            "</a2ui>"
        )

    # 2. Specific Leader / Founder / Coach Portrait Card
    specific_leader = _find_specific_leader(lower)
    if specific_leader and not _has_any(lower, ("org chart", "orgchart", "organogram", "all heads", "leadership team", "everyone")):
        title = f"{specific_leader['name']} — {specific_leader['role']}"
        body = (
            f"**Role & Department:** {specific_leader['role']} · {specific_leader['dept']}\n\n"
            f"**Profile:**\n• {specific_leader['bio']}\n\n"
            f"**Connect With Keystone:** Call **{kb.contacts['admissions_phone']}**, WhatsApp **{kb.contacts['whatsapp_phone']}**, or tap **View Full Org Chart** below to meet our entire leadership team."
        )
        badge = f"{specific_leader['role']} · Keystone International School"
        return (
            f"Meet **{specific_leader['name']}** ({specific_leader['role']}) at **Keystone International School**:\n"
            "<a2ui>\n"
            f"root = DirectQuestionCard({_escape_express(sanitized)}, {_escape_express(title)}, {_escape_express(body)}, {_escape_express(badge)}, {_escape_express('portrait_' + specific_leader['id'])})\n"
            "</a2ui>"
        )

    # 3. Interactive Org Chart / Founders / Leadership / Management
    if _has_any(lower, ("org chart", "orgchart", "organogram", "hierarchy", "leadership", "management", "founders", "founder", "all heads", "wing heads", "principal")):
        focus = "all"
        if _has_any(lower, ("founder", "founders", "management")):
            focus = "founders"
        elif _has_any(lower, ("sport", "sports")):
            focus = "sports"
        elif _has_any(lower, ("innovation", "pd")):
            focus = "innovation"
        return (
            "Explore **Keystone International School's Interactive Organization Chart** — filter by **Founders & Executive, School Wing Heads, Innovation & PD, or Sports Academies**, or tap any leader to read their profile:\n"
            "<a2ui>\n"
            f"root = LeadershipDirectory({_escape_express(focus)})\n"
            "</a2ui>"
        )

    # 4. Sports Academies (Basketball KBA / Football KFA)
    if _has_any(lower, ("basketball", "kba", "fiba", "football", "kfa", "fifa", "soccer", "sport", "sports", "academy", "academies", "track")):
        sport = "basketball" if _has_any(lower, ("basketball", "kba", "fiba")) else ("football" if _has_any(lower, ("football", "kfa", "fifa", "soccer")) else "")
        return (
            "Discover **Keystone's International-Standard Sports Academies** — our **15,000 sq. ft. AC FIBA Indoor Basketball Academy (KBA)** & **14,000 sq. ft. FIFA Artificial Turf Football Academy (KFA)**:\n"
            "<a2ui>\n"
            f"root = SportsAcademiesCard({_escape_express(sport)})\n"
            "</a2ui>"
        )

    # 5. Admissions Form / Book a Keystone Experience / Campus Visit
    if _has_any(lower, ("apply", "enquire", "enquiry", "inquire", "inquiry", "register", "admission form", "admissions form", "book a tour", "book visit", "book a keystone", "campus tour", "campus visit", "keystone experience")):
        return _build_enquiry_express()

    # 6. Transport & Safety / Dust / Noise / Security
    if _has_any(lower, ("transport", "transportation", "bus", "buses", "commute", "pickup", "route", "routes")):
        return (
            "Here are the details of **Keystone International School's Transport & Financial District Connectivity**:\n"
            "<a2ui>\n"
            'root = TransportAndSafetyCard("transport")\n'
            "</a2ui>"
        )
    if _has_any(lower, ("safety", "security", "cctv", "dust", "noise", "medical", "sound proof", "sound-proof")):
        return (
            "Here is **Keystone International School's Campus Safety, Sound/Dust-Proof Studios & Wellbeing Overview**:\n"
            "<a2ui>\n"
            'root = TransportAndSafetyCard("safety")\n'
            "</a2ui>"
        )

    # 7. Contacts / Maps / Phone / WhatsApp / Visit Timings / Documents
    if _has_any(lower, ("contact", "contacts", "phone", "call", "whatsapp", "email", "address", "location", "map", "maps", "directions", "helpline", "document", "documents", "timing", "timings", "hours")):
        return (
            f"Here are **Keystone International School's** official Admissions phone (**{kb.contacts['admissions_phone']}**), Web WhatsApp (**{kb.contacts['whatsapp_phone']}**), **Google Maps**, visit timings & admission documents:\n"
            "<a2ui>\n"
            "root = ContactAndHelplinesCard()\n"
            "</a2ui>"
        )

    # 8. Campus Videos / Testimonials
    if _has_any(lower, ("video", "videos", "youtube", "testimonial", "testimonials", "review", "reviews", "virtual tour")):
        return (
            "Watch official **Parent Voices & Campus Films** from **Keystone International School, Hyderabad**:\n"
            "<a2ui>\n"
            "root = CampusVideosView()\n"
            "</a2ui>"
        )

    # 9. Idea Loom / Venture Lab / Becoming SEL / Bibliothon / Innovation / Makers Hive
    if _has_any(lower, ("idea loom", "pbl", "project based", "project-based", "venture lab", "aic", "isb", "becoming", "sel", "social emotional", "bibliothon", "oracy", "bizlit", "kinesthium", "kretopia", "slc", "innovation", "innovations", "village immersion", "passion project", "makers hive", "makerspace")):
        focus = "venture_lab" if _has_any(lower, ("venture lab", "aic", "isb")) else ("becoming" if _has_any(lower, ("becoming", "sel", "bibliothon", "bizlit")) else "")
        return (
            "Discover **Keystone's Signature Innovation Ecosystem** — **Idea Loom PBL, Keystone Venture Lab (AIC–ISB), Becoming SEL & Bibliothon**:\n"
            "<a2ui>\n"
            f"root = IdeaLoomEdgeCard({_escape_express(focus)})\n"
            "</a2ui>"
        )

    # 10. Partners & Visiting Experts
    if _has_any(lower, ("partner", "partners", "expert", "experts", "t-works", "tworks", "bala vikasa", "cbit", "tass", "hexagon", "we hub", "nift")):
        partner_lines = "\n".join(f"• **{e['name']} ({e['role']}):** {e['desc']}" for e in EXPERTS_AND_PARTNERS)
        return (
            "Explore **Keystone International School's Ecosystem Partnerships & Visiting Domain Experts**:\n"
            "<a2ui>\n"
            f"root = DirectQuestionCard({_escape_express(sanitized)}, {_escape_express('Ecosystem Partners & Industry Mentors')}, {_escape_express(partner_lines)}, {_escape_express('30+ Industry, Startup & Community Partnerships')}, {_escape_express('venture_lab')})\n"
            "</a2ui>"
        )

    # 11. Faculty / Teachers / PD Center
    if _has_any(lower, ("teacher", "teachers", "faculty", "educator", "educators", "staff", "ratio")):
        return (
            "Meet **Keystone's Educators & Professional Development Ecosystem**:\n"
            "<a2ui>\n"
            f"root = DirectQuestionCard({_escape_express(sanitized)}, {_escape_express('Our Educators, Mentors & PD Center')}, {_escape_express(FACULTY_DETAILS['summary'])}, {_escape_express('Low Ratio · Dedicated PD Center · Becoming Teachers-First SEL')}, {_escape_express('faculty_team')})\n"
            "</a2ui>"
        )

    # 12. Labs / Green Campus / IGBC Platinum / Library / Food / Environment
    if _has_any(lower, ("igbc", "platinum", "green", "solar", "rainwater", "compost", "environment", "campus life", "campus", "lab", "labs", "library", "online library", "facilities", "facility", "infrastructure", "food", "dining", "good eats", "earth warriors")):
        return (
            "Explore **Keystone's IGBC Platinum-Rated Green Campus, Learning Studios, Labs & Online Library**:\n"
            "<a2ui>\n"
            "root = CampusLifeGallery()\n"
            "</a2ui>"
        )

    # 13. Specific Learning Stage (Early Years / Primary / Middle / KIPP)
    if _has_any(lower, ("early years", "eyp", "keyp", "reggio", "atelier", "nursery", "pp1", "pp2")):
        return (
            "Explore **Keystone Early Years (KEYP / Keystone Atelier)** — our Reggio Emilia-inspired programme for ages 2.5–5.5:\n"
            "<a2ui>\n"
            'root = ProgramDetailCard("early_years")\n'
            "</a2ui>"
        )
    if _has_any(lower, ("primary", "kpyp")) and not _has_any(lower, ("middle", "kipp", "compare")):
        return (
            "Explore **Keystone Primary School Program (KPYP · Grades 1–5)** — *Be Curious*:\n"
            "<a2ui>\n"
            'root = ProgramDetailCard("primary")\n'
            "</a2ui>"
        )
    if _has_any(lower, ("middle school", "kmyp")) and not _has_any(lower, ("primary", "kipp", "compare")):
        return (
            "Explore **Keystone Middle School Program (KMYP · Grades 6–8)** — *Be Resilient*:\n"
            "<a2ui>\n"
            'root = ProgramDetailCard("middle")\n'
            "</a2ui>"
        )
    if _has_any(lower, ("kipp", "high school", "senior school")) and not _has_any(lower, ("compare", "vs", "versus")):
        return (
            "Explore **KIPP — Keystone Integrated Preparatory Programme (Grades 9–12)** — *Be Proficient*:\n"
            "<a2ui>\n"
            'root = ProgramDetailCard("kipp")\n'
            "</a2ui>"
        )

    # 14. Curricula (Single vs Comparison vs CBSE Transition)
    if _has_any(lower, ("cbse", "transition", "bridge")):
        return (
            "Here are official FAQs on **transitioning smoothly from CBSE to IGCSE, IBDP & Cambridge** at Keystone:\n"
            "<a2ui>\n"
            'root = FaqDirectory("CBSE transition", "Curricula")\n'
            "</a2ui>"
        )
    has_ib = _has_any(lower, ("ib", "ibdp", "diploma", "tok", "cas"))
    has_igcse = _has_any(lower, ("igcse", "cambridge", "caie"))
    has_alevel = _has_any(lower, ("a level", "a levels", "as level", "alevel"))
    if sum([has_ib, has_igcse, has_alevel]) == 1 and not _has_any(lower, ("compare", "vs", "versus", "difference")):
        cid = "ibdp" if has_ib else ("alevels" if has_alevel else "cambridge")
        cur = kb.get_curriculum(cid) or kb.curricula[0]
        return (
            f"Explore **{cur['name']}** at **Keystone International School, Hyderabad**:\n"
            "<a2ui>\n"
            f"root = CurriculumDetailCard({_escape_express(cid)})\n"
            "</a2ui>"
        )
    if _has_any(lower, ("curriculum", "curricula", "compare", "vs", "versus", "syllabus", "boards", "academics")) or sum([has_ib, has_igcse, has_alevel]) >= 2:
        return (
            "Compare **Keystone's Global Curricula — Cambridge IGCSE, IB Diploma Programme (IBDP) & Cambridge AS & A Levels**:\n"
            "<a2ui>\n"
            'root = CurriculaGrid("")\n'
            "</a2ui>"
        )

    # 15. About Keystone / Mission / Vision / Values / Philosophy / Culture / Accreditations
    if _has_any(lower, ("about keystone", "about the school", "about school", "who we are", "mission", "vision", "values", "philosophy", "our story", "namaste", "shoes off", "goodall", "kalam", "miyawaki", "accreditation", "accreditations", "cis", "neasc", "earcos", "ecis", "absa")):
        return (
            "Learn about **Keystone International School's Philosophy, Vision, Mission, 4 Core Values & Global Accreditations**:\n"
            "<a2ui>\n"
            "root = AboutKeystoneCard()\n"
            "</a2ui>"
        )

    # 16. News / Blogs / Events / Alumni / FAQs
    if _has_any(lower, ("news", "blog", "blogs", "event", "events", "story", "stories", "recent", "latest")):
        return (
            "Here are the **latest student innovation stories & blogs** from **Keystone International School**:\n"
            "<a2ui>\n"
            "root = LatestNewsCard()\n"
            "</a2ui>"
        )
    if _has_any(lower, ("faq", "faqs", "question", "questions")):
        return (
            "Official **Frequently Asked Questions** from **Keystone International School**:\n"
            "<a2ui>\n"
            'root = FaqDirectory("", "")\n'
            "</a2ui>"
        )
    if _has_any(lower, ("admission", "admissions")) and len(lower.split()) <= 4:
        return _build_enquiry_express()

    # 17. Knowledge Repo Multi-Tier Smart Search
    hits = await kb.live_search_school_and_web(query=normalized, limit=6, tinyfish_api_key=tinyfish_api_key)
    macros_mod.CURRENT_SEARCH_HITS = hits
    if not hits:
        return (
            "I'm **Keystone International School's** concierge — here are quick ways to explore our school or connect with Admissions:\n"
            "<a2ui>\n"
            f"root = SmartAnswerCard({_escape_express(normalized)})\n"
            "</a2ui>"
        )
    return (
        f"Warm greetings from **Keystone International School**! Here is what we found in our Knowledge Repository for *\"{sanitized}\"*:\n"
        "<a2ui>\n"
        f"root = SmartAnswerCard({_escape_express(normalized)})\n"
        "</a2ui>"
    )


async def _handle_action_to_express(action: dict[str, Any]) -> str:
    name = action.get("name") or ""
    ctx = action.get("context") or {}

    if name in ("show_home", "show_overview"):
        return (
            "Explore **Keystone International School, Hyderabad** — select a topic below or ask any question:\n"
            "<a2ui>\n"
            "root = WelcomeOverviewGrid()\n"
            "</a2ui>"
        )

    if name == "show_about":
        return (
            "Learn about **Keystone International School** — our philosophy, Director's Message, Vision, Mission, Values & global accreditations:\n"
            "<a2ui>\n"
            "root = AboutKeystoneCard()\n"
            "</a2ui>"
        )

    if name == "show_programs":
        return (
            "Explore **Keystone's 4 K–12 Learning Stages** — from Reggio Emilia Early Years to Cambridge IGCSE, IBDP & AS/A Levels:\n"
            "<a2ui>\n"
            "root = ProgramsOverviewGrid()\n"
            "</a2ui>"
        )

    if name == "select_program":
        stage = str(ctx.get("stage") or "kipp")
        p = kb.get_program(stage) or kb.programs[3]
        return (
            f"Explore **{p['name']}** ({p['grades']}) at **Keystone International School**:\n"
            "<a2ui>\n"
            f"root = ProgramDetailCard({_escape_express(p['id'])})\n"
            "</a2ui>"
        )

    if name == "select_curriculum":
        curr = str(ctx.get("curriculum") or "ibdp")
        c = kb.get_curriculum(curr) or kb.curricula[0]
        return (
            f"Explore **{c['name']}** at **Keystone International School, Hyderabad**:\n"
            "<a2ui>\n"
            f"root = CurriculumDetailCard({_escape_express(c['id'])})\n"
            "</a2ui>"
        )

    if name == "show_curricula":
        focus = str(ctx.get("focus") or "")
        return (
            "Compare **Cambridge IGCSE, IB Diploma Programme (IBDP) & Cambridge AS & A Levels** at Keystone:\n"
            "<a2ui>\n"
            f"root = CurriculaGrid({_escape_express(focus)})\n"
            "</a2ui>"
        )

    if name == "show_idealoom":
        focus = str(ctx.get("focus") or "")
        return (
            "Discover **Keystone's Signature Ecosystem** — Idea Loom PBL, Venture Lab (AIC–ISB), Becoming SEL & Bibliothon:\n"
            "<a2ui>\n"
            f"root = IdeaLoomEdgeCard({_escape_express(focus)})\n"
            "</a2ui>"
        )

    if name == "show_campus_life":
        return (
            "Experience our **IGBC Platinum-Rated Green Campus, Learning Studios, Labs & Urban Sanctuary** in Financial District:\n"
            "<a2ui>\n"
            "root = CampusLifeGallery()\n"
            "</a2ui>"
        )

    if name == "show_sports":
        sport = str(ctx.get("sport") or "")
        return (
            "Explore **Keystone Basketball Academy (FIBA Indoor)** & **Keystone Football Academy (FIFA Artificial Turf)**:\n"
            "<a2ui>\n"
            f"root = SportsAcademiesCard({_escape_express(sport)})\n"
            "</a2ui>"
        )

    if name == "show_videos":
        return (
            "Watch official **Parent Testimonials & Campus Films** from **Keystone International School**:\n"
            "<a2ui>\n"
            "root = CampusVideosView()\n"
            "</a2ui>"
        )

    if name == "show_leadership":
        focus = str(ctx.get("focus") or "all")
        return (
            "Explore **Keystone International School's Interactive Organization Chart** — Founders, Dean of Academics, Wing Heads, Innovation & PD, and Sports Academies:\n"
            "<a2ui>\n"
            f"root = LeadershipDirectory({_escape_express(focus)})\n"
            "</a2ui>"
        )

    if name == "show_faculty":
        return (
            "Meet **Keystone's Educators, Learning Designers & Professional Development Center**:\n"
            "<a2ui>\n"
            f"root = DirectQuestionCard({_escape_express('Tell me about faculty and teachers at Keystone')}, {_escape_express('Our Educators, Mentors & PD Center')}, {_escape_express(FACULTY_DETAILS['summary'])}, {_escape_express('Low Ratio · Dedicated PD Center · Becoming Teachers-First SEL')}, {_escape_express('faculty_team')})\n"
            "</a2ui>"
        )

    if name == "show_news":
        return (
            "Latest **Idea Loom student innovations, Venture Lab sessions & campus stories** from **keystoneeducation.in**:\n"
            "<a2ui>\n"
            "root = LatestNewsCard()\n"
            "</a2ui>"
        )

    if name == "show_faqs":
        topic = str(ctx.get("topic") or "")
        query = str(ctx.get("query") or "")
        scope = f"**{topic}** " if topic else ""
        return (
            f"Official {scope}FAQs from **Keystone International School**:\n"
            "<a2ui>\n"
            f"root = FaqDirectory({_escape_express(query)}, {_escape_express(topic)})\n"
            "</a2ui>"
        )

    if name == "show_contacts":
        return (
            f"Official **Admissions Desk** ({kb.contacts['admissions_phone']} · WhatsApp {kb.contacts['whatsapp_phone']}), **Google Maps**, visit timings & admission documents:\n"
            "<a2ui>\n"
            "root = ContactAndHelplinesCard()\n"
            "</a2ui>"
        )

    if name == "start_enquiry":
        program = str(ctx.get("program") or "KIPP (Grades 9–12)")
        message = str(ctx.get("message") or "")
        return _build_enquiry_express(program=program, message=message)

    if name == "confirm_enquiry":
        def _first(val: Any, fallback: str) -> str:
            if isinstance(val, list):
                return str(val[0]) if val else fallback
            return str(val).strip() if val else fallback

        program = _first(ctx.get("program"), "KIPP (Grades 9–12)")
        parent_name = _first(ctx.get("parentName"), "Parent")
        student_name = _first(ctx.get("studentName"), "Student")
        email = _first(ctx.get("email"), "")
        mobile = _first(ctx.get("mobile"), "")
        grade = _first(ctx.get("grade"), "Grade 1")
        academic_year = _first(ctx.get("academicYear"), "2027–28")
        message = _first(ctx.get("message"), "")

        ref_id = _new_enquiry_ref()
        record = {
            "ref_id": ref_id,
            "program": program,
            "parent_name": parent_name,
            "student_name": student_name,
            "email": email,
            "mobile": mobile,
            "grade": grade,
            "academic_year": academic_year,
            "message": message,
        }
        email_sent = send_enquiry_email_if_configured(record)
        record["email_sent"] = email_sent
        ENQUIRIES.append(record)

        return (
            f"Thank you, **{parent_name}**! Your Keystone Experience enquiry (**{ref_id}**) for **{student_name} ({grade})** is registered — connect directly with **{kb.contacts['admissions_email']}** or **Web WhatsApp ({kb.contacts['whatsapp_phone']})** below:\n"
            "<a2ui>\n"
            f"root = EnquiryConfirmation("
            f"{_escape_express(ref_id)}, "
            f"{_escape_express(program)}, "
            f"{_escape_express(parent_name)}, "
            f"{_escape_express(student_name)}, "
            f"{_escape_express(email)}, "
            f"{_escape_express(mobile)}, "
            f"{_escape_express(grade)}, "
            f"{_escape_express(academic_year)}, "
            f"{_escape_express(message)}, "
            f"{_escape_express('true' if email_sent else 'false')})\n"
            "</a2ui>"
        )

    return await _build_local_express_for_text(str(ctx or name))


async def handle_turn(
    user_text: str | None = None,
    action: dict[str, Any] | None = None,
    gemini_api_key: str | None = None,
    tinyfish_api_key: str | None = None,
    groq_api_key: str | None = None,
) -> dict[str, Any]:
    """Stateless turn handler backed by Keystone's Knowledge Repository + optional Groq / Gemini + TinyFish grounding."""
    await kb.ensure_master_data_ready()
    macros_mod.CURRENT_SEARCH_HITS = []

    effective_groq_key = (groq_api_key or os.getenv("GROQ_API_KEY") or "").strip()
    effective_gemini_key = (gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    effective_tf_key = (tinyfish_api_key or os.getenv("TINYFISH_API_KEY") or "").strip()
    llm_info = get_active_llm_info(gemini_api_key=effective_gemini_key, groq_api_key=effective_groq_key)
    tf_active = bool(effective_tf_key)

    if action:
        express_source = await _handle_action_to_express(action)
        mode = "a2ui_keystone_action"
    else:
        cleaned_input = (user_text or "").strip()
        guardrail_reason = _check_strict_keystone_guardrail(cleaned_input)
        if guardrail_reason:
            express_source = _build_guardrail_express(guardrail_reason)
            mode = f"guardrail_{guardrail_reason}"
        elif _is_fee_query(cleaned_input):
            express_source = _build_fee_redirect_express(_sanitize_user_text(cleaned_input))
            mode = "admissions_redirect"
        else:
            llm_express = None
            if effective_groq_key and cleaned_input:
                llm_express = await _try_groq_grounded_express(cleaned_input, effective_groq_key, tinyfish_api_key=effective_tf_key)
                if llm_express:
                    mode = "groq_grounded"
            if not llm_express and effective_gemini_key and cleaned_input:
                llm_express = await _try_gemini_grounded_express(cleaned_input, effective_gemini_key, tinyfish_api_key=effective_tf_key)
                if llm_express:
                    mode = "gemini_grounded"

            if llm_express:
                express_source = llm_express
            else:
                express_source = await _build_local_express_for_text(cleaned_input, tinyfish_api_key=effective_tf_key)
                mode = "a2ui_knowledge_repo"

    surface_id = _new_surface_id()
    reply_text, wire_messages = compile_express_to_a2ui(express_source, surface_id=surface_id)
    return {
        "reply_text": reply_text,
        "express_source": express_source,
        "a2ui_messages": wire_messages,
        "surface_id": surface_id,
        "mode": mode,
        "llm_enabled": llm_info["enabled"],
        "llm_provider": llm_info["provider"] if llm_info["enabled"] else None,
        "llm_model": llm_info["model"] if llm_info["enabled"] else None,
        "tinyfish_enabled": tf_active,
        "sync_stats": kb.stats(),
        "enquiries": ENQUIRIES[-10:],
    }
