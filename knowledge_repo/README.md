# Keystone International School, Hyderabad — Knowledge Repository

A structured, verified Knowledge Repository extracted from **[https://www.keystoneeducation.in](https://www.keystoneeducation.in/)** (including `/about`, Mission/Vision/Values, Learning Stages, Idea Loom Innovation, IGBC Platinum Campus, Sports Academies, Leadership & Community, Experts, Alumni, Admissions, FAQs, Careers, and Institutional Blogs) to ground the **Keystone International School A2UI 1.0 AI Concierge Chatbot**.

---

## Repository Index

| Artifact File | Scope & Chatbot Usefulness |
| :--- | :--- |
| [01_school_profile_and_philosophy.md](./01_school_profile_and_philosophy.md) | About Keystone, Founder & Director's Message (Srilakshmi Reddy), Vision, Mission, 5 Core Values, Keystone Model & Campus Culture (*Namaste*, *Step In Shoes Off*, *Goodall/Kalam/Miyawaki* sections) |
| [02_learning_stages_and_curricula.md](./02_learning_stages_and_curricula.md) | Complete K–12 Learning Stages — **KEYP** (Reggio Emilia / Keystone Atelier), **KPYP** (Grades 1–5), **KMYP** (Grades 6–8), **KIPP** (Grades 9–12: Cambridge **IGCSE**, **IBDP**, **Cambridge AS & A Levels**) & CBSE Transition Guide |
| [03_signature_programs_and_innovation.md](./03_signature_programs_and_innovation.md) | **IDEA LOOM** Project Approach, Student-Led Conferences (SLC), Kinesthium, **Keystone Venture Lab (AIC–ISB)**, **Becoming** (SEL built for teachers first), **Bibliothon** & Young Authors (BizLit Fest), Oracy, Makers Hive, Village Immersion, Earth Warriors |
| [04_campus_environment_and_facilities.md](./04_campus_environment_and_facilities.md) | **IGBC Platinum-Rated Green Urban Campus** (Financial District, Puppalaguda), sustainability systems (Solar, Rainwater Harvesting, Composting, Wastewater Treatment), Learning Studios, Science & Computer Labs, Online Library, Transport & Safety |
| [05_sports_academies.md](./05_sports_academies.md) | **Keystone Basketball Academy (KBA)** (15,000 sq. ft. AC FIBA maple court, Norman Isaac, P. S. Santosh) & **Keystone Football Academy (KFA)** (14,000 sq. ft. FIFA turf + synthetic track, Mr. Faisal Jabri) |
| [06_leadership_community_and_experts.md](./06_leadership_community_and_experts.md) | Founders, Executive & Academic Leadership Org Chart, Sports Leadership, 14+ Domain & Industry Experts (Kinesthium & Kretopia), Alumni University Placements, Parent Testimonials & Institutional Partners |
| [07_admissions_faqs_careers_and_contacts.md](./07_admissions_faqs_careers_and_contacts.md) | 7-Step Admissions Journey (*Steps to Becoming Keystonian*), Required Documents, Visit Timings (Mon–Sat 9 AM–4 PM), 15+ Official FAQs, Educator Careers, Contacts (+91 73063 04444 / WhatsApp +91 73373 26439) & Google Maps |
| [keystone_knowledge_base.json](./keystone_knowledge_base.json) | Unified, cleaned machine-readable JSON snapshot synced with `server/data/keystone_snapshot.json` for fast deterministic & LLM-grounded retrieval in the A2UI Chatbot |
| [images/IMAGE_CATALOG.md](./images/IMAGE_CATALOG.md) | Complete visual catalog of **74 downloaded official images** from `keystoneeducation.in` organized into 7 folders (`branding`, `accreditations_and_partners`, `campus`, `programs_and_innovation`, `pillars_and_badges`, `sports`, `leadership`) |
| [images/manifest.json](./images/manifest.json) | Machine-readable manifest mapping all 74 local image paths, categories, descriptions, file sizes, and original Wix CDN source URLs |

---

## How the Chatbot Uses This Knowledge Repo
1. **Deterministic Visual Cards & A2UI 1.0 Macros (`server/macros.py`)**: Directly serves verified Keystone programs, curricula, Idea Loom innovations, IGBC Platinum campus spaces, Basketball/Football academies, interactive Leadership Org Chart, FAQs, and Admissions Enquiry Form.
2. **Multi-Tier Full-Text Search (`server/keystone_data.py`)**: Searches across all FAQs, structured knowledge documents, crawled website pages, and institutional blogs (`keystone_snapshot.json`) with optional live refresh (`POST /api/sync`) and optional TinyFish domain-scoped search (`keystoneeducation.in`).
3. **Strict Grounded LLM Synthesis (`server/agent.py`)**: When `GROQ_API_KEY` or `GEMINI_API_KEY` is configured, answers are strictly grounded in this Knowledge Repo with zero-hallucination and school-scope guardrails.
