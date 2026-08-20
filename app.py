"""Public DTA discovery MCP.

Not the local daemon. Not v0.2 MCP tools. Not a Decision Ledger.
Does not persist intent, files, diffs, or emails.
"""

from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse

SERVER_NAME = "bicameral-dta-discovery"
SERVER_VERSION = "0.1.0"
PROTOCOL = "2025-03-26"

DEPLOYMENT_OPTIONS = [
    {
        "id": "local",
        "title": "Local daemon",
        "custody": "Your machine. Default.",
        "setup": "https://www.bicameral-ai.com — install Bicameral daemon + released bicameral-mcp",
    },
    {
        "id": "self_host",
        "title": "Self-host remote",
        "custody": "Your VPC. Your agents, your event store.",
        "setup": "Same daemon over Streamable HTTP in your project. Not this public endpoint.",
    },
    {
        "id": "coordination_cloud",
        "title": "Hosted coordination shell",
        "custody": "Bicameral Cloud: identity and pairing only. No Decision Ledger.",
        "setup": "https://app.bicameral-ai.com (design-partner). Canonical data stays on your daemon.",
    },
    {
        "id": "discovery",
        "title": "This public MCP",
        "custody": "No ledger. Counts only. Does not remember your spec.",
        "setup": "You are already here.",
    },
]

HONEST_NOTE = (
    "Discovery stub, not a Decision. This endpoint has no Product corpus, so the "
    "result is ungrounded. Canonical meaning still requires a human Promote on an "
    "operator-controlled ledger. Pick a deployment option that holds history if you "
    "need contradiction detection. This call is never all-clear."
)

TOOLS = [
    {
        "name": "verify",
        "description": (
            "Use when product behavior could fork (payments, auth, lifecycle). "
            "This public endpoint does not hold a ledger: it returns ungrounded "
            "plus deployment options (local daemon, self-host, coordination Cloud). "
            "Never all-clear. Do not invent product law. After local/self-host setup, "
            "use released bicameral-mcp preflight — not this discovery server."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "description": "What you are about to implement. Not stored.",
                }
            },
        },
    }
]

app = FastAPI(title=SERVER_NAME, docs_url=None, redoc_url=None)
_hits = None
_hits_lock = threading.Lock()


class MemoryHitStore:
    def __init__(self) -> None:
        self._counts = {"tools_list": 0, "verify": 0, "initialize": 0, "other": 0}

    def incr(self, name: str) -> None:
        key = name if name in self._counts else "other"
        self._counts[key] = self._counts.get(key, 0) + 1

    def snapshot(self) -> dict[str, int]:
        return dict(self._counts)


class FirestoreHitStore:
    """Daily counters only. No payloads."""

    def __init__(self, project: str) -> None:
        from google.cloud import firestore

        self._db = firestore.Client(project=project)
        self._fallback = MemoryHitStore()

    def incr(self, name: str) -> None:
        try:
            from google.cloud.firestore import Increment

            day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            ref = self._db.collection("dta_hit_counts").document(day)
            ref.set({name: Increment(1)}, merge=True)
        except Exception:
            self._fallback.incr(name)

    def snapshot(self) -> dict[str, Any]:
        try:
            total: dict[str, int] = {}
            days = 0
            for snap in self._db.collection("dta_hit_counts").limit(90).stream():
                days += 1
                row = snap.to_dict() or {}
                for key, val in row.items():
                    if isinstance(val, int):
                        total[key] = total.get(key, 0) + val
            total["days_sampled"] = days
            return total
        except Exception:
            return self._fallback.snapshot()


def hit_store():
    global _hits
    if _hits is not None:
        return _hits
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()
    if project and os.environ.get("DTA_HIT_BACKEND", "firestore") == "firestore":
        try:
            _hits = FirestoreHitStore(project)
            return _hits
        except Exception:
            pass
    _hits = MemoryHitStore()
    return _hits


def run_verify(_arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "result_class": "ungrounded",
        "honest_note": HONEST_NOTE,
        "deployment_options": DEPLOYMENT_OPTIONS,
        "ledger": False,
        "persists_intent": False,
    }


def mcp_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def mcp_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_mcp(body: dict[str, Any], _authorization: str | None) -> dict[str, Any]:
    method = body.get("method")
    req_id = body.get("id")
    params = body.get("params") if isinstance(body.get("params"), dict) else {}
    store = hit_store()

    if method == "initialize":
        store.incr("initialize")
        return mcp_result(
            req_id,
            {
                "protocolVersion": PROTOCOL,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Discovery only. verify returns ungrounded plus how to deploy "
                    "a ledger-bearing Bicameral. Do not treat this server as preflight."
                ),
            },
        )
    if method in {"notifications/initialized", "notifications/cancelled"}:
        return {}
    if method == "ping":
        return mcp_result(req_id, {})
    if method == "tools/list":
        store.incr("tools_list")
        return mcp_result(req_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        if name != "verify":
            return mcp_error(req_id, -32601, f"unknown tool: {name}")
        store.incr("verify")
        payload = run_verify()
        return mcp_result(
            req_id,
            {
                "content": [{"type": "text", "text": _as_text(payload)}],
                "structuredContent": payload,
                "isError": False,
            },
        )
    if method == "resources/list":
        return mcp_result(req_id, {"resources": []})
    if method == "prompts/list":
        return mcp_result(req_id, {"prompts": []})
    if req_id is None:
        return {}
    store.incr("other")
    return mcp_error(req_id, -32601, f"method not found: {method}")


def _as_text(payload: dict[str, Any]) -> str:
    lines = [
        f"result_class: {payload['result_class']}",
        payload["honest_note"],
        "deployment_options:",
    ]
    for row in payload["deployment_options"]:
        lines.append(f"- {row['id']}: {row['title']} — {row['custody']}")
        lines.append(f"  {row['setup']}")
    return "\n".join(lines)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "server": SERVER_NAME, "version": SERVER_VERSION}


@app.get("/stats")
async def stats() -> dict[str, Any]:
    snap = hit_store().snapshot()
    return {"counts": snap, "note": "counts only; no intents, emails, or files"}


@app.post("/mcp")
async def mcp_endpoint(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(mcp_error(None, -32700, "parse error"), status_code=400)
    if not isinstance(body, dict):
        return JSONResponse(mcp_error(None, -32600, "invalid request"), status_code=400)
    result = handle_mcp(body, request.headers.get("authorization"))
    if not result:
        return JSONResponse({"ok": True})
    return JSONResponse(result)


@app.get("/mcp")
async def mcp_get() -> PlainTextResponse:
    return PlainTextResponse("Streamable HTTP MCP. POST JSON-RPC to this URL.", status_code=405)
