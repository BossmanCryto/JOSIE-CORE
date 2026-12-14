# JOSIE language and command learning

## Source registry
- GitHub Linguist language definitions: https://github.com/github-linguist/linguist/blob/main/lib/linguist/languages.yml
- Kali official tool index: https://www.kali.org/tools/all-tools/
- Kali documentation: https://www.kali.org/docs/tools/kali-tools/
- Debian manuals: https://manpages.debian.org/
- GNU Coreutils manual: https://www.gnu.org/software/coreutils/manual/

## Repeatable workflow
1. Run `python3 scripts/language-knowledge.py --refresh-catalog --test`.
2. Read the local inventory at `~/.local/share/josie/language-knowledge/inventory.json`.
3. For each entry, record source, syntax, version, runtime, prerequisites, safe fixture, expected result, observed result, and platform.
4. Distinguish cataloged, documented, runtime available, smoke-tested, and project-tested. A catalog entry is not proficiency.
5. Use official documentation before expanding the fixed test suite. Never execute arbitrary discovered commands or downloaded examples automatically. Test security tooling only in authorized isolated labs.
6. Use a remote or isolated runtime for missing toolchains when available. Check disk and cost first; do not install every package on Terra.

## Current scope
The script catalogs names and types, inventories PATH executables, and runs 20 fixed arithmetic smoke tests. It does not automatically ingest all manuals, install tools, train a model, or run untrusted project code. Local results are deliberately kept outside Git.
