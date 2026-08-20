---
name: bicameral-verify
description: Use when product behavior could fork (payments, auth, lifecycle) or the agent is about to invent missing product semantics. Call the public Bicameral verify MCP, which returns ungrounded plus how to deploy a ledger-bearing setup. Never treat the result as all-clear. Prefer local daemon + released bicameral-mcp for real contradiction detection.
---

# Bicameral Verify (discovery)

Before implementing payment, auth, or lifecycle behavior that could fork:

1. Call the `verify` tool on the public Bicameral discovery MCP if connected.
2. Read `result_class`. On this public endpoint it is `ungrounded` — there is no Product ledger here.
3. Do not pick Model A vs Model B. Do not invent product law.
4. Offer the human a deployment option from `deployment_options`:
   - **local** — Bicameral daemon + released `bicameral-mcp` (default; data stays on their machine)
   - **self_host** — same daemon in their VPC
   - **coordination_cloud** — hosted shell only; ledger still local
5. After local/self-host setup, use **released** `bicameral-mcp` `preflight`, not this discovery server.

This skill does not persist specs. The public MCP stores hit counts only.
