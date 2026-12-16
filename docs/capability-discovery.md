# JOSIE capability discovery

This is a bounded portable counterpart to the discovery engine tested on the physical Debian host. It inventories selected tools, checks versions and package state, optionally checks public endpoints, and preserves timestamped results in SQLite and JSON. It records changes from the prior run.

Run `python3 tools/capability_discovery.py` for local checks or add `--online` for the documented network probes. The program uses the Python standard library; no new package installation is required. Runtime reports stay outside this repository by default.

## Integration status and verification gates

- Debian and isolated Alpine: actual host and runtime checks passed in the session.
- Local AI: model inventory and endpoint verified; this does not establish a new inference test.
- Firecrawl: hosted retrieval and structured data operations tested; Codex MCP registration is separate from authenticated execution.
- iOS: build workflow repair submitted separately; the latest macOS job was cancelled before executing steps. No signed native installation has been verified.
- Resources: use an existing cloud workspace for heavy builds when local storage is low.

Never store account credentials, signing keys, private device details, chat transcripts, or environment dumps in source control. No tool presence, HTTP success, or configuration entry is sufficient proof of end-to-end authentication or device installation.
