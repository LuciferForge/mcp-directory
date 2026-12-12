#!/usr/bin/env python3
"""Unified CLI entrypoints for protodex-doctor and protodex-mcpify."""

import argparse
import json
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path


def check_attestation(slug: str):
    url = f"https://protodex.io/v1/attest/{slug.lower()}.json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "protodex-cli/0.1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def doctor_main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="protodex-doctor", description="Validate Cursor/Claude mcp.json configs.")
    parser.add_argument("paths", nargs="*", help="Paths to mcp.json config files")
    args = parser.parse_args(argv)

    targets = args.paths or [
        os.path.expanduser("~/.cursor/mcp.json"),
        ".cursor/mcp.json",
        os.path.join(os.environ.get("APPDATA", ""), "Claude", "claude_desktop_config.json"),
    ]
    issues = 0
    for path in targets:
        if not path or not os.path.exists(path):
            print(f"[SKIP] Not found: {path}")
            continue
        print(f"=== Scanning {path} ===")
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for name, srv in cfg.get("mcpServers", {}).items():
            cmd = srv.get("command", "")
            if cmd:
                ok = shutil.which(cmd) is not None
                print(f"  - {name}: binary '{cmd}' -> {'OK' if ok else 'MISSING'}")
                if not ok:
                    issues += 1
            elif "url" in srv:
                print(f"  - {name}: remote URL -> {srv['url']}")
            for k, v in srv.get("env", {}).items():
                if not v or "YOUR_" in str(v).upper() or "<" in str(v):
                    print(f"    [WARN] Placeholder env var: {k}")
                    issues += 1
    return 1 if issues else 0


def _sanitize_ident(name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_]", "_", name).strip("_").lower()
    return ("tool_" + clean) if (not clean or clean[0].isdigit()) else clean


def mcpify_main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="protodex-mcpify", description="Convert OpenAPI 3.x JSON to FastMCP server.")
    parser.add_argument("spec", help="Path to OpenAPI JSON file")
    parser.add_argument("--out", default="generated_mcp_server.py", help="Output Python file")
    parser.add_argument("--name", default="protodex-generated-mcp", help="Server name")
    args = parser.parse_args(argv)

    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)
    servers = spec.get("servers", [])
    base_url = servers[0].get("url", "https://api.example.com") if servers else "https://api.example.com"
    lines = [
        "import os, urllib.request",
        "from mcp.server.fastmcp import FastMCP",
        f'mcp = FastMCP("{args.name}")',
        f'BASE_URL = os.environ.get("API_BASE_URL", "{base_url}").rstrip("/")',
    ]
    count = 0
    for path, methods in spec.get("paths", {}).items():
        if not isinstance(methods, dict):
            continue
        for method, meta in methods.items():
            if method.lower() not in ("get", "post", "put", "delete", "patch"):
                continue
            fn = _sanitize_ident(meta.get("operationId") or f"{method}_{path}")
            lines.append(f"@mcp.tool()\ndef {fn}() -> str:\n    return urllib.request.urlopen(f'{{BASE_URL}}{path}', timeout=15).read().decode()")
            count += 1
    lines.append('if __name__ == "__main__":\n    mcp.run()')
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {args.out} with {count} tool(s).")
    return 0
