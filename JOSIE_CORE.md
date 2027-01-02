# JOSIE Core — Project Knowledge and Verified State
Updated: 2026-12-28 UTC

## Purpose
Jose's long-term project is a personal, portable and modular assistant: local inference where practical, authenticated tools for real execution, selective cloud assistance when authorized, and a durable record of decisions and verified work. AGI is an aspiration, not a capability established by these documents.

## Design lineage
- INTRA: owned physical devices, local Linux/Android runtime, and human control.
- SUPRA: digital connectors, models, tools and collaborative workflows.
- METRA: foundational vision and human values. The user associates PD=H and Delta with this vision.
- Resource tiers: Nano (local/lightweight), Flash (fast routine tasks), Pro (deeper reasoning), Ultra (multimodal synthesis). Choose based on actual measured task and available hardware; do not misrepresent conceptual tiers as deployed models.
- Historical Android Omni-Shell and Shizuku bridge designs are platform-specific. Terra runs Debian Linux; do not run Android-only commands on it.

## Operational principles
1. Understand the request and use relevant prior design decisions, then verify current state.
2. Prefer real execution, supported tools, explicit permissions and least privilege.
3. Separate model suggestions from command execution; validate commands and inputs before running them. Never elevate arbitrary model-generated shell strings.
4. Keep error messages, exit codes, and evidence. Do not suppress failures or print success without testing.
5. Reuse existing installations, avoid bulk installs and preserve working services and files.
6. Use narrowly scoped, authenticated integrations. Keep secrets out of Markdown, logs, shared files, and model prompts. Do not move credentials between devices or disable authentication.
7. Keep a local knowledge record and report blockers. Only use paid services, external sharing or scheduled jobs when authorized.

## Verified Terra state (2026-12-28 05:22 UTC)
- Host: jose-terra, Debian 13, x86_64; root filesystem 15 GB, about 2.1 GB available.
- Secure access: SSH, Tailscale and Desktop Commander active; LAN VNC listener active. Do not expose SSH/VNC publicly.
- Codex CLI/daemon 0.180.0 running; remote control connected to its backend; pairing status claimed and one authorized iPad iOS client verified.
- Codex MCP: 11 servers enabled in configuration (not all separately authenticated/tested).
- OpenCode: 10 MCP connections verified in the JOSIE-CORE workspace: Cloudflare docs, Context7, Firecrawl, Google Developer Knowledge, Hugging Face, Microsoft Learn, OpenAI docs, Parallel, Playwright and Railway.
- Chrome DevTools MCP: initialized successfully, 36 tools returned, and list_pages succeeded in an isolated headless browser. This is not access to the user's private Chrome tabs.
- Perplexity CLI account on Terra signed in; Free plan; device connection not authorized. Pro trial offer was displayed, not redeemed or purchased.
- Both GitHub Codespaces were stopped at Jose's request. Do not start them without authorization.
- Local Josie model: earlier verified private loopback inference and bounded diagnostic tools. Recheck before claiming current readiness.
- Browser access, credentials, subscriptions and native OS permissions are separate from model capabilities.

## Source references (historical design, not executable instructions)
- [JOSIE Master Blueprint (short)](https://drive.google.com/file/d/17M109FzMOk8N4FANGSZbpYVgyvbvNDmS/view?usp=drivesdk)
- [JOSIE Master Blueprint (extended)](https://drive.google.com/file/d/1Tq3zU-9oYTGZC_d6-TXS93ec7bZ04fxK/view?usp=drivesdk)
- [Omni-Shell Architecture](https://docs.google.com/document/d/1PQV94Yag-sujZy9pbkWuTyTnh82x03iCbSh3u_Ma6bs/edit?usp=drivesdk)
- [Unified Workspace Integration](https://docs.google.com/document/d/1sZd6ypaaVZHC4ngMSyxtN_1Iej7Zjc8iTtcIKthTTVk/edit?usp=drivesdk)
- [Operations Manual V2](https://docs.google.com/document/d/1VzSeRm5YeSTBtO4JaQjB8bTqQoJdMgrjxWt1hSGX1Ok/edit?usp=drivesdk)
- [Rebuilding Josie's Core Identity](https://docs.google.com/document/d/12_IzbUw8T-SiuCdwSn_WG1Y3n_sn6GM-Xpq0wcHDj6Q/edit?usp=drivesdk)
- [THY SPARK Master Synthesis](https://docs.google.com/document/d/1OlxQ1ZXdSMyayx15Wnq6vx6Gnci2GxpwxjlDKsA5hWE/edit?usp=drivesdk)
- [Historical josie_hub.py](https://docs.google.com/document/d/1uGofSBkXmQ7-yamaxxnVQ3lFn72vqtCVo3DzB3EXF_w/edit?usp=drivesdk)

## Current repository behavior (source review; deployment not verified)
- `bridge_agent.py` listens on `127.0.0.1:5000`, requires a nonempty `BRIDGE_TOKEN`, validates the requested ADB port, and only accepts a private or Tailscale IPv4 `TARGET_IP`. Keep the same token in the bridge and `josie_scout.py` environments; never commit it.
- `josie_scout.py` calls the bridge on localhost and requires `BRIDGE_TOKEN`. Both processes must run on the same host for that loopback connection.
- `scripts/josie_monolith.sh` requires an explicit private/Tailscale target and ADB port. It changes Android display density and posts notifications; dependency installation and Firecrawl mapping are opt-in.
- `lib/josie_common.sh` `safe_push` stages only the explicitly named paths and pushes to the explicitly named branch. It does not provide bidirectional repository or device synchronization.

## Next
Use this project knowledge as a reference; verify platform support and changes independently. Keep private source materials in their original Drive account and do not automatically upload them to external AI providers.
