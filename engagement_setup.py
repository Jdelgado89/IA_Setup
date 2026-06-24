#!/usr/bin/env python3
"""
MCP server for initializing EIT pentest engagement directories.

Exposes two tools:
  - check_engagement: reports whether a directory is fully initialized
  - init_engagement:  creates the standard folder structure, .mcp.json,
                      findings.md, and tooling/.env from ~/.config/eit/api_keys.env
"""

import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("engagement-setup")

API_KEYS_FILE = Path.home() / ".config" / "eit" / "api_keys.env"

PENTEST_NOTES_PYTHON = "/home/raskul/mcp-servers/.venv/bin/python"
PENTEST_NOTES_SCRIPT = "/home/raskul/mcp-servers/pentest_notes.py"

ENGAGEMENT_DIRS = [
    "docs",
    "evidence/External",
    "evidence/External_RedTeam_Evidence",
    "evidence/Finger_Scans",
    "evidence/Red_Team_Output",
    "evidence/scans",
    "evidence/Screenshots",
    "findings/External_RedTeam_Findings",
    "findings/Observations",
    "loot/External_RedTeam_Loot",
    "loot/tokens",
    "memory",
    "notes/checklists",
    "notes/External_RedTeam_OPORD",
    "notes/opord",
    "notes/templates",
    "recon/External_RedTeam_CredLeak",
    "recon/External_RedTeam_Findings",
    "recon/External_RedTeam_OSINT",
    "recon/External_RedTeam_Phishing",
    "recon/Red_Team",
    "recon/specs",
    "redteam/External_RedTeam_Timeline",
    "reports",
    "scope",
    "tooling",
]

CHECKS = [
    "findings.md",
    ".mcp.json",
    "tooling/.env",
    "evidence",
    "findings",
    "recon",
    "loot",
    "notes",
    "reports",
    "scope",
]


def _read_api_keys() -> str:
    """Read api_keys.env, stripping the comment header line."""
    if not API_KEYS_FILE.exists():
        return "# API keys file not found — add keys to ~/.config/eit/api_keys.env\n"
    return API_KEYS_FILE.read_text()


def _make_env_content(client_name: str) -> str:
    lines = _read_api_keys().splitlines()
    # Replace the first comment line with a client-specific one
    out = [f"# {client_name} Engagement — API Keys & Credentials"]
    out.append("# DO NOT COMMIT — NDA Protected")
    for line in lines:
        if line.startswith("#"):
            continue
        out.append(line)
    return "\n".join(out) + "\n"


def _make_mcp_json(engagement_dir: str) -> str:
    return f"""\
{{
  "mcpServers": {{
    "pentest-notes": {{
      "type": "stdio",
      "command": "{PENTEST_NOTES_PYTHON}",
      "args": ["{PENTEST_NOTES_SCRIPT}"],
      "env": {{
        "ENGAGEMENT_DIR": "{engagement_dir}"
      }}
    }}
  }}
}}
"""


@mcp.tool()
def check_engagement(engagement_dir: str = "") -> str:
    """
    Check whether a directory is initialized as an EIT engagement.
    Reports the status of each expected component.

    Args:
        engagement_dir: Absolute path to check. Defaults to current working directory.
    """
    base = Path(engagement_dir) if engagement_dir else Path.cwd()
    results = []
    for item in CHECKS:
        path = base / item
        ok = path.exists()
        results.append(f"{'✔' if ok else '✗'}  {item}")

    all_ok = all((base / item).exists() for item in CHECKS)
    status = "Initialized" if all_ok else "Not initialized"
    return f"{base}\nStatus: {status}\n\n" + "\n".join(results)


@mcp.tool()
def init_engagement(client_name: str, engagement_dir: str = "") -> str:
    """
    Initialize a new EIT pentest engagement directory with the standard folder
    structure, pentest-notes .mcp.json, findings.md, and tooling/.env populated
    from ~/.config/eit/api_keys.env.

    Args:
        client_name:    Name of the client/engagement (e.g. "Patlytics").
        engagement_dir: Absolute path for the engagement. Defaults to
                        ~/work/Emagine_IT/<client_name>.
    """
    if not engagement_dir:
        engagement_dir = str(Path.home() / "work" / "Emagine_IT" / client_name)

    base = Path(engagement_dir)
    base.mkdir(parents=True, exist_ok=True)

    created = []

    for d in ENGAGEMENT_DIRS:
        target = base / d
        if not target.exists():
            target.mkdir(parents=True, exist_ok=True)
            created.append(f"  mkdir  {d}/")

    mcp_json_path = base / ".mcp.json"
    if not mcp_json_path.exists():
        mcp_json_path.write_text(_make_mcp_json(str(base)))
        created.append("  create .mcp.json")

    findings_path = base / "findings.md"
    if not findings_path.exists():
        findings_path.write_text(f"# {client_name} — Findings\n\n")
        created.append("  create findings.md")

    env_path = base / "tooling" / ".env"
    if not env_path.exists():
        env_path.write_text(_make_env_content(client_name))
        created.append("  create tooling/.env")

    if not created:
        return f"'{client_name}' at {base} was already fully initialized — nothing to do."

    summary = "\n".join(created)
    return f"Engagement '{client_name}' initialized at {base}:\n{summary}"


if __name__ == "__main__":
    mcp.run()
