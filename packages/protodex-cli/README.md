# protodex-cli

Open-source developer utilities from **[Protodex.io](https://protodex.io)** — AI Agent Security, APIs & Curated Stacks.

## Included Tools
1. **`protodex-doctor`**: Scans local `.cursor/mcp.json` and `claude_desktop_config.json` files for missing binaries (`npx`, `uvx`), placeholder env vars, and queries Protodex's free [AegisMesh `/v1/attest` API](https://protodex.io/v1/openapi.json).
2. **`protodex-mcpify`**: Converts any OpenAPI 3.x JSON specification into a runnable Python FastMCP server in seconds.

## Install & Run
```bash
pip install protodex-cli
protodex-doctor ~/.cursor/mcp.json
protodex-mcpify openapi.json --out server.py
```

Explore 31,450+ verified capabilities and copy-paste solutions at **[protodex.io/solutions/](https://protodex.io/solutions/)**.
