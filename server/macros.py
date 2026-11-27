"""Interactive visual A2UI 1.0 @macro components powered by Keystone International School's Knowledge Repository."""

from __future__ import annotations

import json
from urllib.parse import quote

from a2ui.builder.v1_0 import (
    Action,
    ActionEvent,
    Button,
    Card,
    ChoicePicker,
    ChoicePickerOption,
    Column,
    DataBinding,
    Divider,
    FunctionCall,
    Image,
    Row,
    Text,
    TextField,
)
from a2ui.transformers.macros import macro

from keystone_data import (
    ADMISSION_GRADES,
    ADMISSIONS_DOCUMENTS,
    CAMPUS_VIDEOS,
    DIRECT_CAMPUS_MP4_VIDEOS,
    EXPERTS_AND_PARTNERS,
    OFFICIAL_IMAGES,
    ORG_CHART_TIERS,
    SPORTS_ACADEMIES,
    kb,
)

# Per-turn search results populated by agent.py
CURRENT_SEARCH_HITS: list[dict[str, str]] = []


def _open_url_action(url: str) -> Action:
    return Action(function_call=FunctionCall(call="openUrl", args={"url": url}))


@macro
def WelcomeOverviewGrid() -> Column:
    """Step 1: Balanced 3x2 Interactive Full-Bleed Photo Cards showcasing Keystone International School."""
    cards: list = [
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["campus_aerial"],
                        description="Keystone International School IGBC Platinum Green Campus",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### About Keystone"),
                    Text(text="Thinking. Doing. Becoming. · Est. 2016", variant="caption"),
                    Text(text="🟢 CIS · NEASC · IGBC Platinum", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Explore Philosophy →"),
                        action=Action(event=ActionEvent(name="show_about", context={})),
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["stage_kipp"],
                        description="Keystone K-12 Learning Stages — Cambridge & IBDP",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### K–12 Learning & IB / CAIE"),
                    Text(text="KEYP · KPYP · KMYP · KIPP (Gr 9–12)", variant="caption"),
                    Text(text="🟢 Reggio · IGCSE · IBDP · A Levels", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Explore Learning →"),
                        action=Action(event=ActionEvent(name="show_programs", context={})),
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["idealoom_slc"],
                        description="Keystone Idea Loom Project-Based Learning & Venture Lab",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### Idea Loom & Venture Lab"),
                    Text(text="1st PBL School in Hyderabad · AIC–ISB", variant="caption"),
                    Text(text="🟢 Makers Hive · Becoming · Bibliothon", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Explore Idea Loom →"),
                        action=Action(event=ActionEvent(name="show_idealoom", context={})),
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["campus_open_learning"],
                        description="IGBC Platinum Green Campus & Open Learning Studios",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### Green Campus & Labs"),
                    Text(text="Financial District, Puppalaguda", variant="caption"),
                    Text(text="🟢 Solar · Labs · Online Library", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Tour Campus Life →"),
                        action=Action(event=ActionEvent(name="show_campus_life", context={})),
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["sport_basketball"],
                        description="Keystone FIBA Basketball & FIFA Football Academies",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### Sports Academies"),
                    Text(text="15,000 sq. ft. AC FIBA · 14,000 sq. ft. FIFA", variant="caption"),
                    Text(text="🟢 Basketball (KBA) · Football (KFA)", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Explore Sports →"),
                        action=Action(event=ActionEvent(name="show_sports", context={})),
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["admissions"],
                        description="Keystone International School Admissions",
                        variant="mediumFeature",
                        fit="cover",
                    ),
                    Text(text="#### Admissions 2026–28"),
                    Text(text="Book a Keystone Experience · Nursery–Gr 12", variant="caption"),
                    Text(text="🟢 Mon–Sat 9 AM–4 PM · Apply Now", variant="caption"),
                    Button(
                        variant="primary",
                        child=Text(text="Book Visit / Enquire →"),
                        action=Action(event=ActionEvent(name="start_enquiry", context={})),
                    ),
                ]
            )
        ),
    ]
    return Column(children=cards)


@macro
def AboutKeystoneCard() -> Card:
    """Comprehensive About Keystone, Director's Message, Vision, Mission, 4 Core Values & Global Accreditations."""
    return Card(
        child=Column(
            children=[
                Row(
                    align="center",
                    children=[
                        Image(
                            url=OFFICIAL_IMAGES["portrait_srilakshmi"],
                            description="Srilakshmi Reddy — Founder & Director, Keystone International School",
                            variant="avatar",
                            fit="cover",
                        ),
                        Column(
                            children=[
                                Text(text="### About Keystone International School, Hyderabad"),
                                Text(
                                    text="🟢 Thinking. Doing. Becoming. · Est. 2016 · Early Years to Grade 12",
                                    variant="caption",
                                ),
                                Text(
                                    text="📍 Financial District, Puppalaguda · CIS · NEASC · Cambridge · IBDP · IGBC Platinum",
                                    variant="caption",
                                ),
                            ]
                        ),
                    ],
                ),
                Divider(),
                Text(
                    text=(
                        "**Who We Are:** *\"Learning that becomes meaningful when students can use it.\"* "
                        "Founded in 2016 by **Srilakshmi Reddy** (Founder & Director) and **Pushkin Reddy** (MD & Chairman), "
                        "Keystone is the **1st school in Hyderabad** (and 3rd in India) to weave authentic **Project-Based Learning (Idea Loom)** "
                        "directly into globally accredited **Cambridge (CAIE)** and **IB Diploma Programme (IBDP)** pathways.\n\n"
                        "**Our Vision:** Embody educational excellence on a global scale, fostering a globally-minded community of learners who embrace innovation, knowledge, empathy, and proficiency.\n"
                        "**Our Mission:** Promote independent critical-thinking learners deeply engaged with their community through authentic, real-world experiences.\n\n"
                        "**Four Pillars Shaping Every Keystonian:**\n"
                        "• **01 Curiosity & 02 Application:** Question deeply and turn knowledge into tangible real-world solutions\n"
                        "• **03 Collaboration & 04 Reflection:** Work alongside peers, educators, startups & communities across visionary sections (**Goodall, Kalam & Miyawaki**)\n"
                        "• **Mindful Daily Culture:** Welcomed every morning with **Namaste**, **Step In, Shoes Off** calm studios & **Becoming** (teachers-first SEL)"
                    )
                ),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Book a Keystone Experience"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Meet Founders & Org Chart"),
                            action=Action(event=ActionEvent(name="show_leadership", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Explore K–12 Learning"),
                            action=Action(event=ActionEvent(name="show_programs", context={})),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Official About Page ↗"),
                            action=_open_url_action(kb.contacts["about_url"]),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def ProgramsOverviewGrid() -> Card:
    """Step 2: Interactive 3-column K-12 Learning Stages & Curricula Tiles with official Cambridge & IB Logos."""
    tiles = [
        ("Early Years (KEYP)", "Nursery–PP2 · Reggio Atelier", "", "select_program", {"stage": "early_years"}),
        ("Primary School (KPYP)", "Grades 1–5 · Be Curious", OFFICIAL_IMAGES["cambridge_logo"], "select_program", {"stage": "primary"}),
        ("Middle School (KMYP)", "Grades 6–8 · Be Resilient", OFFICIAL_IMAGES["cambridge_logo"], "select_program", {"stage": "middle"}),
        ("High School (KIPP)", "Gr 9–12 · IGCSE, IBDP & A Levels", OFFICIAL_IMAGES["ib_logo"], "select_program", {"stage": "kipp"}),
        ("Compare IB · IGCSE · A Levels", "Global Curricula & CBSE Bridge", OFFICIAL_IMAGES["ib_logo"], "show_curricula", {}),
        ("Idea Loom & Venture Lab", "PBL · AIC–ISB · Makers Hive", OFFICIAL_IMAGES["idealoom_logo"], "show_idealoom", {}),
    ]

    tile_buttons = [
        Button(
            variant="default",
            child=Text(text=f"{label} | {badge} | {logo}" if logo else f"{label} | {badge}"),
            action=Action(event=ActionEvent(name=act, context=ctx)),
        )
        for label, badge, logo, act, ctx in tiles
    ]

    return Card(
        child=Column(
            children=[
                Row(
                    align="center",
                    children=[
                        Image(
                            url=OFFICIAL_IMAGES["campus_aerial"],
                            description="Keystone International School Learning Continuum",
                            variant="avatar",
                            fit="cover",
                        ),
                        Column(
                            children=[
                                Text(text="### K–12 Learning Stages & International Curricula"),
                                Text(
                                    text="🟢 Reggio Emilia Early Years · Cambridge (Primary, IGCSE, AS/A Levels) · IB Diploma (IBDP)",
                                    variant="caption",
                                ),
                                Text(
                                    text="📍 CIS & NEASC Accredited · Smooth CBSE-to-International Transition (8–16 Weeks)",
                                    variant="caption",
                                ),
                            ]
                        ),
                    ],
                ),
                Text(
                    text=(
                        "• **No Rote Textbooks:** Educators design conceptual, differentiated learning anchored in **Idea Loom PBL**\n"
                        "• **Dual High School Pathways (KIPP Gr 9–12):** Cambridge **IGCSE** followed by **IBDP** or **Cambridge AS & A Levels**\n"
                        "• **Global Languages:** Telangana norms + **French** and **Spanish**"
                    ),
                    variant="caption",
                ),
                Row(justify="start", children=tile_buttons),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Book a Keystone Experience"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Watch Parent Videos"),
                            action=Action(event=ActionEvent(name="show_videos", context={})),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Curriculum FAQs"),
                            action=Action(event=ActionEvent(name="show_faqs", context={"topic": "Curricula"})),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def ProgramDetailCard(stage: str = "kipp") -> Card:
    """Dedicated single learning-stage deep-dive card (KEYP, KPYP, KMYP, or KIPP)."""
    prog = kb.get_program(stage) or kb.programs[3]
    highlights_md = "\n".join(f"• {h}" for h in prog["highlights"])
    return Card(
        child=Column(
            children=[
                Row(
                    align="center",
                    children=[
                        Image(
                            url=prog["logo"],
                            description=prog["name"],
                            variant="avatar",
                            fit="contain",
                        ),
                        Column(
                            children=[
                                Text(text=f"### {prog['name']}"),
                                Text(text=f"🟢 {prog['motto']} · {prog['grades']}", variant="caption"),
                                Text(text=f"📍 {prog['badge']}", variant="caption"),
                            ]
                        ),
                    ],
                ),
                Image(
                    url=prog["photo"],
                    description=prog["name"],
                    variant="largeFeature",
                    fit="cover",
                ),
                Text(text=prog["summary"]),
                Divider(),
                Text(text=highlights_md, variant="caption"),
                Text(text=f"**Best Suited For:** {prog['ideal_for']}", variant="caption"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text=f"Enquire for {prog['short_name']}"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={"program": prog["short_name"]})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Compare IB · IGCSE · A Levels"),
                            action=Action(event=ActionEvent(name="show_curricula", context={})),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="All 4 Learning Stages"),
                            action=Action(event=ActionEvent(name="show_programs", context={})),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def CurriculumDetailCard(curriculum: str = "ibdp") -> Card:
    """Dedicated SINGLE-curriculum deep-dive card with Official Cambridge / IB Board Logo & Student Photo."""
    cur = kb.get_curriculum(curriculum) or kb.curricula[0]
    stages_md = "\n".join(f"• {s}" for s in cur["stages"])
    return Card(
        child=Column(
            children=[
                Row(
                    align="center",
                    children=[
                        Image(
                            url=cur["logo"],
                            description=cur["name"],
                            variant="avatar",
                            fit="contain",
                        ),
                        Column(
                            children=[
                                Text(text=f"### {cur['headline']}"),
                                Text(text=f"🟢 {cur['grades']} · {cur['badge']}", variant="caption"),
                                Text(text="📍 Keystone International School · Financial District, Hyderabad", variant="caption"),
                            ]
                        ),
                    ],
                ),
                Image(
                    url=cur["student_photo"],
                    description=f"Keystone {cur['short_name']} Students",
                    variant="largeFeature",
                    fit="cover",
                ),
                Text(text=cur["summary"]),
                Divider(),
                Text(text=stages_md, variant="caption"),
                Text(text=f"**Best Suited For:** {cur['ideal_for']}", variant="caption"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text=f"Enquire for {cur['short_name']}"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={"program": cur["short_name"]})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Curriculum FAQs"),
                            action=Action(event=ActionEvent(name="show_faqs", context={"topic": "Curricula"})),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Compare All Curricula"),
                            action=Action(event=ActionEvent(name="show_curricula", context={})),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def CurriculaGrid(focus: str = "") -> Column:
    """3-column comparison cards for Cambridge IGCSE, IB Diploma Programme (IBDP), and Cambridge AS & A Levels."""
    ordered = list(kb.curricula)
    if focus:
        fl = focus.lower()
        ordered.sort(key=lambda x: 0 if x["id"] == fl else 1)

    cards: list = []
    for cur in ordered:
        stages_short = "\n".join(
            f"• {s.split(':')[0]}**" if s.startswith("**") and ":" in s else f"• {s[:95]}"
            for s in cur["stages"]
        )
        cards.append(
            Card(
                child=Column(
                    children=[
                        Row(
                            align="center",
                            children=[
                                Image(
                                    url=cur["logo"],
                                    description=cur["name"],
                                    variant="avatar",
                                    fit="contain",
                                ),
                                Column(
                                    children=[
                                        Text(text=f"#### {cur['short_name']}"),
                                        Text(text=f"**{cur['grades']}**", variant="caption"),
                                        Text(text=f"🟢 {cur['badge']}", variant="caption"),
                                    ]
                                ),
                            ],
                        ),
                        Image(
                            url=cur["student_photo"],
                            description=f"Keystone {cur['short_name']} Learners",
                            variant="largeFeature",
                            fit="cover",
                        ),
                        Text(text=cur["summary"], variant="caption"),
                        Text(text=stages_short, variant="caption"),
                        Divider(),
                        Row(
                            justify="start",
                            children=[
                                Button(
                                    variant="primary",
                                    child=Text(text=f"Explore {cur['short_name']}"),
                                    action=Action(event=ActionEvent(name="select_curriculum", context={"curriculum": cur["id"]})),
                                ),
                                Button(
                                    variant="default",
                                    child=Text(text="Enquire"),
                                    action=Action(event=ActionEvent(name="start_enquiry", context={"program": cur["short_name"]})),
                                ),
                            ],
                        ),
                    ]
                )
            )
        )
    return Column(children=cards)


@macro
def IdeaLoomEdgeCard(focus: str = "") -> Column:
    """3-column showcase of Idea Loom PBL, Keystone Venture Lab (AIC–ISB) & Partners, and Becoming SEL + Bibliothon."""
    cards = [
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["idealoom_slc"],
                        description="Idea Loom Project-Based Learning & Student-Led Conference",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### Idea Loom PBL & Makers Hive"),
                    Text(text="🟢 1st PBL School in Hyderabad · 6-Stage Cycle", variant="caption"),
                    Text(
                        text=(
                            "• Students observe community needs, research with mentors, prototype in **Makers Hive**, and pitch at **Student-Led Conferences (SLC)** & **Kinesthium**\n"
                            "• Real inventions: *CropAlert* (AI crop disease), *Doctor Fumes*, *Cheriyal Charms*, *Incluvia* & *Atom Shield*"
                        ),
                        variant="caption",
                    ),
                    Divider(),
                    Row(
                        justify="start",
                        children=[
                            Button(
                                variant="default",
                                child=Text(text="Latest Student Stories"),
                                action=Action(event=ActionEvent(name="show_news", context={})),
                            ),
                        ],
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["venture_lab"],
                        description="Keystone Venture Lab with AIC-ISB",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### Venture Lab (AIC–ISB) & Partners"),
                    Text(text="🟢 12-Month Student Entrepreneurship", variant="caption"),
                    Text(
                        text=(
                            "• Created with **AIC–ISB**: selected students validate Passion Projects with startup mentors through real user research\n"
                            "• Ecosystem partners: **T-Works** prototyping, **Bala Vikasa**, **ACIC CBIT**, **TASS**, **Earth Warriors** & **Hexagon** KIPP internships"
                        ),
                        variant="caption",
                    ),
                    Divider(),
                    Row(
                        justify="start",
                        children=[
                            Button(
                                variant="default",
                                child=Text(text="Partners & Leadership"),
                                action=Action(event=ActionEvent(name="show_leadership", context={"focus": "admin"})),
                            ),
                        ],
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["becoming_sel"],
                        description="Becoming SEL & Bibliothon Reading Programme",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### Becoming (SEL) & Bibliothon"),
                    Text(text="🟢 Teachers-First SEL · 21+ Student Books", variant="caption"),
                    Text(
                        text=(
                            "• **Becoming:** Built for teachers first (monthly reflective circles) so empathy & emotional maturity are modelled authentically\n"
                            "• **Bibliothon & Oracy:** Guided reading marathons producing 21+ published student authors at **BizLit Fest** + **Money Matters** & **Village Immersion**"
                        ),
                        variant="caption",
                    ),
                    Divider(),
                    Row(
                        justify="start",
                        children=[
                            Button(
                                variant="primary",
                                child=Text(text="Book a Keystone Experience"),
                                action=Action(event=ActionEvent(name="start_enquiry", context={})),
                            ),
                        ],
                    ),
                ]
            )
        ),
    ]
    if focus == "venture_lab":
        cards = [cards[1], cards[0], cards[2]]
    elif focus in ("becoming", "bibliothon"):
        cards = [cards[2], cards[0], cards[1]]
    return Column(children=cards)


@macro
def CampusLifeGallery() -> Column:
    """3-column photo showcase of IGBC Platinum Green Campus, Labs/Makers Hive/Online Library, and Culture/Transport/Safety."""
    cards = [
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["campus_open_learning"],
                        description="IGBC Platinum-Rated Green Campus & Open Learning Studios",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### IGBC Platinum Green Campus"),
                    Text(text="🟢 Solar · Rainwater · Composting · Earth Warriors", variant="caption"),
                    Text(
                        text=(
                            "• Naturally lit, **sound-proof & dust-proof** Learning Studios with direct indoor-outdoor access\n"
                            "• Solar panels, rainwater harvesting, wastewater treatment & kitchen composting (*'Lunch Tray to Living Soil'*)\n"
                            "• Mindful culture: morning **Namaste** & **Step In, Shoes Off** calm learning spaces"
                        ),
                        variant="caption",
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["tifr_stem"],
                        description="Science Labs, Makers Hive & STEM Discovery",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### Labs, Makers Hive & Digital Library"),
                    Text(text="🟢 Physics · Chem · Bio · CS · Makerspace", variant="caption"),
                    Text(
                        text=(
                            "• Dedicated **Makers Hive**, Physics, Chemistry, Biology & Computer Labs for hands-on IGCSE/IBDP/PBL work\n"
                            "• Music, Dance, Art Rooms, Indoor Convention Arena & Open-Air Amphitheatre\n"
                            "• **Online Library:** NDLI (IIT Kharagpur), Global Digital Library, UNESDOC, Oxford Owl & Keystone Digital Library"
                        ),
                        variant="caption",
                    ),
                ]
            )
        ),
        Card(
            child=Column(
                children=[
                    Image(
                        url=OFFICIAL_IMAGES["campus_urban"],
                        description="Financial District Urban Sanctuary, Transport & Safety",
                        variant="largeFeature",
                        fit="cover",
                    ),
                    Text(text="#### Urban Sanctuary, Dining & Safety"),
                    Text(text="🟢 Financial District · Short Commutes · CCTV", variant="caption"),
                    Text(
                        text=(
                            "• Located in **Financial District, Puppalaguda** — serving Nanakramguda, Gachibowli, Kokapet, Tellapur, Jubilee & Banjara Hills\n"
                            "• Supportive school bus transport, vigilant compassionate security, CCTV & **Good Eats** nutrition culture\n"
                            "• Low teacher–student ratio ensuring warm personal mentorship"
                        ),
                        variant="caption",
                    ),
                ]
            )
        ),
        Row(
            justify="start",
            children=[
                Button(
                    variant="primary",
                    child=Text(text="Book a Keystone Experience"),
                    action=Action(event=ActionEvent(name="start_enquiry", context={})),
                ),
                Button(
                    variant="default",
                    child=Text(text="Watch Parent Videos"),
                    action=Action(event=ActionEvent(name="show_videos", context={})),
                ),
                Button(
                    variant="borderless",
                    child=Text(text="Google Maps Directions ↗"),
                    action=_open_url_action(kb.contacts["maps_url"]),
                ),
            ],
        ),
    ]
    return Column(children=cards)


@macro
def SportsAcademiesCard(sport: str = "") -> Column:
    """Showcase for Keystone Basketball Academy (FIBA indoor) & Keystone Football Academy (FIFA artificial turf)."""
    sl = (sport or "").lower()
    keys = ["basketball", "football"]
    if "foot" in sl or "soccer" in sl:
        keys = ["football", "basketball"]

    cards: list = []
    for k in keys:
        sp = SPORTS_ACADEMIES[k]
        cards.append(
            Card(
                child=Column(
                    children=[
                        Text(text=f"#### {sp['name']}"),
                        Text(text=f"🟢 {sp['badge']}", variant="caption"),
                        Image(
                            url=OFFICIAL_IMAGES[sp["photo_key"]],
                            description=sp["name"],
                            variant="largeFeature",
                            fit="cover",
                        ),
                        Text(text=sp["facilities"], variant="caption"),
                        Divider(),
                        Text(text=sp["coaching"], variant="caption"),
                        Divider(),
                        Row(
                            justify="start",
                            children=[
                                Button(
                                    variant="primary",
                                    child=Text(text="Enquire About Sports"),
                                    action=Action(
                                        event=ActionEvent(
                                            name="start_enquiry",
                                            context={"message": f"Interested in {sp['name']} and school admissions."},
                                        )
                                    ),
                                ),
                                Button(
                                    variant="borderless",
                                    child=Text(text="Academy Page ↗"),
                                    action=_open_url_action(sp["url"]),
                                ),
                            ],
                        ),
                    ]
                )
            )
        )

    cards.append(
        Row(
            justify="start",
            children=[
                Button(
                    variant="default",
                    child=Text(text="Meet Sports Leadership"),
                    action=Action(event=ActionEvent(name="show_leadership", context={"focus": "sports"})),
                ),
                Button(
                    variant="default",
                    child=Text(text="Web WhatsApp (+91 73373 26439) ↗"),
                    action=_open_url_action(kb.contacts["whatsapp_url"]),
                ),
            ],
        )
    )
    return Column(children=cards)


@macro
def CampusVideosView() -> Column:
    """Interactive click-to-play YouTube Parent Testimonials + Official Campus Tour MP4 Walkthrough link."""
    cards: list = []
    for v in CAMPUS_VIDEOS:
        cards.append(
            Card(
                child=Column(
                    children=[
                        Text(text=f"VIDEO::{v['id']}"),
                        Text(text=f"🟢 {v['tag']}", variant="caption"),
                        Text(text=f"#### {v['title']}"),
                        Text(text=v["subtitle"], variant="caption"),
                    ]
                )
            )
        )
    cards.append(
        Row(
            justify="start",
            children=[
                Button(
                    variant="primary",
                    child=Text(text="Book a Keystone Experience"),
                    action=Action(event=ActionEvent(name="start_enquiry", context={})),
                ),
                Button(
                    variant="default",
                    child=Text(text="Watch Green Campus Film ↗"),
                    action=_open_url_action(DIRECT_CAMPUS_MP4_VIDEOS["green_campus"]),
                ),
                Button(
                    variant="borderless",
                    child=Text(text="Official YouTube Channel ↗"),
                    action=_open_url_action(kb.contacts["youtube_channel"]),
                ),
            ],
        )
    )
    return Column(children=cards)


@macro
def LeadershipDirectory(focus: str = "all") -> Card:
    """Interactive Hierarchical School Org Chart with official portraits across Founders, Dean, Wing Heads, PD, Innovation & Sports."""
    org_payload = json.dumps(
        {"focus": (focus or "all").lower(), "tiers": ORG_CHART_TIERS},
        ensure_ascii=False,
    )
    return Card(
        child=Column(
            children=[
                Text(text="### Keystone International School — Leadership & Organization Chart"),
                Text(
                    text="🟢 Founders · Dean of Academics · Wing Heads (EYP / Primary / Middle / Senior) · Innovation & PD · Sports",
                    variant="caption",
                ),
                Text(text=f"ORGCHART::{org_payload}"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Book a Keystone Experience"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Faculty & PD Center"),
                            action=Action(event=ActionEvent(name="show_faculty", context={})),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Official Leadership Page ↗"),
                            action=_open_url_action(f"{kb.contacts['website']}/ourleadership"),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def FaqDirectory(query: str = "", topic: str = "") -> Column:
    """Searchable official FAQs from Keystone International School's Knowledge Repository."""
    matches = kb.search_faqs(query=query, topic=topic, limit=6)
    cards: list = []
    for item in matches[:6]:
        cards.append(
            Card(
                child=Column(
                    children=[
                        Text(text=f"🟢 {item.get('topic', 'FAQ')}", variant="caption"),
                        Text(text=f"#### {item['q']}"),
                        Text(text=item["a"], variant="caption"),
                    ]
                )
            )
        )
    cards.append(
        Row(
            justify="start",
            children=[
                Button(
                    variant="primary",
                    child=Text(text="Book a Keystone Experience"),
                    action=Action(event=ActionEvent(name="start_enquiry", context={})),
                ),
                Button(
                    variant="default",
                    child=Text(text="Contacts, Maps & Documents"),
                    action=Action(event=ActionEvent(name="show_contacts", context={})),
                ),
            ],
        )
    )
    return Column(children=cards)


@macro
def LatestNewsCard() -> Column:
    """Latest Keystone Idea Loom student innovations, Venture Lab sessions, BizLit Fest & campus stories."""
    posts = kb.news_posts[:6]
    cards: list = []
    for p in posts:
        col_children: list = []
        if p.get("photo"):
            col_children.append(
                Image(
                    url=p["photo"],
                    description=p["title"],
                    variant="largeFeature",
                    fit="cover",
                )
            )
        col_children.extend(
            [
                Text(text=f"🟢 {p.get('date') or 'Keystone Story'}", variant="caption"),
                Text(text=f"#### {p['title']}"),
                Text(text=p.get("excerpt") or "", variant="caption"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="borderless",
                            child=Text(text="Read Story ↗"),
                            action=_open_url_action(p.get("link") or kb.contacts["website"]),
                        ),
                    ],
                ),
            ]
        )
        cards.append(Card(child=Column(children=col_children)))

    cards.append(
        Row(
            justify="start",
            children=[
                Button(
                    variant="primary",
                    child=Text(text="Book a Keystone Experience"),
                    action=Action(event=ActionEvent(name="start_enquiry", context={})),
                ),
                Button(
                    variant="default",
                    child=Text(text="Explore Idea Loom & Venture Lab"),
                    action=Action(event=ActionEvent(name="show_idealoom", context={})),
                ),
            ],
        )
    )
    return Column(children=cards)


@macro
def AdmissionsEnquiryForm(program: str = "KIPP (Grades 9–12)") -> Card:
    """Official Keystone International School 'Book My Keystone Experience' Admissions Enquiry Form."""
    program_options = [
        ChoicePickerOption(label="Early Years (KEYP · Reggio)", value="Early Years (KEYP)"),
        ChoicePickerOption(label="Primary (KPYP · Gr 1–5)", value="Primary (KPYP)"),
        ChoicePickerOption(label="Middle (KMYP · Gr 6–8)", value="Middle (KMYP)"),
        ChoicePickerOption(label="KIPP (IGCSE / IBDP / A Levels)", value="KIPP (Grades 9–12)"),
    ]
    grade_options = [ChoicePickerOption(label=g, value=g) for g in ADMISSION_GRADES]
    year_options = [
        ChoicePickerOption(label="2026–27 (Midterm)", value="2026–27 (Midterm)"),
        ChoicePickerOption(label="2027–28", value="2027–28"),
    ]

    return Card(
        child=Column(
            children=[
                Row(
                    align="center",
                    children=[
                        Image(
                            url=OFFICIAL_IMAGES["admissions"],
                            description="Keystone International School Admissions",
                            variant="avatar",
                            fit="cover",
                        ),
                        Column(
                            children=[
                                Text(text="### Start Your Keystone Journey — Book a Campus Experience"),
                                Text(
                                    text="Mon–Sat, 9:00 AM – 4:00 PM · admissions@keystoneeducation.in · +91 73063 04444",
                                    variant="caption",
                                ),
                            ]
                        ),
                    ],
                ),
                Divider(),
                Row(
                    align="start",
                    children=[
                        ChoicePicker(
                            label="Program / Pathway Interest",
                            variant="mutuallyExclusive",
                            display_style="chips",
                            options=program_options,
                            value=DataBinding(path="/enquiry/program"),
                        ),
                        ChoicePicker(
                            label="Academic Year *",
                            variant="mutuallyExclusive",
                            display_style="chips",
                            options=year_options,
                            value=DataBinding(path="/enquiry/academicYear"),
                        ),
                    ],
                ),
                TextField(
                    label="PARENT NAME *",
                    placeholder="Enter parent / guardian full name",
                    value=DataBinding(path="/enquiry/parentName"),
                ),
                TextField(
                    label="CHILD'S NAME *",
                    placeholder="Enter child's full name",
                    value=DataBinding(path="/enquiry/studentName"),
                ),
                TextField(
                    label="MOBILE NUMBER *",
                    placeholder="10-digit mobile number (e.g., 9876543210)",
                    value=DataBinding(path="/enquiry/mobile"),
                ),
                TextField(
                    label="EMAIL *",
                    placeholder="parent@example.com",
                    value=DataBinding(path="/enquiry/email"),
                ),
                ChoicePicker(
                    label="GRADE APPLYING FOR *",
                    variant="mutuallyExclusive",
                    display_style="chips",
                    options=grade_options,
                    value=DataBinding(path="/enquiry/grade"),
                ),
                TextField(
                    label="MESSAGE",
                    placeholder="Any questions on Idea Loom, IGCSE/IBDP/A Levels, CBSE transition, or sports academies…",
                    value=DataBinding(path="/enquiry/message"),
                ),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Book My Keystone Experience"),
                            action=Action(
                                event=ActionEvent(
                                    name="confirm_enquiry",
                                    context={
                                        "program": DataBinding(path="/enquiry/program"),
                                        "academicYear": DataBinding(path="/enquiry/academicYear"),
                                        "parentName": DataBinding(path="/enquiry/parentName"),
                                        "studentName": DataBinding(path="/enquiry/studentName"),
                                        "mobile": DataBinding(path="/enquiry/mobile"),
                                        "email": DataBinding(path="/enquiry/email"),
                                        "grade": DataBinding(path="/enquiry/grade"),
                                        "message": DataBinding(path="/enquiry/message"),
                                    },
                                )
                            ),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Call +91 73063 04444 ↗"),
                            action=_open_url_action("tel:+917306304444"),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def EnquiryConfirmation(
    ref_id: str,
    program: str,
    parent_name: str,
    student_name: str,
    email: str,
    mobile: str,
    grade: str,
    academic_year: str,
    message: str = "",
    email_sent: str = "false",
) -> Card:
    """Confirmed Admissions Enquiry ticket with 1-click Email to admissions@keystoneeducation.in & Web WhatsApp."""
    was_emailed = email_sent.lower() == "true"
    summary_plain = (
        f"Admissions Enquiry ({ref_id}) - Keystone International School, Hyderabad\n"
        f"Parent Name: {parent_name}\n"
        f"Child's Name: {student_name}\n"
        f"Email: {email}\n"
        f"Mobile: {mobile}\n"
        f"Grade Applying For: {grade}\n"
        f"Academic Year: {academic_year}\n"
        f"Program Interest: {program}\n"
        f"Message: {message or 'Please help us book a Keystone Experience campus tour.'}"
    )

    mailto_url = (
        f"mailto:{kb.contacts['admissions_email']}"
        f"?subject={quote(f'Admissions Enquiry [{ref_id}] - {student_name} ({grade}, {academic_year})')}"
        f"&body={quote(summary_plain)}"
    )
    wa_url = f"https://web.whatsapp.com/send?phone={kb.contacts['whatsapp_digits']}&text={quote(summary_plain)}"

    details = [
        f"**Parent Name:** {parent_name} · **Mobile:** {mobile} · **Email:** {email}",
        f"**Student:** {student_name} · **Grade Applying For:** {grade} ({academic_year})",
        f"**Pathway:** Keystone International School, Financial District · **{program}**",
    ]
    if message:
        details.append(f"**Message:** {message}")

    delivery_note = (
        f"✅ **Automatically emailed to `{kb.contacts['admissions_email']}`.** Our admissions counsellors will reach out promptly."
        if was_emailed
        else f"📩 **Enquiry registered!** Tap **Email {kb.contacts['admissions_email']}** or **Send on Web WhatsApp ({kb.contacts['whatsapp_phone']})** below to connect directly with our Admissions Office right now."
    )

    return Card(
        child=Column(
            children=[
                Text(text=f"### ✓ Thank You! Keystone Experience Registered · {ref_id}"),
                Divider(),
                Text(text="\n".join(details)),
                Text(text=delivery_note, variant="caption"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text=f"Email {kb.contacts['admissions_email']} ↗"),
                            action=_open_url_action(mailto_url),
                        ),
                        Button(
                            variant="default",
                            child=Text(text=f"Send on Web WhatsApp ({kb.contacts['whatsapp_phone']}) ↗"),
                            action=_open_url_action(wa_url),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Google Maps Directions ↗"),
                            action=_open_url_action(kb.contacts["maps_url"]),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def ContactAndHelplinesCard() -> Card:
    """Official Admissions Helpline, WhatsApp, Emails, Visit Timings, Google Maps & Documents."""
    c = kb.contacts
    docs_md = " · ".join(ADMISSIONS_DOCUMENTS)
    return Card(
        child=Column(
            children=[
                Text(text="### Admissions Desk, Campus Location & Required Documents"),
                Divider(),
                Text(
                    text=(
                        f"📞 **Call Admissions:** {c['admissions_phone']}\n"
                        f"💬 **Web WhatsApp:** {c['whatsapp_phone']}\n"
                        f"✉️ **Emails:** {c['admissions_email']} · {c['general_email']} · {c['careers_email']}\n"
                        f"🕒 **Campus Visit Timings:** {c['visit_timings']}\n"
                        f"🏫 **Address:** {c['address']}"
                    )
                ),
                Divider(),
                Text(text=f"**Documents for Admission:** {docs_md}", variant="caption"),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Open Admissions Form"),
                            action=Action(event=ActionEvent(name="start_enquiry", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text=f"Web WhatsApp ({c['whatsapp_phone']}) ↗"),
                            action=_open_url_action(c["whatsapp_url"]),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Google Maps Directions ↗"),
                            action=_open_url_action(c["maps_url"]),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Visit keystoneeducation.in ↗"),
                            action=_open_url_action(c["website"]),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def TransportAndSafetyCard(focus: str = "transport") -> Card:
    """School Transport Connectivity, Sound/Dust-Proof Studios & Compassionate Campus Security."""
    c = kb.contacts
    if focus == "safety":
        heading = "### Campus Safety, Sound-Proof Studios & Student Wellbeing"
        badge = "🟢 Sound & Dust-Proof Studios · Vigilant Compassionate Security · CCTV"
        body = (
            "**Healthy, Protected Learning Spaces:**\n"
            "• All classrooms & learning studios are **sound-proof and dust-proof** with protective glass doors and abundant natural ventilation\n"
            "• **Vigilant & Compassionate Security:** Trained security personnel, monitored campus access & CCTV across learning and sports zones\n"
            "• **Wellbeing & Health:** In-house **Nutritionist & Physiotherapist** (Sports Academies), medical care, **Good Eats** nutrition & our **Becoming** SEL ecosystem"
        )
    else:
        heading = "### School Transport & Financial District Connectivity"
        badge = "🟢 Convenient Urban Location · Supportive Bus Staff · West & Central Hyderabad"
        body = (
            "**Convenient Neighborhood Accessibility:**\n"
            "• Located right inside **Financial District, Puppalaguda**, allowing shorter commutes so children spend more time learning, playing & exploring\n"
            "• Serves key residential corridors including **Nanakramguda, Gachibowli, Kokapet, Tellapur, Jubilee Hills & Banjara Hills**\n"
            "• **Supportive Bus Staff:** Parents consistently highlight our attentive, caring school bus & support staff focused on every child's safety and comfort\n"
            "• Contact Admissions on **+91 73063 04444** or WhatsApp **+91 73373 26439** for exact pickup routes for your community"
        )

    return Card(
        child=Column(
            children=[
                Text(text=heading),
                Text(text=badge, variant="caption"),
                Image(
                    url=OFFICIAL_IMAGES["campus_urban"],
                    description="Keystone International School Financial District Campus",
                    variant="largeFeature",
                    fit="cover",
                ),
                Text(text=body),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Enquire About Bus Routes"),
                            action=Action(
                                event=ActionEvent(
                                    name="start_enquiry",
                                    context={"message": "Please share school bus route coverage for our residential community."},
                                )
                            ),
                        ),
                        Button(
                            variant="default",
                            child=Text(text=f"Web WhatsApp ({c['whatsapp_phone']}) ↗"),
                            action=_open_url_action(c["whatsapp_url"]),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Google Maps Directions ↗"),
                            action=_open_url_action(c["maps_url"]),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def CareersAndTeacherCard() -> Card:
    """Educator Careers, Vacancies & Professional Development Center at Keystone International School."""
    c = kb.contacts
    return Card(
        child=Column(
            children=[
                Text(text="### Careers & Educator Growth at Keystone International School"),
                Text(
                    text="🟢 Dedicated Professional Development Center · Becoming Teachers-First SEL · Financial District",
                    variant="caption",
                ),
                Image(
                    url=OFFICIAL_IMAGES["faculty_team"],
                    description="Keystone Educators & Learning Community",
                    variant="largeFeature",
                    fit="cover",
                ),
                Text(
                    text=(
                        "**What We Value in Keystone Educators:**\n"
                        "• Flexibility & openness to Project-Based Learning (Idea Loom), alignment with our core values, strong communication & lifelong curiosity\n"
                        "• Supported by our **Professional Development Center** (annual Cambridge IGCSE/IB training & monthly reflective circles under *Becoming*)\n\n"
                        "**Current Role Categories:**\n"
                        "• **Early Years:** EYP Homeroom Teacher (HRT) & Co-HRT (2–3 yrs)\n"
                        "• **Primary School:** Primary HRT (B.Ed. + 3+ yrs IB PYP exp.) & Co-Teachers (2–3 yrs)\n"
                        "• **Secondary & High School:** English, Biology, Mathematics (3–5+ yrs) & High School Global Perspectives / History (5+ yrs)\n"
                        "• **Admin & Creative:** Accounts Manager (3–5 yrs) & Jr Graphic Designer / Video Editor (0–2 yrs)\n\n"
                        f"**Apply Directly:** Email your resume to **{c['careers_email']}** or apply via `keystoneeducation.in/careers`"
                    )
                ),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Open Official Careers Page ↗"),
                            action=_open_url_action(c["careers_url"]),
                        ),
                        Button(
                            variant="default",
                            child=Text(text=f"Email {c['careers_email']} ↗"),
                            action=_open_url_action(f"mailto:{c['careers_email']}?subject=Educator%20Application%20-%20Keystone%20International%20School"),
                        ),
                        Button(
                            variant="borderless",
                            child=Text(text="Meet School Leadership"),
                            action=Action(event=ActionEvent(name="show_leadership", context={})),
                        ),
                    ],
                ),
            ]
        )
    )


@macro
def SmartAnswerCard(query: str = "") -> Column:
    """Knowledge Repo + Live Site search answer cards."""
    hits = CURRENT_SEARCH_HITS if CURRENT_SEARCH_HITS else kb.search_knowledge(query=query, limit=6)
    cards: list = []

    if not hits:
        return Column(
            children=[
                Card(
                    child=Column(
                        children=[
                            Text(text="### How Can I Help You at Keystone International School?"),
                            Text(
                                text=(
                                    "I'm **Keystone International School's** official concierge for **Parents, Students & Educators**. "
                                    "I searched our Knowledge Repository and `keystoneeducation.in`, and didn't find an exact public page for that query.\n\n"
                                    f"Explore our programs below or message our Admissions Office directly on **{kb.contacts['admissions_phone']}** / WhatsApp **{kb.contacts['whatsapp_phone']}**."
                                )
                            ),
                            Divider(),
                            Row(
                                justify="start",
                                children=[
                                    Button(
                                        variant="primary",
                                        child=Text(text="Explore Keystone Overview"),
                                        action=Action(event=ActionEvent(name="show_home", context={})),
                                    ),
                                    Button(
                                        variant="default",
                                        child=Text(text=f"Web WhatsApp ({kb.contacts['whatsapp_phone']}) ↗"),
                                        action=_open_url_action(kb.contacts["whatsapp_url"]),
                                    ),
                                    Button(
                                        variant="borderless",
                                        child=Text(text="Visit keystoneeducation.in ↗"),
                                        action=_open_url_action(kb.contacts["website"]),
                                    ),
                                ],
                            ),
                        ]
                    )
                )
            ]
        )

    for item in hits[:6]:
        cards.append(
            Card(
                child=Column(
                    children=[
                        Text(text=f"🟢 {item['badge']}", variant="caption"),
                        Text(text=f"#### {item['title']}"),
                        Text(text=item["body"], variant="caption"),
                        Divider(),
                        Row(
                            justify="start",
                            children=[
                                Button(
                                    variant="borderless",
                                    child=Text(text="Read on keystoneeducation.in ↗"),
                                    action=_open_url_action(item["url"]),
                                ),
                            ],
                        ),
                    ]
                )
            )
        )

    cards.append(
        Row(
            justify="start",
            children=[
                Button(
                    variant="primary",
                    child=Text(text="Book a Keystone Experience"),
                    action=Action(event=ActionEvent(name="start_enquiry", context={"message": query})),
                ),
                Button(
                    variant="default",
                    child=Text(text=f"Web WhatsApp ({kb.contacts['whatsapp_phone']}) ↗"),
                    action=_open_url_action(kb.contacts["whatsapp_url"]),
                ),
            ],
        )
    )
    return Column(children=cards)


@macro
def DirectQuestionCard(
    question: str,
    title: str,
    direct_answer: str,
    verified_badge: str = "Keystone International School · Verified Knowledge Repo",
    photo_key: str = "campus_aerial",
) -> Card:
    """Clean full-width Q&A card with dignified portrait headers for leaders or cinematic photos for topics."""
    wa_text = f"Hello Keystone International School Admissions Team, I have a question: {question}"
    wa_url = f"https://web.whatsapp.com/send?phone={kb.contacts['whatsapp_digits']}&text={quote(wa_text)}"
    img_url = OFFICIAL_IMAGES.get(photo_key, OFFICIAL_IMAGES["campus_aerial"])
    is_portrait = photo_key.startswith("portrait_")
    is_sport = photo_key.startswith("sport_")

    action_buttons: list = [
        Button(
            variant="default",
            child=Text(text=f"Ask on Web WhatsApp ({kb.contacts['whatsapp_phone']}) ↗"),
            action=_open_url_action(wa_url),
        ),
        Button(
            variant="primary",
            child=Text(text="Book a Keystone Experience"),
            action=Action(event=ActionEvent(name="start_enquiry", context={"message": question})),
        ),
    ]
    if is_portrait:
        action_buttons.append(
            Button(
                variant="borderless",
                child=Text(text="View Full Org Chart"),
                action=Action(event=ActionEvent(name="show_leadership", context={})),
            )
        )
    elif is_sport:
        action_buttons.append(
            Button(
                variant="borderless",
                child=Text(text="Both Sports Academies"),
                action=Action(event=ActionEvent(name="show_sports", context={})),
            )
        )
    else:
        action_buttons.append(
            Button(
                variant="borderless",
                child=Text(text="Visit keystoneeducation.in ↗"),
                action=_open_url_action(kb.contacts["website"]),
            )
        )

    if is_portrait:
        children: list = [
            Row(
                align="center",
                children=[
                    Image(url=img_url, description=title, variant="avatar", fit="cover"),
                    Column(
                        children=[
                            Text(text=f"### {title}"),
                            Text(text=f"🟢 {verified_badge}", variant="caption"),
                        ]
                    ),
                ],
            ),
            Divider(),
            Text(text=direct_answer),
            Divider(),
            Row(justify="start", children=action_buttons),
        ]
    else:
        children = [
            Text(text=f"### {title}"),
            Text(text=f"🟢 {verified_badge}", variant="caption"),
            Image(url=img_url, description=title, variant="largeFeature", fit="cover"),
            Text(text=direct_answer),
            Divider(),
            Row(justify="start", children=action_buttons),
        ]
    return Card(child=Column(children=children))


@macro
def OutOfScopeGuardrailCard(reason: str = "off_topic") -> Card:
    """Strict guardrail card politely declining off-topic, competitor-school, or prompt-injection requests."""
    if reason == "competitor":
        heading = "### Exclusively for Keystone International School, Hyderabad"
        body = (
            "Thank you for reaching out! As **Keystone International School's** official concierge, "
            "we only share verified details about **our own K–12 learning stages, Idea Loom PBL, Cambridge & IBDP curricula, "
            "IGBC Platinum green campus, leadership, sports academies, and admissions** — we do not comment on or compare other schools.\n\n"
            "We would be delighted to help you explore **Keystone International School, Hyderabad** below!"
        )
    else:
        heading = "### Here Exclusively for Keystone International School, Hyderabad"
        body = (
            "I am **Keystone International School's** dedicated school concierge, so I can only answer verified questions about **our school** — "
            "including **About Keystone, Idea Loom PBL, Keystone Venture Lab (AIC–ISB), Becoming SEL, Bibliothon, "
            "Early Years (Reggio Atelier), Cambridge IGCSE / AS & A Levels, IBDP, KIPP, IGBC Platinum Campus, "
            "Basketball & Football Academies, Founders & Leadership, Careers, and Admissions**.\n\n"
            "Please ask anything about **Keystone International School**, or tap a button below to explore!"
        )

    return Card(
        child=Column(
            children=[
                Text(text=heading),
                Text(text="🟢 Keystone International School, Hyderabad · Official School Concierge", variant="caption"),
                Divider(),
                Text(text=body),
                Divider(),
                Row(
                    justify="start",
                    children=[
                        Button(
                            variant="primary",
                            child=Text(text="Explore Keystone Overview"),
                            action=Action(event=ActionEvent(name="show_home", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text="Meet Founders & Leadership"),
                            action=Action(event=ActionEvent(name="show_leadership", context={})),
                        ),
                        Button(
                            variant="default",
                            child=Text(text=f"Web WhatsApp ({kb.contacts['whatsapp_phone']}) ↗"),
                            action=_open_url_action(kb.contacts["whatsapp_url"]),
                        ),
                    ],
                ),
            ]
        )
    )


ALL_MACROS = [
    WelcomeOverviewGrid,
    AboutKeystoneCard,
    ProgramsOverviewGrid,
    ProgramDetailCard,
    CurriculumDetailCard,
    CurriculaGrid,
    IdeaLoomEdgeCard,
    CampusLifeGallery,
    SportsAcademiesCard,
    CampusVideosView,
    LeadershipDirectory,
    FaqDirectory,
    LatestNewsCard,
    AdmissionsEnquiryForm,
    EnquiryConfirmation,
    ContactAndHelplinesCard,
    TransportAndSafetyCard,
    CareersAndTeacherCard,
    SmartAnswerCard,
    DirectQuestionCard,
    OutOfScopeGuardrailCard,
]
