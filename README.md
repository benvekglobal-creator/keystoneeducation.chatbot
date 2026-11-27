# Keystone International School, Hyderabad — Knowledge Repository & A2UI 1.0 Chatbot

An interactive AI Admissions & Parent Concierge and structured **Knowledge Repository** for **[Keystone International School, Hyderabad](https://www.keystoneeducation.in/about)** — architected on **A2UI 1.0 + `@macro` Components + MCP-over-HTTP + React + Three.js**.

## Key Components

1. **Structured Knowledge Repository (`knowledge_repo/`)**:
   - 7 curated, verified Markdown knowledge modules extracted directly from `keystoneeducation.in` (About & Philosophy, K–12 Learning Stages & Cambridge/IBDP Curricula, Idea Loom & AIC–ISB Venture Lab, IGBC Platinum Green Campus & Labs, FIBA Basketball & FIFA Football Academies, Founders/Leadership/Experts/Alumni/Testimonials, and Admissions/FAQs/Careers/Contacts)
   - Unified machine-readable JSON snapshot (`knowledge_repo/keystone_knowledge_base.json` synced to `server/data/keystone_snapshot.json`) with daily 5:00 AM IST live blog-feed sync (`POST /api/sync`).
2. **A2UI 1.0 Server-Side `@macro` Components (`server/macros.py`)**:
   - Uses `a2ui-agent-sdk` (`BasicCatalog("1.0")`, `@macro`, `MacroExpander`, `A2uiRequestProcessor`) compiling 21 high-level school macros (`WelcomeOverviewGrid`, `AboutKeystoneCard`, `ProgramsOverviewGrid`, `ProgramDetailCard`, `CurriculumDetailCard`, `CurriculaGrid`, `IdeaLoomEdgeCard`, `CampusLifeGallery`, `SportsAcademiesCard`, `CampusVideosView`, `LeadershipDirectory`, `FaqDirectory`, `LatestNewsCard`, `AdmissionsEnquiryForm`, `EnquiryConfirmation`, `ContactAndHelplinesCard`, `TransportAndSafetyCard`, `CareersAndTeacherCard`, `SmartAnswerCard`, `DirectQuestionCard`, `OutOfScopeGuardrailCard`) into native A2UI v1.0 wire surfaces.
3. **Bespoke React A2UI 1.0 Client (`client/`)**:
   - Styled in Keystone International School's official palette (`#9d0a28` Deep Crimson, `#39641d` IGBC Eco-Green, `#ea6020` Idea Loom Amber) with an interactive Three.js 3D WebGL backdrop, GSAP 3D card tilt & parallax, interactive hierarchical Leadership Org Chart with verified portraits, click-to-play YouTube parent testimonials, and in-chat *"Book My Keystone Experience"* admissions enquiry form.
4. **MCP-over-HTTP Endpoint (`POST /mcp`) & REST Knowledge Endpoint (`GET /api/knowledge-repo`)**:
   - Exposes Keystone FAQs, K–12 Programs, Idea Loom, Sports Academies, Admissions Enquiry & Contacts over JSON-RPC 2.0 (`tools/list`, `tools/call`).

## Quick Start

```powershell
# Run the full app (FastAPI backend + built React A2UI client) on http://127.0.0.1:8080
.\start.ps1
```

Or run manually:

```powershell
cd server
.\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8080
```

Then open **http://127.0.0.1:8080**.
