# JOSIE-CORE

JOSIE-CORE is an experimental software development and AI orchestration project. Its goal is to coordinate research, source control, local inference and authorized remote development with reproducible engineering workflows. It is under development, not a production-ready autonomous system.

## Getting started

Review the source before running any scripts. Use an isolated development workspace and do not supply production credentials to experimental code. See [development coordination](ecosystem/README.md) and [repository consolidation](ecosystem/CONSOLIDATION.md).

The read-only repository inventory can be run with `python3 ecosystem/check.py` from the integration branch in an authorized GitHub CLI session. It checks repository access and reports workflow status without executing other repositories' code.

## Validation

The source-validation GitHub Actions workflow checks tracked Python and shell source syntax. Passing syntax checks does not demonstrate successful builds, device integration or production readiness. Runtime and integration tests are separate requirements.

## Delegated agent workflow

Agents should propose scoped actions, identify affected resources, and distinguish read-only investigation from changes. The owner retains authority. An approval must cover the actual proposed action and its scope; changing that scope requires a new approval. Account sign-in, legal consent, purchases, and provider permission gates remain separate. Do not share credentials, circumvent access controls, or execute unreviewed project scripts. Use least-privilege connections and reviewable branches. Record what was attempted, what actually succeeded, and what remains blocked.

## Project status and licensing

Repository coordination and development-environment changes are being reviewed through pull requests. No production-readiness, broad adoption or grant approval is claimed. No open-source license has been selected here; public visibility alone does not grant permission to reuse code. Contributors must verify rights and licensing before redistribution.
