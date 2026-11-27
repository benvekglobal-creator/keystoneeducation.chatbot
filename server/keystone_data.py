"""Knowledge Repository & Live Data Engine for Keystone International School, Hyderabad (https://www.keystoneeducation.in/).

Powers the A2UI 1.0 Admissions & Parent Concierge with:
  - Verified Knowledge Repository (knowledge_repo/ & server/data/keystone_snapshot.json)
  - Live sitemap/page & blog refresh from keystoneeducation.in (daily 5:00 AM IST + on-demand /api/sync)
  - Optional TinyFish Search & Fetch scoped strictly to keystoneeducation.in
  - Strict zero-fee-leakage filter & verified Wix CDN resized media URLs
"""

from __future__ import annotations

import asyncio
import html
import json
import logging
import os
import re
import smtplib
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger("keystone.data")

BASE_URL = "https://www.keystoneeducation.in"
TINYFISH_SEARCH_URL = "https://api.search.tinyfish.ai/"
TINYFISH_FETCH_URL = "https://api.fetch.tinyfish.ai/"
IS_VERCEL = bool(os.getenv("VERCEL"))

BUNDLED_SNAPSHOT_PATH = Path(__file__).parent / "data" / "keystone_snapshot.json"
SNAPSHOT_PATH = Path("/tmp/keystone_snapshot.json") if IS_VERCEL else BUNDLED_SNAPSHOT_PATH
IST = timezone(timedelta(hours=5, minutes=30))
DAILY_SYNC_HOUR_IST = 5  # 5:00 AM IST daily sync


def _wix_img(media_id: str, w: int = 960, h: int = 600) -> str:
    """Return a crisp, fast-loading Wix CDN resized image URL (~30-130 KB instead of 20 MB raw uploads)."""
    return f"https://static.wixstatic.com/media/{media_id}/v1/fill/w_{w},h_{h},al_c,q_85/{media_id}"


def _wix_logo(media_id: str, w: int = 240, h: int = 240) -> str:
    return f"https://static.wixstatic.com/media/{media_id}/v1/fit/w_{w},h_{h},al_c/{media_id}"


_FEE_BLOCK_RE = re.compile(
    r"\b(?:fee|fees|tuition|instalment|installment|instalments|installments|"
    r"late\s+fee|waiver|waivers|refund|refunds|discount|discounts|"
    r"concession|caution\s+deposit|payment\s+schedule|"
    r"rs\.?\s*\d+|inr\s*\d+|lakh|lakhs)\b|₹",
    re.I,
)


def is_fee_related_text(text: str) -> bool:
    return bool(_FEE_BLOCK_RE.search(text or ""))


def strip_fee_sentences(text: str) -> str:
    if not text or not is_fee_related_text(text):
        return text or ""
    parts = re.split(r"(?<=[\.\!\?\n])\s+", text)
    kept = [p for p in parts if p.strip() and not is_fee_related_text(p)]
    return " ".join(kept).strip()


def is_tinyfish_configured(api_key: str | None = None) -> bool:
    return bool((api_key or os.getenv("TINYFISH_API_KEY") or "").strip())


def next_5am_ist(now_ist: datetime | None = None) -> datetime:
    now = now_ist or datetime.now(IST)
    target = now.replace(hour=DAILY_SYNC_HOUR_IST, minute=0, second=0, microsecond=0)
    if now >= target:
        target += timedelta(days=1)
    return target


def last_5am_ist(now_ist: datetime | None = None) -> datetime:
    now = now_ist or datetime.now(IST)
    target = now.replace(hour=DAILY_SYNC_HOUR_IST, minute=0, second=0, microsecond=0)
    if now < target:
        target -= timedelta(days=1)
    return target


def _clean_text(val: Any) -> str:
    if not val:
        return ""
    text = html.unescape(str(val))
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[/?[^\]]+\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_relevant_excerpt(markdown_text: str, query: str, max_len: int = 380) -> str:
    if not markdown_text:
        return ""
    cleaned = re.sub(r"!\[[^\]]*\]\([^\)]*\)", " ", markdown_text)
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"[#*_>`|~]+", " ", cleaned)
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in cleaned.splitlines()]
    skip_phrases = (
        "cookie", "privacy policy", "skip to content", "menu", "copyright",
        "all rights reserved", "facebook", "instagram", "linkedin", "youtube",
        "stonehill", "lorem ipsum", "american school of bombay",
    )
    prose_lines = [
        ln for ln in lines
        if len(ln) >= 55 and not any(sp in ln.lower() for sp in skip_phrases)
    ]
    if not prose_lines:
        return ""

    stop = {
        "the", "is", "are", "at", "in", "of", "for", "to", "a", "an", "and", "or",
        "what", "where", "how", "when", "who", "which", "does", "do", "can", "my",
        "me", "tell", "about", "keystone", "school", "hyderabad", "please", "want",
    }
    q_tokens = [t for t in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(t) >= 3 and t not in stop]

    def _score_line(ln: str) -> int:
        ll = ln.lower()
        sc = sum(4 for t in q_tokens if t in ll)
        if "keystone" in ll:
            sc += 2
        if any(ch.isdigit() for ch in ln):
            sc += 1
        return sc

    ranked = sorted(prose_lines, key=_score_line, reverse=True)
    best_chunks: list[str] = []
    total = 0
    for ln in ranked[:4]:
        if ln not in best_chunks:
            best_chunks.append(ln)
            total += len(ln)
            if total >= max_len:
                break
    joined = " ".join(best_chunks).strip()
    return joined[:max_len].rstrip(" ,;:") + ("…" if len(joined) > max_len else "")


async def tinyfish_search_and_fetch(
    query: str,
    api_key: str,
    limit: int = 5,
    fetch_top: int = 2,
) -> list[dict[str, str]]:
    """Live web search + JS-rendered page reading via TinyFish scoped strictly to keystoneeducation.in."""
    key = (api_key or "").strip()
    if not key or not (query or "").strip():
        return []

    scoped_query = query.strip()
    if "keystone" not in scoped_query.lower():
        scoped_query = f"Keystone International School Hyderabad {scoped_query}"

    headers = {
        "X-API-Key": key,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "keystone-a2ui-concierge/1.0",
    }

    try:
        async with httpx.AsyncClient(headers=headers, timeout=11.0, follow_redirects=True) as client:
            search_res = await client.get(
                TINYFISH_SEARCH_URL,
                params={
                    "query": scoped_query,
                    "purpose": (
                        "Retrieve strictly official pages from keystoneeducation.in "
                        "to factually answer a parent, student, or educator question about Keystone International School, Hyderabad."
                    ),
                    "include_domains": "keystoneeducation.in",
                    "location": "IN",
                    "language": "en",
                },
            )
            if search_res.status_code != 200:
                logger.warning("TinyFish Search returned HTTP %s: %s", search_res.status_code, search_res.text[:200])
                return []
            payload = search_res.json()
            raw_results = payload.get("results") or []
            if not isinstance(raw_results, list) or not raw_results:
                return []

            sorted_results = [
                r for r in raw_results
                if isinstance(r, dict)
                and r.get("url")
                and r.get("title")
                and "keystoneeducation.in" in str(r.get("url")).lower()
            ][:limit]

            fetched_excerpts: dict[str, str] = {}
            urls_to_fetch = [
                str(r["url"]) for r in sorted_results[:fetch_top]
                if not str(r["url"]).lower().endswith(".pdf")
            ]
            if urls_to_fetch and fetch_top > 0:
                try:
                    fetch_res = await client.post(
                        TINYFISH_FETCH_URL,
                        json={"urls": urls_to_fetch, "format": "markdown", "per_url_timeout_ms": 6000},
                        timeout=9.0,
                    )
                    if fetch_res.status_code == 200:
                        for fr in fetch_res.json().get("results") or []:
                            f_url = str(fr.get("url") or "")
                            raw_md = str(fr.get("text") or fr.get("content") or fr.get("markdown") or "")
                            excerpt = _extract_relevant_excerpt(raw_md, query, max_len=360)
                            if excerpt:
                                fetched_excerpts[f_url] = excerpt
                except Exception as exc:
                    logger.info("TinyFish fetch skipped (%s)", exc)

            hits: list[dict[str, str]] = []
            for item in sorted_results:
                url = str(item.get("url") or BASE_URL)
                title = _clean_text(item.get("title") or "")
                snippet = fetched_excerpts.get(url) or _clean_text(item.get("snippet") or "")
                if not title or is_fee_related_text(title) or is_fee_related_text(url):
                    continue
                snippet = strip_fee_sentences(snippet)
                if not snippet:
                    continue
                hits.append(
                    {
                        "badge": "🌐 Verified Source · keystoneeducation.in",
                        "title": title,
                        "body": (snippet[:420] + ("…" if len(snippet) > 420 else "")),
                        "url": url,
                        "source": "tinyfish",
                    }
                )
            return hits
    except Exception as exc:
        logger.warning("TinyFish live search failed for %r: %s", query, exc)
        return []


OFFICIAL_CONTACTS: dict[str, Any] = {
    "school_name": "Keystone International School",
    "group_name": "Keystone Education Group",
    "admissions_phone": "+91 73063 04444",
    "admissions_tel": "+917306304444",
    "whatsapp_phone": "+91 73373 26439",
    "whatsapp_digits": "917337326439",
    "whatsapp_url": "https://web.whatsapp.com/send?phone=917337326439",
    "admissions_email": "admissions@keystoneeducation.in",
    "general_email": "info@keystoneeducation.com",
    "careers_email": "careers@keystoneeducation.in",
    "events_email": "dmc@keystoneeducation.in",
    "address": "Sy# 340, Keystone School Rd, Financial District, Puppalaguda, Hyderabad, Telangana – 500032",
    "short_address": "Financial District, Puppalaguda, Hyderabad",
    "visit_timings": "Monday to Saturday, 9:00 AM – 4:00 PM",
    "maps_url": "https://goo.gl/maps/k1iFKjiT9SjotPMv5",
    "website": BASE_URL,
    "about_url": f"{BASE_URL}/about",
    "admissions_url": f"{BASE_URL}/admissions",
    "contact_url": f"{BASE_URL}/contact-us",
    "careers_url": f"{BASE_URL}/careers",
    "youtube_channel": "https://www.youtube.com/channel/UCPNlmZUp6bl7OOzN0CBerww",
    "instagram": "https://instagram.com/keystoneschoolhyd",
    "linkedin": "https://www.linkedin.com/school/keystoneschoolhyderabad/posts/",
    "academic_year": "2026–27 (Midterm) / 2027–28",
}

# 100% visually verified, CDN-resized official photography & portraits from keystoneeducation.in
OFFICIAL_IMAGES: dict[str, str] = {
    "favicon": _wix_logo("7567e7_856ad60212f245558a17959ba9c357f4~mv2.png", 192, 192),
    "logo_dark": _wix_logo("2139b1_4de88a210147499490346ca0b9036e8f~mv2.png", 420, 120),
    "logo_white": _wix_logo("2139b1_338ebffe3bef4fc0822e47e0d8c43a09~mv2.png", 420, 120),
    # 3x2 Overview & Feature Photos
    "campus_aerial": _wix_img("2139b1_8555dfb9407e43ce9101708264ea8658~mv2.jpg", 960, 600),
    "campus_urban": _wix_img("3496bb_e08b16b36d6b43b9a0872c13868366a6~mv2.png", 960, 600),
    "campus_open_learning": _wix_img("3496bb_244b037d7f2c4d46a3465a0820dd0a60~mv2.jpg", 960, 600),
    "classroom_innovative": _wix_img("8045f7_fc922f30159440da98340308061295a7~mv2.jpg", 960, 600),
    "idealoom_slc": _wix_img("3496bb_1d83a2849e634588813d60e9be747291~mv2.jpg", 960, 600),
    "venture_lab": _wix_img("3496bb_29d8c92c4fb645a58d030bdc1a75ae15~mv2.png", 960, 600),
    "becoming_sel": _wix_img("3496bb_f26a73a3ed354a0b854b4c800dbbc3c5~mv2.jpg", 960, 600),
    "bibliothon": _wix_img("3496bb_5aa258a9024b4355b4b14fcd431898f4~mv2.jpg", 960, 600),
    "tifr_stem": _wix_img("3496bb_dcf839a51f2543fc9c878af12d354384~mv2.jpeg", 960, 600),
    "admissions": _wix_img("3496bb_595502537c7b411ebfc1f92e06d35055~mv2.jpeg", 960, 600),
    # Learning Stages Photos (from /ourmissionourvalues & /our-learning)
    "stage_eyp": _wix_img("2139b1_7538ca35893e4209957f81726344434b~mv2.jpg", 960, 600),
    "stage_primary": _wix_img("2139b1_77ebc32bbc44492c86cce5c08bd48fff~mv2.jpg", 960, 600),
    "stage_middle": _wix_img("2139b1_8b28ab20258b45ea961e08cae7011a57~mv2.jpg", 960, 600),
    "stage_kipp": _wix_img("2139b1_692cbcb1514b46b5b497da503fa1d1c6~mv2.jpg", 960, 600),
    "ibdp_students": _wix_img("3496bb_3a8813aed6604ced88a1ec7729a083e8~mv2.jpg", 960, 600),
    "alevels_students": _wix_img("3496bb_c38f936b744e4101bfb3cda900160934~mv2.jpg", 960, 600),
    "igcse_students": _wix_img("3496bb_29b013616c764235b403d8ab163d5c84~mv2.jpeg", 960, 600),
    # Sports Academies Photos
    "sport_basketball": _wix_img("d988c7_41f14820c7444506bb5a2f3a0448c8d0~mv2.jpg", 960, 600),
    "sport_basketball_action": _wix_img("d988c7_e8eab3d2a7424657ae99b6547f3063b2~mv2.jpg", 960, 600),
    "sport_football": _wix_img("d988c7_5d5621f90a5445e3a77cc70118672915~mv2.jpg", 960, 600),
    "sport_football_action": _wix_img("d988c7_32fd55a586654f4ca1510934d12e1e1f~mv2.jpg", 960, 600),
    "faculty_team": _wix_img("3496bb_6014e47c779f498db095902a65b76132~mv2.png", 960, 600),
    # Official Accreditation & Board Logos
    "cambridge_logo": _wix_logo("f02d5f_93ac398a91b44abd8988212056354e65~mv2.png", 240, 240),
    "ib_logo": _wix_logo("d988c7_2835ddc352d04fd495aa1c64a5734429~mv2.png", 240, 240),
    "cis_logo": _wix_logo("c21919_529a121eb72b4efa9860e1ba824d0a18~mv2.png", 240, 240),
    "neasc_logo": _wix_logo("c21919_659c034dbd574362aae3fe95f63994a3~mv2.jpg", 240, 240),
    "igbc_logo": _wix_logo("f02d5f_a9e7e013b3084dfb8c3b009d14c54ce5~mv2.png", 240, 240),
    "idealoom_logo": _wix_logo("d988c7_349f54a6afbd4852bdbfa2ec0d431a85~mv2.png", 280, 240),
    # Official Verified Studio Portraits (Founders, Executive, Academic Heads & Sports Academies)
    "portrait_pushkin": _wix_img("2139b1_e4a5e1322d7c4c77b5a42ff23b55bd2c~mv2.jpeg", 360, 360),
    "portrait_srilakshmi": _wix_img("2139b1_f997c88949204684848b79fabfe238c2~mv2.jpg", 360, 360),
    "portrait_vijayalakshmi": _wix_img("3496bb_2e18d3d92b6441e7a12518d00e9367ba~mv2.jpg", 360, 360),
    "portrait_ramesh": _wix_img("3496bb_e877097d10a54736bbe0602a0cd5dcf2~mv2.png", 360, 360),
    "portrait_satyanarayana": _wix_img("3496bb_a4c94c4a6e2948c3beb4605e3b41866e~mv2.png", 360, 360),
    "portrait_sujo": _wix_img("3496bb_615fc6203f944c2ba33110bb4386c2d8~mv2.png", 360, 360),
    "portrait_jayashree": _wix_img("3496bb_ccafafc43a9a4988bab65d3aa30cf60d~mv2.png", 360, 360),
    "portrait_rajeshwari": _wix_img("3496bb_3ef753940e3c45a08e8dab8b1e43fea4~mv2.jpg", 360, 360),
    "portrait_vyshanvi": _wix_img("3496bb_6ddab5163eaf4894acf39125fbfdc99b~mv2.jpg", 360, 360),
    "portrait_duhita": _wix_img("3496bb_fcebd0a3d22d48c39b956af9a359058d~mv2.jpeg", 360, 360),
    "portrait_norman": _wix_img("d988c7_3f8ac1b25c434518b93701c375ee2641~mv2.jpg", 360, 360),
    "portrait_santosh": _wix_img("d988c7_c783e874636444438eb26c552662816e~mv2.jpg", 360, 360),
    "portrait_faisal": _wix_img("d988c7_bc34fd0a1fd840ecb6d1b9756ccdabb5~mv2.jpeg", 360, 360),
}

CAMPUS_VIDEOS: list[dict[str, str]] = [
    {
        "id": "4dPaboz-bIc",
        "title": "Parent Voices — Why Families Choose Keystone",
        "subtitle": "Real parent perspectives on Idea Loom PBL, supportive educators & whole-child growth",
        "tag": "Parent Testimonial",
    },
    {
        "id": "AdPCk_Ya6yQ",
        "title": "The Keystone Experience — Parent Story",
        "subtitle": "How Keystone nurtures curiosity, confidence, and joyful learning in Hyderabad",
        "tag": "Community Story",
    },
    {
        "id": "aGidCYDIkjw",
        "title": "Life at Keystone International School",
        "subtitle": "Parent reflections on the IGBC Platinum campus, Cambridge & IB pathways",
        "tag": "Campus & Learning",
    },
]

DIRECT_CAMPUS_MP4_VIDEOS: dict[str, str] = {
    "campus_tour": "https://video.wixstatic.com/video/d988c7_4759e02875b54a72a685162162bf08ce/720p/mp4/file.mp4",
    "green_campus": "https://video.wixstatic.com/video/d988c7_fd806360894743409833b665959ec72f/720p/mp4/file.mp4",
    "learning_life": "https://video.wixstatic.com/video/ee0a28_5f06602dd91e44f7818a25f94bf4b69a/720p/mp4/file.mp4",
}

ADMISSION_GRADES: list[str] = [
    "Early Years (Nursery – PP2)",
    "Grade 1",
    "Grade 2",
    "Grade 3",
    "Grade 4",
    "Grade 5",
    "Grade 6",
    "Grade 7",
    "Grade 8",
    "Grade 9",
    "Grade 10",
    "Grade 11",
    "Grade 12",
]

ADMISSIONS_DOCUMENTS: list[str] = [
    "Duly filled Admission Form",
    "2 Passport-size Photographs of the Student & Each Parent",
    "Copy of Student's Birth Certificate",
    "Photocopy of Last Academic Report Card (if applicable)",
    "Original School Leaving / Transfer Certificate from Previous School",
]

LEARNING_STAGES: list[dict[str, Any]] = [
    {
        "id": "early_years",
        "short_name": "Early Years (KEYP)",
        "name": "Keystone Early Years — Keystone Atelier",
        "motto": "BE IMAGINATIVE",
        "grades": "Nursery to PP2 · Ages 2.5 – 5.5",
        "badge": "Reggio Emilia-Inspired Atelier",
        "logo": OFFICIAL_IMAGES["favicon"],
        "photo": OFFICIAL_IMAGES["stage_eyp"],
        "summary": (
            "Keystone Atelier is our Reggio Emilia-inspired Early Years Programme viewing every child as strong, capable, "
            "competent, and inventive — with teachers acting as designers, observers, and guides inside naturally lit, "
            "uncluttered studios where the environment serves as the 'Third Teacher'."
        ),
        "highlights": [
            "**4 Core Philosophy Dimensions:** View of the Child (rights over needs), Teacher as Designer & Guide, Environment as Third Teacher, and Active Family Partnership.",
            "**8 Developmental Areas:** Social-Emotional Development, Physical Development, Language & Literacy, Numeracy & Reasoning, World Around, Environmental Science, Creative Development & Second Language.",
            "**Mindful Foundations:** Sensory integration, storytelling, art, music, early Bibliothon reading habits & joyful play.",
        ],
        "ideal_for": "Young learners (ages 2.5–5.5) whose families seek a nurturing, creative, play-and-inquiry Reggio Emilia foundation.",
        "url": f"{BASE_URL}/keystone-early-years",
    },
    {
        "id": "primary",
        "short_name": "Primary (KPYP)",
        "name": "Keystone Primary School Program (Grades 1 – 5)",
        "motto": "BE CURIOUS",
        "grades": "Grades 1 to 5",
        "badge": "Cambridge Primary · IB Best Practices · Idea Loom",
        "logo": OFFICIAL_IMAGES["cambridge_logo"],
        "photo": OFFICIAL_IMAGES["stage_primary"],
        "summary": (
            "Our integrated Primary curriculum blends Cambridge Primary and IB inquiry best practices with Keystone's signature "
            "Idea Loom project approach — empowering every child to become a curious, self-directed learner without rote textbooks."
        ),
        "highlights": [
            "**Homeroom & Self-Directed Learning:** Hands-on projects, peer learning, independent research & continuous differentiated scaffolding.",
            "**Visionary Sections (Beyond A, B, C):** Learning communities named *Goodall*, *Kalam*, and *Miyawaki* fostering belonging and purpose.",
            "**Real-World Idea Loom Showcases:** Grade 1–5 Student-Led Conferences (SLC) featuring student prototypes like *Incluvia* (inclusive playground), *Maggam Connect* (artisan apps), and *Cheriyal Charms*.",
        ],
        "ideal_for": "Primary learners (Grades 1–5) who thrive on curiosity, hands-on making, reading (Bibliothon), and expressive confidence.",
        "url": f"{BASE_URL}/our-learning",
    },
    {
        "id": "middle",
        "short_name": "Middle School (KMYP)",
        "name": "Keystone Middle School Program (Grades 6 – 8)",
        "motto": "BE RESILIENT",
        "grades": "Grades 6 to 8",
        "badge": "Cambridge Lower Secondary · IB Inquiry · Makers Hive",
        "logo": OFFICIAL_IMAGES["cambridge_logo"],
        "photo": OFFICIAL_IMAGES["stage_middle"],
        "summary": (
            "A formative bridge for growing independence, resilience, collaboration, and deeper analytical inquiry — combining "
            "Cambridge Lower Secondary rigor with IB best practices, Makers Hive engineering, and authentic community problem-solving."
        ),
        "highlights": [
            "**Applied STEM & Empathy Engineering:** Students design working prototypes such as *Doctor Fumes* (metal artisan safety tool), eco-friendly idol materials & custom furniture.",
            "**Global Languages & Literacy:** Telangana norms for national languages plus **French** & **Spanish**, alongside **Bibliothon**, **Oracy**, and **Becoming (SEL)**.",
            "**Smooth CBSE Transition Support:** Diagnostic assessments & bridge modules help incoming students adapt comfortably in 8–16 weeks.",
        ],
        "ideal_for": "Middle school learners (Grades 6–8) building analytical writing, STEM prototyping, resilience, and leadership before High School.",
        "url": f"{BASE_URL}/our-learning",
    },
    {
        "id": "kipp",
        "short_name": "High School (KIPP)",
        "name": "KIPP — Keystone Integrated Preparatory Programme (Grades 9 – 12)",
        "motto": "BE PROFICIENT",
        "grades": "Grades 9 to 12 (4-Year Career & University Pathway)",
        "badge": "Cambridge IGCSE · IBDP · AS & A Levels",
        "logo": OFFICIAL_IMAGES["ib_logo"],
        "photo": OFFICIAL_IMAGES["stage_kipp"],
        "summary": (
            "KIPP is Keystone's signature 4-year high school programme combining globally accredited Cambridge (IGCSE, AS & A Levels) "
            "and IB Diploma Programme (IBDP) pathways with internships (e.g., Hexagon), Keystone Venture Lab (AIC–ISB), and university counselling."
        ),
        "highlights": [
            "**Grades 9 – 10 (Cambridge IGCSE):** World's most popular international qualification (Core & Extended tracks) building verbal, investigative & analytical mastery.",
            "**Grades 11 – 12 Choice — IBDP or Cambridge AS & A Levels:** Choose holistic inquiry (IBDP with TOK Exhibition, Extended Essay & CAS) or specialist depth (Cambridge AS & A Levels).",
            "**Career & Global University Readiness:** Mentored subject mapping for Engineering, Medicine, Law, Finance & Entrepreneurship across India (JEE/NEET/CLAT/CUET) and global universities (UK, US, NUS, Australia, NZ).",
        ],
        "ideal_for": "High school learners (Grades 9–12) aiming for top global & Indian universities with a standout portfolio of projects, internships & ventures.",
        "url": f"{BASE_URL}/our-learning",
    },
]

CURRICULA_METADATA: list[dict[str, Any]] = [
    {
        "id": "cambridge",
        "name": "Cambridge IGCSE (CAIE)",
        "short_name": "Cambridge IGCSE",
        "headline": "Cambridge Assessment International Education (IGCSE · Grades 9–10)",
        "grades": "Primary Foundations → IGCSE (Grades 9 – 10)",
        "badge": "10,000+ Schools · 160 Countries",
        "logo": OFFICIAL_IMAGES["cambridge_logo"],
        "student_photo": OFFICIAL_IMAGES["igcse_students"],
        "summary": (
            "Keystone pairs Cambridge's globally benchmarked curriculum with the Idea Loom project approach — building strong "
            "conceptual foundations, evidence-based reasoning, and flexible Core/Extended subject choices."
        ),
        "stages": [
            "**Cambridge Primary & Lower Secondary Foundations (Gr 1–8):** Inquiry-rich conceptual mastery integrated with Idea Loom PBL & Student-Led Conferences.",
            "**Cambridge IGCSE (Gr 9–10):** Develops verbal, investigative, problem-solving, teamwork & feedback skills across Sciences, Maths, Humanities, Economics, Arts & Computer Science.",
            "**India & Global Readiness:** Equally prepares students for IBDP, A Levels, global universities, and Indian competitive exams (JEE, NEET, CLAT, CUET).",
        ],
        "ideal_for": "Learners seeking flexible, concept-driven international qualifications with strong application and exam clarity.",
        "url": f"{BASE_URL}/our-learning",
    },
    {
        "id": "ibdp",
        "name": "IB Diploma Programme (IBDP)",
        "short_name": "IB Diploma (IBDP)",
        "headline": "International Baccalaureate Diploma Programme (IBDP · Grades 11–12)",
        "grades": "Grades 11 to 12 (Under KIPP)",
        "badge": "TOK · Extended Essay · CAS",
        "logo": OFFICIAL_IMAGES["ib_logo"],
        "student_photo": OFFICIAL_IMAGES["ibdp_students"],
        "summary": (
            "A rigorous, transdisciplinary pre-university programme nurturing independent thinkers, researchers, and global citizens — "
            "seamlessly elevated by Keystone's Idea Loom, Village Immersion, and Venture Lab."
        ),
        "stages": [
            "**6 Subject Groups (HL & SL):** Balanced academic breadth across Languages, Individuals & Societies, Sciences, Mathematics & Arts.",
            "**IB Core Excellence:** Theory of Knowledge (including the Grade 11 **IB TOK Exhibition**), independent 4,000-word **Extended Essay**, and **CAS** tied to real community impact.",
            "**University & Career Mentoring:** Dedicated profile-building & counselling for Ivy League, Oxbridge, NUS Singapore, Europe, Australia & top Indian universities.",
        ],
        "ideal_for": "Curious, balanced, self-motivated Grade 11–12 learners who love interdisciplinary inquiry, research writing, and community impact.",
        "url": f"{BASE_URL}/our-learning",
    },
    {
        "id": "alevels",
        "name": "Cambridge AS & A Levels",
        "short_name": "Cambridge AS & A Levels",
        "headline": "Cambridge International AS & A Levels (Grades 11–12)",
        "grades": "Grades 11 to 12 (Under KIPP)",
        "badge": "Deep Subject Specialisation",
        "logo": OFFICIAL_IMAGES["cambridge_logo"],
        "student_photo": OFFICIAL_IMAGES["alevels_students"],
        "summary": (
            "Gold-standard pre-university specialist qualifications emphasizing depth over breadth, analytical writing, and "
            "independent seminar-style mastery — recognized by leading universities worldwide."
        ),
        "stages": [
            "**AS Level (Grade 11 · 1 Year) & Full A Level (Grade 12 · 2 Years):** Deep mastery of 3–4 focused subjects aligned directly with university majors.",
            "**Career-Aligned Subject Mapping:** Dedicated KIPP guidance for Engineering, Medicine, Law, Finance, Computer Science, Design & Economics.",
            "**Proven Alumni Track Record:** Keystone A-Level & IGCSE alumni study at University of Canterbury (NZ), Monash (Australia), Mahindra Univ., Christ Univ., RVCE & BMSCE.",
        ],
        "ideal_for": "Students with clear subject strengths who prefer deep specialist mastery for top UK, Indian, Singaporean, US & Australian universities.",
        "url": f"{BASE_URL}/post/a-levels-after-grade-10",
    },
]

SPORTS_ACADEMIES: dict[str, dict[str, Any]] = {
    "basketball": {
        "name": "Keystone Basketball Academy (KBA)",
        "photo_key": "sport_basketball",
        "badge": "15,000 Sq. Ft. Centrally AC Indoor FIBA Maple Wood Court",
        "standard": "FIBA-Standard Indoor Centre of Excellence",
        "facilities": (
            "• **15,000 sq. ft. Centrally Air-Conditioned Indoor Arena** inside Keystone's Financial District campus\n"
            "• **FIBA-Standard Court** with imported maple wood flooring & competition-grade hoops\n"
            "• **Special-Purpose Training Gym** for strength, endurance & injury-prevention conditioning\n"
            "• **In-House Nutritionist & Physiotherapist**, plus locker rooms, showers & child-safe monitored access"
        ),
        "coaching": (
            "• **Academy Director — Norman Isaac:** FIBA Technical Delegate (FIBA World Cup 2019 & Asian Games 2018), officiated 200+ international games, ex-BFI Technical Chairman\n"
            "• **Head Coach — P. S. Santosh:** NIS Patiala & FIBA Level-2 WABC certified, GBA Czech Republic trained, Indian Women's Team staff (FIBA Asia 2019) & Telangana State Head Coach\n"
            "• **4 Structured Tiers (Ages 8–16):** Beginner (size 5 ball, 3-on-3), Intermediate (5-on-5 + S&C), Advanced (competitive leagues), and Elite (global exposure & ISA scholarship pathways — Keystone athletes competed at the **MVP International Basketball Championship in Malaysia**)"
        ),
        "url": f"{BASE_URL}/keystone-basketball-academy",
    },
    "football": {
        "name": "Keystone Football Academy (KFA)",
        "photo_key": "sport_football",
        "badge": "14,000 Sq. Ft. FIFA-Certified Artificial Turf & Synthetic Track",
        "standard": "FIFA-Certified Grassroots Football Centre",
        "facilities": (
            "• **14,000 sq. ft. FIFA-Certified Artificial Turf** surrounded by a **cutting-edge synthetic athletics running track**\n"
            "• Spacious warm-up zones, spectator seating area, restrooms & fully monitored campus security"
        ),
        "coaching": (
            "• **Head Coach — Mr. Faisal Jabri:** Professional footballer who represented the state from U-16 through the **Santosh Trophy** and **Durand Cup**, with 8+ years of structured youth coaching & tournament mentoring\n"
            "• **4-Pillar Methodology:** Technical (control, passing, dribbling, shooting), Tactical (positioning, anticipation), Mental (leadership, discipline) & Physical (agility, speed, endurance)\n"
            "• **Age Pathways:** **Toddlers Football (Ages 4–7)** for inclusive motor coordination & fun, plus **Grassroots Levels 1 to 4 (Ages 5–16)** and international coach clinics / ISA scholarship exposure"
        ),
        "url": f"{BASE_URL}/keystone-football-academy",
    },
}

CAMPUS_AND_LABS_DETAILS: dict[str, Any] = {
    "photo_key": "campus_open_learning",
    "summary": (
        "**IGBC Platinum-Rated Green Urban Sanctuary (Financial District, Puppalaguda):**\n"
        "• **Sustainable Eco-Architecture:** Solar panels, rainwater harvesting, wastewater treatment plant (reused for plantation/irrigation), and an in-house composting & waste management centre (*'From Lunch Tray to Living Soil'*)\n"
        "• **Sound-Proof & Dust-Proof Learning Studios:** Naturally lit, cross-ventilated classrooms with protective glass doors and **direct indoor-outdoor access** inspired by *Totto-Chan*\n"
        "• **Labs & Makerspace:** Dedicated **Makers Hive (Makerspace Lab)**, **Physics, Chemistry & Biology Labs**, **Computer Lab**, Music/Dance/Art Studios, Indoor Convention Arena & Open-Air Amphitheatre\n"
        "• **Physical & Online Digital Library:** Curated access to **NDLI (IIT Kharagpur), Global Digital Library, UNESDOC (UNESCO), Open Library, Oxford Owl & Keystone Digital Library**\n"
        "• **Convenient Urban Location:** Serves **Financial District, Nanakramguda, Gachibowli, Kokapet, Tellapur, Jubilee Hills & Banjara Hills** with attentive school bus transport & vigilant, compassionate security"
    ),
}

FACULTY_DETAILS: dict[str, Any] = {
    "photo_key": "faculty_team",
    "summary": (
        "**Our Educators — Designers, Mentors & Lifelong Learners:**\n"
        "• **Low Teacher–Student Ratio:** Ensures personalised attention, differentiated instruction, and genuine warmth for every learner\n"
        "• **Dedicated Professional Development Center:** Led by **Vyshanvi (Head – PD Center)** — providing continuous annual **Cambridge IGCSE & IB** workshops, Project-Based Learning training & Reggio Emilia mentoring\n"
        "• **Becoming (Teachers-First SEL):** Keystone uniquely built Social-Emotional Learning for **teachers first** via monthly unscripted reflective circles so adults model empathy and emotional maturity every day\n"
        "• **Academic & Wing Leadership:** **Dr. Vijayalakshmi Sivalenka** (Dean of Academics · Ph.D. Math · 25+ yrs), **Sujo Jacob** (Head of Senior School), **Jayashree** (Head of Primary & Middle School), and **Shri Raja Rajeshwari Chanda** (Head of EYP & LP)"
    ),
}

LEADERSHIP_METADATA: list[dict[str, Any]] = [
    {
        "id": "pushkin",
        "name": "Pushkin Reddy",
        "role": "MD and Chairman",
        "dept": "Founders & Governance",
        "photo": OFFICIAL_IMAGES["portrait_pushkin"],
        "bio": "B.E. Computer Science (BITS Pilani) & M.S. Computer Science (North Carolina State University, USA). Former engineering leader at Amazon & VMware; entrepreneur across IT, Education, Finance & Infrastructure driving Keystone's long-term vision of independent critical thinking.",
    },
    {
        "id": "srilakshmi",
        "name": "Srilakshmi Reddy",
        "role": "Founder and Director",
        "dept": "Founders & Vision",
        "photo": OFFICIAL_IMAGES["portrait_srilakshmi"],
        "bio": "B.Tech Electronics (GRIET–JNTU) & M.A. Education Administration (Santa Clara University, California). Visionary educator, former Head of Academics at Dr. Reddy's Foundation, ed-tech mentor, and architect of Keystone's Idea Loom PBL, Reggio Emilia Atelier & Becoming SEL model.",
    },
    {
        "id": "vijayalakshmi",
        "name": "Dr. Vijayalakshmi Sivalenka",
        "role": "Dean of Academics",
        "dept": "Academics",
        "photo": OFFICIAL_IMAGES["portrait_vijayalakshmi"],
        "bio": "Ph.D. in Mathematics with 25+ years of academic leadership (including creating tech-integrated math training at TCS iON). Associated with Keystone since its inception, championing sustainability-integrated curricula, differentiated learning, and Social-Emotional Learning.",
    },
    {
        "id": "satyanarayana",
        "name": "Satyanarayana Reddy M",
        "role": "Chief Innovation & Growth Officer",
        "dept": "Innovation & Growth",
        "photo": OFFICIAL_IMAGES["portrait_satyanarayana"],
        "bio": "Leads institutional innovation, ecosystem growth, and strategic expansion initiatives across Keystone International School and Keystone Education Group.",
    },
    {
        "id": "ramesh",
        "name": "Ramesh P",
        "role": "Chief Human Resources Officer & Head of Finance",
        "dept": "People & Finance",
        "photo": OFFICIAL_IMAGES["portrait_ramesh"],
        "bio": "Leads people strategy, educator recruitment & organizational culture alongside financial stewardship and institutional operations at Keystone.",
    },
    {
        "id": "sujo",
        "name": "Sujo Jacob",
        "role": "Head of Senior School",
        "dept": "Senior School (KIPP · Gr 9–12)",
        "photo": OFFICIAL_IMAGES["portrait_sujo"],
        "bio": "Heads Keystone's Senior School and KIPP (Grades 9–12), overseeing Cambridge IGCSE, IB Diploma Programme (IBDP), Cambridge AS & A Levels, university readiness & student leadership.",
    },
    {
        "id": "jayashree",
        "name": "Jayashree",
        "role": "Head of Primary & Middle School",
        "dept": "Primary (KPYP) & Middle (KMYP)",
        "photo": OFFICIAL_IMAGES["portrait_jayashree"],
        "bio": "Leads Keystone's Primary (Grades 1–5) and Middle School (Grades 6–8) wings, guiding inquiry-driven Cambridge & IB best practices, Idea Loom Student-Led Conferences & differentiated learning.",
    },
    {
        "id": "rajeshwari",
        "name": "Shri Raja Rajeshwari Chanda",
        "role": "Head of EYP & LP",
        "dept": "Early Years (Atelier) & Lower Primary",
        "photo": OFFICIAL_IMAGES["portrait_rajeshwari"],
        "bio": "Heads Keystone's Reggio Emilia-inspired Early Years Programme (Keystone Atelier) and Lower Primary wing, nurturing imagination, sensory discovery, and joyful foundational literacy.",
    },
    {
        "id": "vyshanvi",
        "name": "Vyshanvi",
        "role": "Head – Professional Development Center",
        "dept": "Programme Management & Educator PD",
        "photo": OFFICIAL_IMAGES["portrait_vyshanvi"],
        "bio": "Heads Keystone's Professional Development Center and programme management, driving continuous educator training in Cambridge/IB pedagogy, Idea Loom PBL, and reflective practice.",
    },
    {
        "id": "duhita",
        "name": "Duhita Atluri",
        "role": "Innovation & Community",
        "dept": "Innovation & Community Partnerships",
        "photo": OFFICIAL_IMAGES["portrait_duhita"],
        "bio": "Leads Innovation & Community initiatives at Keystone — bridging learners with real-world community partners, industry mentors, AIC–ISB Venture Lab, T-Works & Kinesthium.",
    },
    {
        "id": "norman",
        "name": "Norman Isaac",
        "role": "Academy Director · Basketball (KBA)",
        "dept": "Keystone Basketball Academy",
        "photo": OFFICIAL_IMAGES["portrait_norman"],
        "bio": "FIBA Technical Delegate (FIBA World Cup 2019 & Asian Games 2018), FIBA Commissioner/Referee in 200+ international games, ex-BFI Technical Chairman & TBA Hon. Secretary.",
    },
    {
        "id": "santosh",
        "name": "P. S. Santosh",
        "role": "Head Coach · Basketball (KBA)",
        "dept": "Keystone Basketball Academy",
        "photo": OFFICIAL_IMAGES["portrait_santosh"],
        "bio": "NIS Patiala qualified, FIBA Level-2 WABC coach trained at GBA Czech Republic; worked with NBA/NCAA/Europe Pro scouts, Indian Women's Team (FIBA Asia 2019) & Telangana State Head Coach.",
    },
    {
        "id": "faisal",
        "name": "Mr. Faisal Jabri",
        "role": "Head Coach · Football (KFA)",
        "dept": "Keystone Football Academy",
        "photo": OFFICIAL_IMAGES["portrait_faisal"],
        "bio": "Professional footballer who represented the state from U-16 onwards, played in the Santosh Trophy and Durand Cup, with 8+ years of grassroots football coaching experience.",
    },
]

ORG_CHART_TIERS: list[dict[str, Any]] = [
    {
        "id": "founders",
        "level": 1,
        "category": "founders",
        "title": "Founders & Visionary Governance",
        "subtitle": "Founding Vision, Educational Philosophy & Institutional Stewardship",
        "accent": "crimson",
        "members": [
            {
                "name": "Pushkin Reddy",
                "role": "MD and Chairman",
                "dept": "Keystone Education Group",
                "photo": OFFICIAL_IMAGES["portrait_pushkin"],
                "note": "BITS Pilani & NC State Univ. (USA) · Ex-Amazon & VMware · Long-term institutional vision",
                "query": "Tell me about MD and Chairman Pushkin Reddy",
            },
            {
                "name": "Srilakshmi Reddy",
                "role": "Founder and Director",
                "dept": "Keystone International School",
                "photo": OFFICIAL_IMAGES["portrait_srilakshmi"],
                "note": "Santa Clara Univ. (USA) · Ex-Dr. Reddy's Foundation · Architect of Idea Loom, Atelier & Becoming",
                "query": "Tell me about Founder and Director Srilakshmi Reddy",
            },
        ],
    },
    {
        "id": "executive",
        "level": 2,
        "category": "founders",
        "title": "Academic Dean & Executive Leadership",
        "subtitle": "Academics · Innovation & Growth · People & Finance",
        "accent": "navy",
        "members": [
            {
                "name": "Dr. Vijayalakshmi Sivalenka",
                "role": "Dean of Academics",
                "dept": "Academics & Curriculum",
                "photo": OFFICIAL_IMAGES["portrait_vijayalakshmi"],
                "note": "Ph.D. Mathematics · 25+ yrs experience · Ex-TCS iON · Sustainability & SEL champion",
                "query": "Tell me about Dean of Academics Dr. Vijayalakshmi Sivalenka",
            },
            {
                "name": "Satyanarayana Reddy M",
                "role": "Chief Innovation & Growth Officer",
                "dept": "Innovation & Growth",
                "photo": OFFICIAL_IMAGES["portrait_satyanarayana"],
                "note": "Drives institutional growth, ecosystem partnerships & innovation scale",
                "query": "Tell me about Chief Innovation and Growth Officer Satyanarayana Reddy M",
            },
            {
                "name": "Ramesh P",
                "role": "Chief HR Officer & Head of Finance",
                "dept": "People & Finance",
                "photo": OFFICIAL_IMAGES["portrait_ramesh"],
                "note": "Leads educator talent, organizational culture & institutional finance",
                "query": "Tell me about CHRO and Head of Finance Ramesh P",
            },
        ],
    },
    {
        "id": "wing_heads",
        "level": 3,
        "category": "academics",
        "title": "School Wing Heads (Early Years → Grade 12)",
        "subtitle": "EYP & Lower Primary · Primary & Middle School · Senior School (KIPP)",
        "accent": "sky",
        "members": [
            {
                "name": "Shri Raja Rajeshwari Chanda",
                "role": "Head of EYP & LP",
                "dept": "Early Years (Atelier) & Lower Primary",
                "photo": OFFICIAL_IMAGES["portrait_rajeshwari"],
                "note": "Leads Reggio Emilia-inspired Early Years (Nursery–PP2) & Lower Primary",
                "query": "Tell me about Head of EYP and LP Shri Raja Rajeshwari Chanda",
            },
            {
                "name": "Jayashree",
                "role": "Head of Primary & Middle School",
                "dept": "KPYP (Gr 1–5) & KMYP (Gr 6–8)",
                "photo": OFFICIAL_IMAGES["portrait_jayashree"],
                "note": "Leads Primary & Middle School Cambridge/IB inquiry & Idea Loom SLCs",
                "query": "Tell me about Head of Primary and Middle School Jayashree",
            },
            {
                "name": "Sujo Jacob",
                "role": "Head of Senior School",
                "dept": "KIPP (Gr 9–12 · IGCSE, IBDP & A Levels)",
                "photo": OFFICIAL_IMAGES["portrait_sujo"],
                "note": "Leads Senior School international boards, KIPP internships & university readiness",
                "query": "Tell me about Head of Senior School Sujo Jacob",
            },
        ],
    },
    {
        "id": "innovation_pd",
        "level": 4,
        "category": "innovation",
        "title": "Professional Development, Innovation & Community",
        "subtitle": "Educator PD Center · Idea Loom Ecosystem · AIC–ISB Venture Lab & T-Works",
        "accent": "teal",
        "members": [
            {
                "name": "Vyshanvi",
                "role": "Head – Professional Development Center",
                "dept": "Programme Management & Educator PD",
                "photo": OFFICIAL_IMAGES["portrait_vyshanvi"],
                "note": "Leads faculty continuous PD, Cambridge/IB certifications & instructional excellence",
                "query": "Tell me about Vyshanvi Head of Professional Development Center",
            },
            {
                "name": "Duhita Atluri",
                "role": "Innovation & Community",
                "dept": "Ecosystem & Community Partnerships",
                "photo": OFFICIAL_IMAGES["portrait_duhita"],
                "note": "Connects student projects with AIC–ISB, T-Works, Bala Vikasa, ACIC CBIT & mentors",
                "query": "Tell me about Duhita Atluri Innovation and Community",
            },
            {
                "name": "Keystone Educators & Learning Designers",
                "role": "Low Ratio · Becoming Teachers-First SEL",
                "dept": "Goodall · Kalam · Miyawaki Sections",
                "photo": OFFICIAL_IMAGES["faculty_team"],
                "note": "Differentiated learning designers trained annually in PBL, Reggio, Cambridge & IB",
                "query": "How qualified are the teachers and faculty at Keystone?",
            },
        ],
    },
    {
        "id": "sports",
        "level": 5,
        "category": "sports",
        "title": "Sports Academies Leadership (FIBA & FIFA)",
        "subtitle": "Keystone Basketball Academy (KBA) & Keystone Football Academy (KFA)",
        "accent": "amber",
        "members": [
            {
                "name": "Norman Isaac",
                "role": "Academy Director · KBA",
                "dept": "Keystone Basketball Academy (FIBA)",
                "photo": OFFICIAL_IMAGES["portrait_norman"],
                "note": "FIBA Technical Delegate (World Cup 2019 & Asian Games 2018) · 200+ intl. games",
                "query": "Tell me about Basketball Academy Director Norman Isaac",
            },
            {
                "name": "P. S. Santosh",
                "role": "Head Coach · KBA",
                "dept": "Keystone Basketball Academy (FIBA)",
                "photo": OFFICIAL_IMAGES["portrait_santosh"],
                "note": "NIS Patiala · FIBA Level-2 WABC · Indian Women's Team FIBA Asia 2019 coach",
                "query": "Tell me about Basketball Head Coach P. S. Santosh",
            },
            {
                "name": "Mr. Faisal Jabri",
                "role": "Head Coach · KFA",
                "dept": "Keystone Football Academy (FIFA)",
                "photo": OFFICIAL_IMAGES["portrait_faisal"],
                "note": "Santosh Trophy & Durand Cup player · 8+ yrs grassroots football coaching",
                "query": "Tell me about Football Head Coach Faisal Jabri",
            },
        ],
    },
    {
        "id": "partners_admin",
        "level": 6,
        "category": "admin",
        "title": "Ecosystem Partners & Admissions Office",
        "subtitle": "AIC–ISB · T-Works · Bala Vikasa · ACIC CBIT · TASS · Admissions & Visit Desk",
        "accent": "violet",
        "members": [
            {
                "name": "Ecosystem Partners & Visiting Experts",
                "role": "AIC–ISB · T-Works · Bala Vikasa · TASS",
                "dept": "30+ Industry & Startup Collaborations",
                "photo": OFFICIAL_IMAGES["venture_lab"],
                "note": "Includes AIC-CCMB, WE Hub, NIFT, JNAFA, Hexagon, PerspectAI, Infinostech & British Deputy High Commission",
                "query": "Who are Keystone's partners and visiting domain experts?",
            },
            {
                "name": "Admissions & Campus Experience Desk",
                "role": "Book a Keystone Experience (Mon–Sat, 9–4)",
                "dept": "+91 73063 04444 · admissions@keystoneeducation.in",
                "photo": OFFICIAL_IMAGES["campus_aerial"],
                "note": "WhatsApp +91 73373 26439 · Financial District, Puppalaguda, Hyderabad – 500032",
                "query": "Show me contacts, maps and admissions details",
            },
        ],
    },
]

EXPERTS_AND_PARTNERS: list[dict[str, str]] = [
    {"name": "AIC at ISB", "role": "Keystone Venture Lab Partner", "desc": "12-month student entrepreneurship, user research, assumption testing & pitching mentorship."},
    {"name": "T-Works", "role": "Prototyping & Making Partner", "desc": "Hardware fabrication support, Makers Fair & Keystone Innovators Delta showcases."},
    {"name": "Bala Vikasa", "role": "Community & Social Impact Partner", "desc": "Connects student inquiry directly with rural & civic community sustainability challenges."},
    {"name": "ACIC CBIT", "role": "Innovation & Incubation Partner", "desc": "Supports student project implementation, user feedback & startup incubation exposure."},
    {"name": "TASS & Earth Warriors", "role": "Global Sustainability Partners", "desc": "The Alliance for Sustainable Schools & international climate education integrated across K–12."},
    {"name": "Hexagon & Visiting Mentors", "role": "KIPP Internships & Kinesthium Panels", "desc": "Workplace internships plus mentors from AIC-CCMB, WE Hub, NIFT, JNAFA, PerspectAI, Infinostech & Next Bharat Ventures."},
]

FALLBACK_FAQS: list[dict[str, str]] = [
    {
        "id": "faq_1",
        "topic": "Idea Loom",
        "q": "How is Keystone International School different from other schools?",
        "a": "Keystone is the 3rd school in India and 1st in Hyderabad to integrate an authentic Project-Based Learning model (Idea Loom) directly with Cambridge & IB curricula, culminating in Student-Led Conferences (SLC), Becoming SEL, and Bibliothon on an IGBC Platinum green campus.",
    },
    {
        "id": "faq_2",
        "topic": "Curricula",
        "q": "Which international curricula does Keystone offer?",
        "a": "Reggio Emilia-inspired Early Years (KEYP), Cambridge Primary & IB best practices (Grades 1–8), and KIPP in High School (Grades 9–12) offering Cambridge IGCSE (Gr 9–10) and a choice of IB Diploma Programme (IBDP) or Cambridge AS & A Levels (Gr 11–12). CIS & NEASC accredited.",
    },
    {
        "id": "faq_3",
        "topic": "Admissions",
        "q": "How do I apply or visit Keystone International School?",
        "a": "Submit our Admissions Enquiry Form to Book a Keystone Experience (campus tour & counselling, Mon–Sat 9:00 AM–4:00 PM) or reach Admissions on +91 73063 04444 / WhatsApp +91 73373 26439 / admissions@keystoneeducation.in.",
    },
]


def send_enquiry_email_if_configured(enquiry: dict[str, Any]) -> bool:
    """Optionally relay admissions enquiries directly via SMTP to admissions@keystoneeducation.in if SMTP env vars are set."""
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    target_email = os.getenv("ADMISSIONS_EMAIL_TO", OFFICIAL_CONTACTS["admissions_email"]).strip()

    if not (smtp_host and smtp_user and smtp_pass):
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"Keystone Admissions Enquiry [{enquiry['ref_id']}] — {enquiry['student_name']} ({enquiry['grade']})"
        msg["From"] = smtp_user
        msg["To"] = target_email
        if enquiry.get("email"):
            msg["Reply-To"] = enquiry["email"]
        body = (
            f"New Admissions Enquiry via Keystone International School AI Concierge\n"
            f"---------------------------------------------------------------------\n"
            f"Reference ID:       {enquiry['ref_id']}\n"
            f"Parent Name:        {enquiry['parent_name']}\n"
            f"Child's Name:       {enquiry['student_name']}\n"
            f"Email:              {enquiry['email']}\n"
            f"Mobile Number:      {enquiry['mobile']}\n"
            f"Grade Applying For: {enquiry['grade']}\n"
            f"Academic Year:      {enquiry['academic_year']}\n"
            f"Program Interest:   {enquiry['program']}\n"
            f"Message:            {enquiry.get('message') or '—'}\n"
        )
        msg.set_content(body)
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as srv:
            srv.starttls()
            srv.login(smtp_user, smtp_pass)
            srv.send_message(msg)
        logger.info("Sent admissions enquiry email %s to %s", enquiry["ref_id"], target_email)
        return True
    except Exception as exc:
        logger.warning("SMTP send failed for %s: %s", enquiry.get("ref_id"), exc)
        return False


@dataclass
class KeystoneKnowledgeBase:
    programs: list[dict[str, Any]] = field(default_factory=lambda: list(LEARNING_STAGES))
    curricula: list[dict[str, Any]] = field(default_factory=lambda: list(CURRICULA_METADATA))
    leadership: list[dict[str, Any]] = field(default_factory=lambda: list(LEADERSHIP_METADATA))
    experts: list[dict[str, str]] = field(default_factory=lambda: list(EXPERTS_AND_PARTNERS))
    faqs: list[dict[str, str]] = field(default_factory=lambda: list(FALLBACK_FAQS))
    pages: dict[str, dict[str, Any]] = field(default_factory=dict)
    news_posts: list[dict[str, Any]] = field(default_factory=list)
    contacts: dict[str, Any] = field(default_factory=lambda: dict(OFFICIAL_CONTACTS))
    synced_at: str = ""
    source: str = "initializing"
    last_sync_epoch: float = 0.0
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)

    def __post_init__(self) -> None:
        self.load_snapshot_if_present()

    def stats(self) -> dict[str, Any]:
        nxt = next_5am_ist()
        return {
            "programs_count": len(self.programs),
            "curricula_count": len(self.curricula),
            "leadership_count": len(self.leadership),
            "faqs_count": len(self.faqs),
            "pages_count": len(self.pages),
            "news_count": len(self.news_posts),
            "synced_at": self.synced_at,
            "sync_schedule": "Daily 05:00 AM IST · Keystone Knowledge Repo & Live Sitemap Sync",
            "next_sync_ist": nxt.strftime("%Y-%m-%d %I:%M %p IST"),
            "source": self.source,
            "website": BASE_URL,
        }

    def load_snapshot_if_present(self) -> bool:
        target = SNAPSHOT_PATH if SNAPSHOT_PATH.exists() else BUNDLED_SNAPSHOT_PATH
        if not target.exists():
            return False
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if data.get("faqs"):
                self.faqs = [
                    f for f in data["faqs"]
                    if not is_fee_related_text(f"{f.get('topic', '')} {f.get('q', '')} {f.get('a', '')}")
                ]
            if data.get("pages"):
                cleaned_pages: dict[str, dict[str, Any]] = {}
                for slug, pg in data["pages"].items():
                    if is_fee_related_text(slug) or is_fee_related_text(pg.get("title") or ""):
                        continue
                    pg_copy = dict(pg)
                    pg_copy["excerpt"] = strip_fee_sentences(pg_copy.get("excerpt") or "")
                    pg_copy["content"] = strip_fee_sentences(pg_copy.get("content") or "")
                    cleaned_pages[slug] = pg_copy
                self.pages = cleaned_pages
            if data.get("news_posts"):
                self.news_posts = data["news_posts"]
            self.synced_at = data.get("synced_at") or datetime.now(timezone.utc).isoformat()
            self.source = "knowledge_repo_snapshot"
            return bool(self.faqs)
        except Exception as exc:
            logger.warning("Failed to load snapshot: %s", exc)
            return False

    def is_master_data_fresh_today(self) -> bool:
        if not self.synced_at or len(self.faqs) < 10 or len(self.pages) < 5:
            return False
        try:
            synced_dt = datetime.fromisoformat(self.synced_at.replace("Z", "+00:00")).astimezone(IST)
            return synced_dt >= last_5am_ist()
        except Exception:
            return False

    async def ensure_master_data_ready(self) -> dict[str, Any]:
        if not self.pages:
            self.load_snapshot_if_present()
        if self.is_master_data_fresh_today():
            return self.stats()
        return await self.ensure_fresh(force=False)

    def _save_snapshot(self) -> None:
        try:
            SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "synced_at": self.synced_at,
                "website": BASE_URL,
                "school": "Keystone International School, Hyderabad",
                "faqs": self.faqs,
                "pages": self.pages,
                "news_posts": self.news_posts,
            }
            SNAPSHOT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.warning("Skipping snapshot write (%s)", exc)

    async def ensure_fresh(self, force: bool = False) -> dict[str, Any]:
        if not self.pages:
            self.load_snapshot_if_present()
        now = time.time()
        if not force and self.pages and (now - self.last_sync_epoch) < 300.0:
            return self.stats()
        async with self._lock:
            now = time.time()
            if not force and self.pages and (now - self.last_sync_epoch) < 300.0:
                return self.stats()
            await self._sync_live_blogs_from_sitemap()
            return self.stats()

    async def _sync_live_blogs_from_sitemap(self) -> None:
        """Refresh latest blog titles/stories from keystoneeducation.in/blog-feed.xml while preserving curated Knowledge Repo."""
        headers = {"User-Agent": "Mozilla/5.0 (compatible; KeystoneA2UIConcierge/1.0)"}
        try:
            async with httpx.AsyncClient(headers=headers, timeout=10.0, follow_redirects=True) as client:
                r = await client.get(f"{BASE_URL}/blog-feed.xml")
                if r.status_code == 200 and "<item>" in r.text:
                    items = re.findall(r"<item>(.*?)</item>", r.text, re.S)
                    fresh_posts: list[dict[str, Any]] = []
                    existing_by_link = {p.get("link"): p for p in self.news_posts}
                    for raw_item in items[:12]:
                        t_m = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", raw_item, re.S)
                        l_m = re.search(r"<link>(.*?)</link>", raw_item, re.S)
                        d_m = re.search(r"<description>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</description>", raw_item, re.S)
                        p_m = re.search(r"<pubDate>(.*?)</pubDate>", raw_item, re.S)
                        e_m = re.search(r'url=["\'](https://static\.wixstatic\.com/media/[^"\']+)["\']', raw_item)
                        title = _clean_text(t_m.group(1)) if t_m else ""
                        link = (l_m.group(1).strip() if l_m else BASE_URL)
                        excerpt = _clean_text(d_m.group(1)) if d_m else ""
                        pub = _clean_text(p_m.group(1))[:16] if p_m else "Keystone Story"
                        photo = e_m.group(1) if e_m else (existing_by_link.get(link, {}).get("photo") or OFFICIAL_IMAGES["idealoom_slc"])
                        if photo and "/v1/" not in photo and "wixstatic.com/media/" in photo:
                            fid = photo.rsplit("/", 1)[-1]
                            photo = f"{photo}/v1/fill/w_900,h_560,al_c,q_85/{fid}"
                        if title and not is_fee_related_text(title):
                            fresh_posts.append(
                                {
                                    "id": link.rsplit("/", 1)[-1][:40],
                                    "title": title,
                                    "date": pub,
                                    "excerpt": strip_fee_sentences(excerpt)[:220],
                                    "link": link,
                                    "photo": photo,
                                }
                            )
                    if fresh_posts:
                        seen_links = {p["link"] for p in fresh_posts}
                        merged = fresh_posts + [p for p in self.news_posts if p.get("link") not in seen_links]
                        self.news_posts = merged[:18]
                        self.source = "live_rss_and_knowledge_repo"
            self.synced_at = datetime.now(timezone.utc).isoformat()
            self.last_sync_epoch = time.time()
            self._save_snapshot()
        except Exception as exc:
            logger.info("Live RSS sync skipped (%s); using bundled Knowledge Repo snapshot", exc)
            self.last_sync_epoch = time.time()

    def get_program(self, stage_id: str) -> dict[str, Any] | None:
        key = (stage_id or "").strip().lower()
        for p in self.programs:
            if key in (p["id"], p["short_name"].lower()) or key in p["name"].lower():
                return p
        if any(k in key for k in ("eyp", "keyp", "early", "nursery", "atelier", "reggio", "pp1", "pp2")):
            return self.programs[0]
        if any(k in key for k in ("kpyp", "primary")):
            return self.programs[1]
        if any(k in key for k in ("kmyp", "middle")):
            return self.programs[2]
        if any(k in key for k in ("kipp", "high", "senior", "igcse", "ibdp", "a level", "a-level")):
            return self.programs[3]
        return None

    def get_curriculum(self, curr_id: str) -> dict[str, Any] | None:
        key = (curr_id or "").strip().lower()
        for c in self.curricula:
            if key in (c["id"], c["short_name"].lower()) or key in c["name"].lower():
                return c
        if any(k in key for k in ("ib", "ibdp", "diploma", "tok", "baccalaureate")):
            return self.curricula[1]
        if any(k in key for k in ("a level", "a-level", "as level", "alevel")):
            return self.curricula[2]
        if any(k in key for k in ("cambridge", "caie", "igcse")):
            return self.curricula[0]
        return None

    def search_faqs(self, query: str = "", topic: str = "", limit: int = 6) -> list[dict[str, str]]:
        pool = list(self.faqs)
        if topic:
            tl = topic.lower()
            filtered = [f for f in pool if tl in f.get("topic", "").lower() or tl in f.get("q", "").lower()]
            if filtered:
                pool = filtered

        q = (query or "").strip().lower()
        if not q:
            return pool[:limit]

        stop = {
            "the", "is", "are", "at", "in", "of", "for", "to", "a", "an", "and", "or",
            "what", "where", "how", "when", "who", "which", "does", "do", "can", "my",
            "me", "tell", "about", "keystone", "school", "hyderabad", "please", "want",
        }
        tokens = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 2 and t not in stop]
        if not tokens:
            return pool[:limit]

        scored: list[tuple[int, dict[str, str]]] = []
        for f in pool:
            q_low = f.get("q", "").lower()
            a_low = f.get("a", "").lower()
            t_low = f.get("topic", "").lower()
            score = 20 if q in q_low else 0
            for tok in tokens:
                if tok in q_low:
                    score += 5
                if tok in t_low:
                    score += 3
                if tok in a_low:
                    score += 2
            if score > 0:
                scored.append((score, f))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [f for _, f in scored[:limit]] if scored else pool[:limit]

    def search_knowledge(self, query: str, limit: int = 6) -> list[dict[str, str]]:
        """Full-repo smart Q&A search across FAQs, 7 Knowledge Repo modules, crawled pages & blogs."""
        q = (query or "").strip().lower()
        stop = {
            "the", "is", "are", "at", "in", "of", "for", "to", "a", "an", "and", "or",
            "what", "where", "how", "when", "who", "which", "does", "do", "can", "my",
            "me", "tell", "about", "keystone", "school", "hyderabad", "please", "want",
            "know", "give", "details", "info", "information", "have", "there", "your",
            "their", "with", "from", "this", "that", "today", "hello", "hi", "hey",
            "you", "we", "our", "they", "child", "kid", "kids", "student", "students",
        }
        tokens = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 2 and t not in stop]
        if not tokens:
            return []

        results: list[tuple[int, dict[str, str]]] = []
        min_page_score = 9 if len(tokens) >= 2 else 5

        for f in self.faqs:
            q_low = f.get("q", "").lower()
            a_low = f.get("a", "").lower()
            score = 25 if (q and q in q_low) else 0
            for tok in tokens:
                if re.search(rf"\b{re.escape(tok)}", q_low):
                    score += 7
                if re.search(rf"\b{re.escape(tok)}", a_low):
                    score += 3
            if score >= 3:
                results.append(
                    (
                        score,
                        {
                            "badge": f.get("topic") or "Official FAQ",
                            "title": f["q"],
                            "body": f["a"],
                            "url": f"{BASE_URL}/frequentlyaskedquestions",
                        },
                    )
                )

        for slug, pg in self.pages.items():
            title = pg.get("title") or slug
            content = pg.get("content") or pg.get("excerpt") or ""
            c_low = content.lower()
            t_low = title.lower()
            score = 0
            match_positions: list[int] = []
            for tok in tokens:
                if re.search(rf"\b{re.escape(tok)}", t_low):
                    score += 9
                for m in re.finditer(rf"\b{re.escape(tok)}\w*", c_low):
                    score += 5
                    match_positions.append(m.start())
                    break
            if score >= min_page_score:
                if match_positions:
                    match_positions.sort()
                    snippets: list[str] = []
                    used_ranges: list[tuple[int, int]] = []
                    for pos in match_positions:
                        if any(a <= pos <= b for a, b in used_ranges):
                            continue
                        start = max(0, pos - 90)
                        if start > 0:
                            sp = content.find(" ", start)
                            if sp != -1 and sp < pos:
                                start = sp + 1
                        end = min(len(content), start + 300)
                        seg = content[start:end].strip()
                        if start > 0:
                            seg = "…" + seg
                        if end < len(content):
                            seg = seg.rstrip(" ,;:") + "…"
                        snippets.append(seg)
                        used_ranges.append((start, end))
                        if len(snippets) >= 2:
                            break
                    snippet = " ".join(snippets)
                else:
                    snippet = content[:360].strip() + ("…" if len(content) > 360 else "")
                is_kb = slug.startswith("kb-")
                results.append(
                    (
                        score,
                        {
                            "badge": f"Knowledge Repo · {title[:26]}" if is_kb else f"Page · {title[:26]}",
                            "title": title,
                            "body": snippet,
                            "url": pg.get("link") or BASE_URL,
                        },
                    )
                )

        for post in self.news_posts:
            blob = f"{post.get('title', '')} {post.get('excerpt', '')}".lower()
            score = sum(5 for tok in tokens if re.search(rf"\b{re.escape(tok)}", blob))
            if score >= min_page_score:
                results.append(
                    (
                        score,
                        {
                            "badge": f"Story · {post.get('date', 'Keystone')}",
                            "title": post["title"],
                            "body": post.get("excerpt") or "",
                            "url": post.get("link") or BASE_URL,
                        },
                    )
                )

        results.sort(key=lambda x: x[0], reverse=True)
        seen_titles: set[str] = set()
        deduped: list[dict[str, str]] = []
        for score, item in results:
            key = item["title"].lower()
            if key not in seen_titles:
                seen_titles.add(key)
                item["_score"] = str(score)
                deduped.append(item)
            if len(deduped) >= limit:
                break
        return deduped

    async def live_search_school_and_web(
        self,
        query: str,
        limit: int = 6,
        tinyfish_api_key: str | None = None,
    ) -> list[dict[str, str]]:
        local_hits = self.search_knowledge(query=query, limit=limit)
        strong_local = [h for h in local_hits if int(h.get("_score") or "0") >= 12]
        tf_key = (tinyfish_api_key or os.getenv("TINYFISH_API_KEY") or "").strip()

        if len(strong_local) >= 2 and not tf_key:
            return local_hits

        tf_hits: list[dict[str, str]] = []
        if tf_key:
            tf_hits = await tinyfish_search_and_fetch(query=query, api_key=tf_key, limit=4, fetch_top=2)

        merged: list[dict[str, str]] = []
        seen: set[str] = set()
        for bucket in (tf_hits[:3], strong_local[:3], local_hits, tf_hits[3:]):
            for h in bucket:
                k = h["title"].lower()
                if k not in seen:
                    seen.add(k)
                    merged.append(h)
                if len(merged) >= limit:
                    return merged
        return merged


kb = KeystoneKnowledgeBase()
