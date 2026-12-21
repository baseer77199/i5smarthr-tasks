# i5 SmartHR Task Sync (`i5smarthr-tasks`)

Portable Antigravity plugin that syncs tasks, live timers, work logs, code descriptions, and completion statuses between any Antigravity workspace and `https://hr.i5apps.tech` (`/myworkplace` & `/taskplannernew11`) for employee `IFT082`.

## What's Included

- **MCP Server (`hr`)**: Zero-dependency Python 3 stdio server (`${PLUGIN_ROOT}/mcp/server.py`) calling `/api/myworkplace/*` over HTTPS.
- **Skill (`i5smarthr-task-sync`)**: Guides starting tasks, tracking time, and hybrid auto-sync / confirm-on-ambiguity completion workflows.
- **Rule (`rules/AGENTS.md`)**: Guardrails preventing fabricated work hours, wrong task updates, or secret leakage.

## Prerequisites on Any Target Server

1. `python3` (Python 3.6+) installed and available in `PATH`.
2. Outbound HTTPS access to `https://hr.i5apps.tech` (with the `/api/myworkplace/*` backend deployed).
3. A permanent MCP token generated from `https://hr.i5apps.tech/myworkplace` (**MCP Token** button, recommended — unaffected by mobile app logins) or your `IFT082` `tb_users.m_token`.

## Install on Any Server (One Command)

```bash
agy plugin install https://github.com/baseer77199/i5smarthr-tasks
```

*(Alternative without GitHub access: extract `i5smarthr-tasks-v1.0.0.zip` and run `agy plugin install ./i5smarthr-tasks`.)*

## Post-Install Configuration

1. Open the **`i5smarthr-tasks`** plugin page in Antigravity Customizations / Plugins (`customization://i5smarthr-tasks`) or run `/plugin`.
2. Enter **`I5HR_API_TOKEN`** (your `IFT082` `tb_users.m_token`).
3. **Enable** the plugin (plugins declaring secret variables start disabled until configured).

Optional: override `I5HR_BASE_URL` if pointing to a staging server.
