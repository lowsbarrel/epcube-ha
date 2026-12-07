# 0001 Tooling copied from dmcharts and borc

Status: accepted

## Context

The repo had a working bar (`scripts/verify.sh`: secret scan, invariants, ruff,
pyrefly, pytest at 100% coverage), a shell pre-commit hook in `.githooks/` that
ran the whole bar on every commit, a CI workflow and a single `main` ruleset.
It had no pinned toolchain beyond uv, nothing that checked import direction,
unused or duplicated code, no static security scan, and no issue templates.
The sibling projects dmcharts and borc already run a mature set of gates
(invariant runner, catalog in `AGENTS.md`, git hooks through lefthook,
dependency rules, unused and duplicate code checks, semgrep, trivy, rulesets,
issue templates), and fixes there should port here almost verbatim.

## Decision

- Copy that tooling and adapt it to a Python-only repo instead of growing a
  second convention.
- mise pins Python, uv and lefthook in `mise.toml`, which replaces
  `.python-version` as the one home of the interpreter version.
- lefthook (`lefthook.yml`) replaces `.githooks/`: ruff format, ruff check,
  check-secrets and check-invariants on commit; Conventional Commits on the
  commit message; pyrefly, pytest, lint-imports, the unused-code check and the
  duplicate-code check on push.
- `scripts/check-invariants.py` takes named rules (`dashes`, `source-size`,
  `comments`, `barrels`, `catalog`) and `scripts/catalog.py` generates the
  `## Catalog` section of `AGENTS.md`.
- The TypeScript checks are replaced by their Python counterparts:
  dependency-cruiser by import-linter ([0007](0007-import-layers.md)), knip by
  vulture (`scripts/check-unused.py`, with Home Assistant hooks, pydantic
  fields and API enum members exempt), jscpd by pylint's `duplicate-code`
  checker.
- semgrep in its own workflow and trivy in CI; both `ci` and `semgrep` are
  required on `main`, and a second ruleset protects `v*` tags.
- Issue templates, `PRODUCT.md` and the `docs/` layout (architecture,
  guides, decisions) follow dmcharts; its `CONTRIBUTING.md`, `SECURITY.md`
  and `CODE_OF_CONDUCT.md` are not carried over.
- Dropped, not left dormant: Bun, oxlint, sherif, the i18n and design checks
  and the container image scan. Nothing here is TypeScript, and nothing ships
  as a container image.

## Alternatives

- **Keep `.githooks/` and the old bar.** It worked, but running the whole bar
  on every commit is slow, the hook path had to be wired by hand, and every
  later improvement in the sibling repos would have to be reimplemented.
- **Keep jscpd, knip and dependency-cruiser.** They need a JavaScript runtime
  and understand JavaScript modules, in a repo with no JavaScript; pylint,
  vulture and import-linter cover the same ground from the Python toolchain uv
  already installs.
- **Write new gates from scratch.** More to maintain, and knowledge would split
  across repos that are maintained by the same people.

## Consequences

- A contributor runs `mise install`, `uv sync --locked --all-extras` and
  `lefthook install` and has everything
  ([Local development](../guides/local-development.md)).
- `sh scripts/verify.sh` stays the one definition of done; the hooks run the
  same steps split between commit and push.
- Rules that only make sense for a TypeScript monorepo stay out of this repo.
