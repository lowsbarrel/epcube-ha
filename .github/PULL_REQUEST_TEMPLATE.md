## What & why

## Checklist

- [ ] Title is Conventional Commits (`type(scope): summary`, at most 72 chars); it becomes the squash subject
- [ ] `sh scripts/verify.sh` passes (secrets, invariants, ruff, pyrefly, import layers, unused, dupes, pytest at 100% coverage)
- [ ] `uv run python scripts/catalog.py` rerun and `AGENTS.md` committed if a public name changed
- [ ] Docs (`docs/`, both READMEs) and `strings.json` = `translations/en.json` updated if behaviour or copy changed
- [ ] Verified against a real system (`uv run epcube status` or a running Home Assistant) if the change touches the API
