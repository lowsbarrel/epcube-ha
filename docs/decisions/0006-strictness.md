# 0006 Strictness settings

Status: accepted

## Context

`epcube_api` is the only thing between Home Assistant and an undocumented API,
and an untested branch there fails quietly on someone's battery. The API's
field casing is not self-consistent and a wrong alias fails silently as `None`.
An open-source integration gets changes from people who do not know its rules,
and the cheapest reviewer is a strict tool.

## Decision

- ruff with `select = ["ALL"]`, ignoring only the formatter conflicts and the
  docstring family (`D`, `COM812`, `ISC001`, `CPY`); tests also ignore `S101`,
  `PLR2004`, `S105` and `S106`, `epcube_api/cli.py` ignores `T201`, and
  `epcube_api/**` ignores `TID252` because the copy vendored into the HACS zip
  must import itself relatively (ADR 0003);
  `ruff format`.
- pyrefly `preset = "strict"`, with Home Assistant installed as a dev
  dependency so the integration is checked against real HA types.
- pytest with `-W error`, `--strict-markers` and `--strict-config`; branch
  coverage with `fail_under = 100`. The only exclusions are the console-script
  guard and `if TYPE_CHECKING` blocks.
- import-linter contracts ([0007](0007-import-layers.md)) and pylint
  `duplicate-code` (six similar lines, imports and signatures ignored).
- `scripts/check-invariants.py`: files under 400 lines, at most 2 one-line
  comments, no docstrings, no em or en dashes, no comments in configs, no
  non-empty `__init__.py` outside the public surface, a current catalog.
  Knowledge goes to `docs/`.
- vulture (`scripts/check-unused.py`) fails on dead code.
- All of it runs in `scripts/verify.sh`, the hooks and CI.

## Alternatives

- **Lenient defaults, tighten later.** Later never comes once the backlog of
  violations is large.
- **Coverage below 100%.** Leaves a negotiable number; at 100% every uncovered
  branch is a conscious `pragma` that review can see.
- **pyrefly's default preset.** Lets loosely typed Home Assistant glue through,
  which is where misuse of the HA API hides.

## Consequences

- Reaching 100% coverage found four real bugs that nothing else had
  ([Testing](../guides/testing.md#the-verification-bar)).
- Home Assistant's narrowed entity attributes force the empty platform base
  classes described in `AGENTS.md`.
- Reviews focus on behaviour, not style.
- A rule that blocks real work is changed in its config with a reason in the
  PR, not suppressed inline.
