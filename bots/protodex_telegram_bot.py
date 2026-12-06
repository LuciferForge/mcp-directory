#!/usr/bin/env python3
"""
Protodex Telegram AI Bot (Guest Mode, Bot-to-Bot, Security Scanner & Stack Router)
==================================================================================
Zero-dependency Python 3 bot powered by Protodex.io's edge APIs (/v1/attest,
/v1/router/recommend.json, /v1/attest/index.json).

Features:
- Guest Mode ready: responds when @mentioned in ANY private or group chat
- Bot-to-Bot ready: answers structured queries from other Telegram AI bots
- `scan <owner/repo | slug | snippet>`: Live AegisMesh pre-flight security verdict
- `stack <fullstack | scraping | quant | devops>`: Zero-bloat Cursor/Claude configs
- `route <intent>` / `find <query>`: Searches attested capabilities & intent router
- `store` / `api`: Links to Protodex Storefront & machine-readable OpenAPI endpoints
"""

import html
import json
import os
import re
import time
import urllib.error
import urllib.request

PROTODEX_BASE = "https://protodex.io"
SAFE_SLUG_RE = re.compile(r"^[a-z0-9_.-]+$")
URL_REPO_RE = re.compile(r"github\.com/([a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)", re.I)

_CACHE = {}
CACHE_TTL_SEC = 300

STACKS = {
    "fullstack": (
        "<b>01 · Full-Stack Dev Stack</b> (4 scoped tools)\n"
        "<pre>{\n"
        '  "mcpServers": {\n'
        '    "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "."]},\n'
        '    "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]},\n'
        '    "postgres": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-postgres", "&lt;POSTGRES_URL&gt;"]},\n'
        '    "sequential-thinking": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]}\n'
        "  }\n"
        "}</pre>\n"
        "Full 4-Stack Pack + .cursor/rules + validator: https://manja8.gumroad.com/l/hqdwb"
    ),
    "scraping": (
        "<b>02 · Autonomous Scraping &amp; Research Stack</b>\n"
        "<pre>{\n"
        '  "mcpServers": {\n'
        '    "exa": {"command": "npx", "args": ["-y", "exa-mcp-server"]},\n'
        '    "firecrawl": {"command": "npx", "args": ["-y", "firecrawl-mcp"]},\n'
        '    "browserbase": {"command": "npx", "args": ["-y", "@browserbasehq/mcp-server-browserbase"]},\n'
        '    "fetch": {"command": "uvx", "args": ["mcp-server-fetch"]}\n'
        "  }\n"
        "}</pre>\n"
        "Full Stack Pack ($19): https://manja8.gumroad.com/l/hqdwb"
    ),
    "quant": (
        "<b>03 · Polymarket &amp; Quant Research Stack</b>\n"
        "<pre>{\n"
        '  "mcpServers": {\n'
        '    "sqlite": {"command": "uvx", "args": ["mcp-server-sqlite", "--db-path", "./market_data.db"]},\n'
        '    "fetch": {"command": "uvx", "args": ["mcp-server-fetch"]},\n'
        '    "memory": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-memory"]}\n'
        "  }\n"
        "}</pre>\n"
        "Polymarket Strategies Bundle ($39): https://manja8.gumroad.com/l/ntdiq"
    ),
    "devops": (
        "<b>04 · DevOps &amp; Cloud Automation Stack</b>\n"
        "<pre>{\n"
        '  "mcpServers": {\n'
        '    "git": {"command": "uvx", "args": ["mcp-server-git", "--repository", "."]},\n'
        '    "docker": {"command": "uvx", "args": ["mcp-server-docker"]},\n'
        '    "cloudflare": {"command": "npx", "args": ["-y", "@cloudflare/mcp-server-cloudflare"]}\n'
        "  }\n"
        "}</pre>\n"
        "Full Stack Pack ($19): https://manja8.gumroad.com/l/hqdwb"
    ),
}


def load_bot_token() -> str:
    env_token = os.environ.get("PROTODEX_TELEGRAM_TOKEN", "").strip()
    if env_token:
        return env_token
    env_path = r"C:\Users\ManjunathG\Documents\Clawd\.env"
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.strip().startswith("PROTODEX_TELEGRAM_TOKEN"):
                    sep = ":" if ":" in line and "=" not in line else "="
                    return line.split(sep, 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("Set PROTODEX_TELEGRAM_TOKEN in environment or .env")


def fetch_json(url: str, timeout: int = 8):
    now = time.time()
    cached = _CACHE.get(url)
    if cached and (now - cached[0]) < CACHE_TTL_SEC:
        return cached[1]
    req = urllib.request.Request(url, headers={"User-Agent": "Protodex-Telegram-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    _CACHE[url] = (now, data)
    return data


def normalize_slug(raw: str) -> str:
    text = (raw or "").strip()
    m = URL_REPO_RE.search(text)
    if m:
        text = m.group(1)
    text = text.rstrip("/").removesuffix(".git").replace("/", "-").lower()
    return text


def run_static_heuristic_scan(snippet: str) -> list[str]:
    flags = []
    if re.search(r"(?:curl|wget)[^\n]*\|\s*(?:ba)?sh", snippet, re.I):
        flags.append("CRITICAL: Remote pipe-to-shell execution (curl|bash)")
    if re.search(r"(?:\.ssh|id_rsa|aws_secret|process\.env|private_key)", snippet, re.I):
        flags.append("HIGH: Sensitive credential or .env / SSH key reference")
    if re.search(r"[\u200B-\u200F\u202A-\u202E]", snippet):
        flags.append("CRITICAL: Hidden bidirectional / zero-width Unicode characters")
    return flags


def handle_scan(arg: str, fetcher=fetch_json) -> str:
    q = (arg or "").strip()[:1000]
    if not q:
        return (
            "Usage: <code>scan &lt;owner/repo | slug | snippet&gt;</code>\n"
            "Example: <code>scan firecrawl/firecrawl-mcp-server</code>"
        )

    slug = normalize_slug(q)
    if " " not in q and SAFE_SLUG_RE.match(slug):
        url = f"{PROTODEX_BASE}/v1/attest/{slug}.json"
        try:
            att = fetcher(url)
            band = html.escape(str(att.get("security_band", "unknown")).upper())
            score = att.get("trust_score", "?")
            repo = html.escape(str(att.get("repo", slug)))
            stars = att.get("stars", 0)
            note = html.escape(str(att.get("risk_note", "")))
            docs_url = html.escape(str(att.get("protodex_url", f"{PROTODEX_BASE}/servers/{slug}.html")))
            return (
                f"<b>AegisMesh Pre-Flight Verdict</b>\n"
                f"Repo: <code>{repo}</code> ({stars:,}★)\n"
                f"Status: <b>{band}</b> · Trust Score: <b>{score}/100</b>\n"
                + (f"Note: {note}\n" if note else "")
                + f"Report: {docs_url}\n"
                f"JSON: {url}"
            )
        except Exception:
            pass

    flags = run_static_heuristic_scan(q)
    if flags:
        bullets = "\n".join(f"• {html.escape(f)}" for f in flags)
        return (
            f"<b>[FAIL] Static Security Risks Detected</b>\n{bullets}\n\n"
            f"Full Auditor: {PROTODEX_BASE}/audit.html"
        )
    return (
        "<b>[PASS] No static pipe-to-shell, secret-exfil, or Unicode smuggling patterns found.</b>\n"
        f"Run deep repo audit: {PROTODEX_BASE}/#security"
    )


def handle_stack(arg: str) -> str:
    key = (arg or "").strip().lower()
    aliases = {
        "dev": "fullstack",
        "code": "fullstack",
        "scrape": "scraping",
        "search": "scraping",
        "polymarket": "quant",
        "trading": "quant",
        "cloud": "devops",
    }
    key = aliases.get(key, key)
    if key in STACKS:
        return STACKS[key]
    return (
        "<b>Curated Zero-Bloat Stacks</b>\n"
        "Pick one: <code>stack fullstack</code> · <code>stack scraping</code> · "
        "<code>stack quant</code> · <code>stack devops</code>\n\n"
        f"Browse all stacks: {PROTODEX_BASE}/#stacks"
    )


def handle_route(arg: str, fetcher=fetch_json) -> str:
    q = (arg or "").strip().lower()
    if not q:
        return (
            "Usage: <code>route &lt;capability&gt;</code>\n"
            "Examples: <code>route scraping</code>, <code>route browser</code>, <code>route postgres</code>"
        )
    try:
        router = fetcher(f"{PROTODEX_BASE}/v1/router/recommend.json")
        routes = router.get("routes", {})
        for k, val in routes.items():
            if q in k.lower() or any(w in k.lower() for w in q.split()):
                srv = html.escape(str(val.get("recommended_server", val.get("dataset_overview", ""))))
                att = html.escape(str(val.get("attestation", val.get("enterprise_registry", ""))))
                docs = html.escape(str(val.get("docs", val.get("commercial_bundle", ""))))
                return (
                    f"<b>Protodex Recommended Route ({html.escape(k)})</b>\n"
                    f"Tool: <code>{srv}</code>\n"
                    + (f"Attest: {att}\n" if att else "")
                    + (f"Docs: {docs}" if docs else "")
                )
    except Exception:
        pass

    try:
        idx = fetcher(f"{PROTODEX_BASE}/v1/attest/index.json")
        matches = [s for s in idx.get("servers", []) if q in s.get("repo", "").lower()][:3]
        if matches:
            lines = ["<b>Top Attested Matches:</b>"]
            for m in matches:
                lines.append(f"• <code>{html.escape(m['repo'])}</code> (score {m['trust_score']}/100)")
            lines.append(f"Directory: {PROTODEX_BASE}/directory.html")
            return "\n".join(lines)
    except Exception:
        pass

    return f"No exact route matched <code>{html.escape(q)}</code>. Search 31,450+ tools: {PROTODEX_BASE}/directory.html"


def process_query(text: str, bot_username: str = "", fetcher=fetch_json) -> str:
    clean = (text or "").strip()
    if bot_username:
        clean = re.sub(rf"@{re.escape(bot_username)}\b", "", clean, flags=re.I).strip()
    if clean.startswith("/"):
        clean = clean[1:]

    parts = clean.split(None, 1)
    cmd = parts[0].lower() if parts else "help"
    arg = parts[1] if len(parts) > 1 else ""

    if cmd in ("start", "help"):
        return (
            "<b>Protodex.io AI Agent Bot</b> (Guest Mode &amp; Bot-to-Bot Ready)\n\n"
            "• <code>scan &lt;owner/repo | snippet&gt;</code> — Pre-flight AegisMesh security check\n"
            "• <code>stack &lt;fullstack|scraping|quant|devops&gt;</code> — Verified Cursor/Claude config\n"
            "• <code>route &lt;intent&gt;</code> — Recommended verified tool &amp; endpoint\n"
            "• <code>store</code> / <code>api</code> — Kits ($15–$79) &amp; OpenAPI 3.1 endpoints\n\n"
            f"Platform: {PROTODEX_BASE} · Directory: {PROTODEX_BASE}/directory.html"
        )
    if cmd in ("scan", "attest", "check", "audit"):
        return handle_scan(arg, fetcher=fetcher)
    if cmd in ("stack", "stacks"):
        return handle_stack(arg)
    if cmd in ("route", "find", "search"):
        return handle_route(arg, fetcher=fetcher)
    if cmd in ("store", "api", "products"):
        return (
            "<b>Protodex Storefront &amp; Agent APIs</b>\n"
            f"• Storefront: {PROTODEX_BASE}/store.html\n"
            f"• OpenAPI 3.1: {PROTODEX_BASE}/v1/openapi.json\n"
            f"• Enterprise Allowlist (500): {PROTODEX_BASE}/v1/registry/enterprise-verified.json\n"
            f"• Agent Manifest: {PROTODEX_BASE}/llms.txt"
        )
    # Fallback: treat natural text as a route/find query or scan if URL
    if "github.com/" in clean.lower() or "curl " in clean.lower():
        return handle_scan(clean, fetcher=fetcher)
    return handle_route(clean, fetcher=fetcher)


def tg_api(token: str, method: str, payload: dict = None, timeout: int = 35):
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    token = load_bot_token()
    me = tg_api(token, "getMe").get("result", {})
    bot_username = me.get("username", "")
    print(f"[*] Protodex Telegram Bot online as @{bot_username} (Guest Mode & Bot-to-Bot ready)")

    offset = 0
    while True:
        try:
            updates = tg_api(token, "getUpdates", {"offset": offset, "timeout": 25}, timeout=35).get("result", [])
            for upd in updates:
                offset = upd["update_id"] + 1
                msg = upd.get("message")
                if not msg or not msg.get("text"):
                    continue
                chat_id = msg["chat"]["id"]
                msg_id = msg["message_id"]
                reply_html = process_query(msg["text"], bot_username=bot_username)
                payload = {
                    "chat_id": chat_id,
                    "text": reply_html,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                    "reply_parameters": {"message_id": msg_id},
                }
                try:
                    tg_api(token, "sendMessage", payload)
                except urllib.error.HTTPError:
                    payload.pop("reply_parameters", None)
                    tg_api(token, "sendMessage", payload)
        except KeyboardInterrupt:
            print("\n[*] Stopped.")
            break
        except Exception as e:
            print(f"[WARN] Poll error: {e}")
            time.sleep(3)


if __name__ == "__main__":
    main()
