"""FastAPI + MCP-over-HTTP server for Keystone International School A2UI 1.0 Chatbot."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agent import ENQUIRIES, get_active_llm_info, get_macro_metadata, handle_turn
from keystone_data import (
    IS_VERCEL,
    IST,
    TINYFISH_FETCH_URL,
    TINYFISH_SEARCH_URL,
    is_tinyfish_configured,
    kb,
    next_5am_ist,
)

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("keystone.server")

CLIENT_DIST = Path(__file__).resolve().parent.parent / "client" / "dist"


async def _daily_5am_ist_sync_loop() -> None:
    """Background scheduler: refreshes Keystone website pages & blogs daily at 5:00 AM IST."""
    while True:
        now_ist = datetime.now(IST)
        target = next_5am_ist(now_ist)
        wait_seconds = max(10.0, (target - now_ist).total_seconds())
        logger.info(
            "Next scheduled keystoneeducation.in sync at %s (in %.1f hours)",
            target.strftime("%Y-%m-%d %I:%M %p IST"),
            wait_seconds / 3600.0,
        )
        try:
            await asyncio.sleep(wait_seconds)
            logger.info("Running scheduled 5:00 AM IST sync from keystoneeducation.in...")
            await kb.ensure_fresh(force=True)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.warning("Scheduled 5:00 AM sync encountered an error: %s", exc)
            await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    kb.load_snapshot_if_present()
    await kb.ensure_master_data_ready()
    if IS_VERCEL:
        yield
        return
    sync_task = asyncio.create_task(_daily_5am_ist_sync_loop())
    try:
        yield
    finally:
        sync_task.cancel()
        try:
            await sync_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Keystone International School A2UI 1.0 Admissions Concierge",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str | None = None
    action: dict[str, Any] | None = None


class McpRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int | str | None = 1
    method: str
    params: dict[str, Any] | None = None


MCP_TOOLS = [
    {
        "name": "search_keystone_faqs",
        "description": "Search official FAQs from keystoneeducation.in (Admissions, Idea Loom, Cambridge IGCSE, IBDP, AS & A Levels, Early Years, Campus, Sports) and return an A2UI v1.0 FaqDirectory surface.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Parent question or keyword"},
                "topic": {"type": "string", "description": "Optional topic filter (Admissions, Curricula, Idea Loom, Campus, Sports)"},
            },
        },
    },
    {
        "name": "get_keystone_programs",
        "description": "Return an A2UI v1.0 ProgramsGrid or ProgramDetailCard for Keystone's K-12 learning stages (Early Years KEYP, Primary KPYP, Middle KMYP, High School KIPP with Cambridge IGCSE, IBDP & AS/A Levels).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "stage": {"type": "string", "description": "Optional stage: early_years, primary, middle, kipp, ibdp, or cambridge"},
            },
        },
    },
    {
        "name": "get_keystone_idealoom",
        "description": "Return an A2UI v1.0 IdeaLoomEdgeCard detailing the Idea Loom Project Approach, Keystone Venture Lab (AIC-ISB), Becoming SEL & Bibliothon.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "focus": {"type": "string", "description": "Optional focus: idealoom, venture_lab, becoming, or bibliothon"},
            },
        },
    },
    {
        "name": "get_sports_academies",
        "description": "Return an A2UI v1.0 SportsAcademiesCard for Keystone Basketball Academy (FIBA indoor) & Keystone Football Academy (FIFA artificial turf).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sport": {"type": "string", "description": "Optional sport: basketball or football"},
            },
        },
    },
    {
        "name": "open_admissions_enquiry_form",
        "description": "Return an interactive A2UI v1.0 AdmissionsEnquiryForm surface to Book a Keystone Experience (Campus Tour) or submit an Admissions Enquiry.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "program": {"type": "string", "description": "Early Years (KEYP), Primary (KPYP), Middle (KMYP), KIPP (IGCSE / IBDP / A Levels)"},
                "message": {"type": "string", "description": "Optional parent note or question"},
            },
        },
    },
    {
        "name": "get_admissions_contacts",
        "description": "Return an A2UI v1.0 ContactAndHelplinesCard with Admissions Helpline (+91 73063 04444), WhatsApp (+91 73373 26439), emails, Financial District address, Google Maps, visit timings & required documents.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "protocol": "a2ui/1.0",
        "school": "Keystone International School, Hyderabad",
        "llm": get_active_llm_info(),
        "tinyfish": {
            "enabled": is_tinyfish_configured(),
            "search_api": TINYFISH_SEARCH_URL,
            "fetch_api": TINYFISH_FETCH_URL,
        },
        "sync": kb.stats(),
    }


@app.get("/api/status")
async def status():
    await kb.ensure_fresh()
    return {
        "ok": True,
        "protocol": "a2ui/1.0",
        "catalog_id": "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json",
        "school": "Keystone International School, Hyderabad",
        "llm": get_active_llm_info(),
        "tinyfish": {
            "enabled": is_tinyfish_configured(),
            "search_api": TINYFISH_SEARCH_URL,
            "fetch_api": TINYFISH_FETCH_URL,
        },
        "sync": kb.stats(),
        "contacts": kb.contacts,
        "macros": get_macro_metadata(),
        "mcp_tools": MCP_TOOLS,
        "enquiries_count": len(ENQUIRIES),
    }


@app.api_route("/api/sync", methods=["GET", "POST"])
async def sync_website():
    stats = await kb.ensure_fresh(force=True)
    return {"ok": True, "sync": stats}


@app.get("/api/knowledge-repo")
async def knowledge_repo_summary():
    """Expose structured Knowledge Repository metadata & searchable sections."""
    return {
        "ok": True,
        "school": "Keystone International School, Hyderabad",
        "website": "https://www.keystoneeducation.in/",
        "stats": kb.stats(),
        "programs": [p["short_name"] for p in kb.programs],
        "curricula": [c["short_name"] for c in kb.curricula],
        "leadership_count": len(kb.leadership),
        "experts_count": len(kb.experts),
        "faqs_count": len(kb.faqs),
        "blogs_count": len(kb.news_posts),
    }


@app.get("/api/enquiries")
async def list_enquiries():
    return {"enquiries": ENQUIRIES}


@app.post("/api/chat")
async def chat(
    req: ChatRequest,
    x_gemini_api_key: str | None = Header(default=None),
    x_tinyfish_api_key: str | None = Header(default=None),
    x_groq_api_key: str | None = Header(default=None),
):
    action_payload = req.action
    if action_payload and "action" in action_payload and isinstance(action_payload["action"], dict):
        action_payload = action_payload["action"]

    return await handle_turn(
        user_text=req.message,
        action=action_payload,
        gemini_api_key=x_gemini_api_key,
        tinyfish_api_key=x_tinyfish_api_key,
        groq_api_key=x_groq_api_key,
    )


@app.get("/mcp/tools")
async def list_mcp_tools():
    return {"protocol": "mcp+a2ui/1.0", "tools": MCP_TOOLS}


@app.post("/mcp")
async def mcp_jsonrpc(req: McpRequest):
    """MCP JSON-RPC 2.0 endpoint serving A2UI v1.0 surfaces over MCP."""
    await kb.ensure_fresh()
    if req.method == "tools/list":
        return {"jsonrpc": "2.0", "id": req.id, "result": {"tools": MCP_TOOLS}}

    if req.method == "tools/call":
        params = req.params or {}
        tool_name = params.get("name", "")
        args = params.get("arguments") or {}

        if tool_name == "search_keystone_faqs":
            res = await handle_turn(
                action={"name": "show_faqs", "context": {"query": args.get("query", ""), "topic": args.get("topic", "")}}
            )
        elif tool_name == "get_keystone_programs":
            if args.get("stage"):
                res = await handle_turn(action={"name": "select_program", "context": {"stage": args["stage"]}})
            else:
                res = await handle_turn(action={"name": "show_programs", "context": {}})
        elif tool_name == "get_keystone_idealoom":
            res = await handle_turn(action={"name": "show_idealoom", "context": {"focus": args.get("focus", "")}})
        elif tool_name == "get_sports_academies":
            res = await handle_turn(action={"name": "show_sports", "context": {"sport": args.get("sport", "")}})
        elif tool_name == "open_admissions_enquiry_form":
            res = await handle_turn(
                action={
                    "name": "start_enquiry",
                    "context": {
                        "program": args.get("program", "KIPP (Grades 9–12 · IGCSE / IBDP / A Levels)"),
                        "message": args.get("message", ""),
                    },
                }
            )
        elif tool_name == "get_admissions_contacts":
            res = await handle_turn(action={"name": "show_contacts", "context": {}})
        else:
            return {
                "jsonrpc": "2.0",
                "id": req.id,
                "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
            }

        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "content": [
                    {"type": "text", "text": res["reply_text"]},
                    {
                        "type": "resource",
                        "resource": {
                            "uri": f"a2ui://surface/{res['surface_id']}",
                            "mimeType": "application/json+a2ui",
                            "text": res["a2ui_messages"],
                        },
                    },
                ],
                "_meta": {"a2uiVersion": "1.0", "expressSource": res["express_source"]},
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req.id,
        "error": {"code": -32601, "message": f"Unsupported method: {req.method}"},
    }


if CLIENT_DIST.exists():
    if (CLIENT_DIST / "assets").exists():
        app.mount("/assets", StaticFiles(directory=CLIENT_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        target = CLIENT_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(target)
        return FileResponse(CLIENT_DIST / "index.html")
