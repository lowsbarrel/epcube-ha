# Local development

## Toolchain

[mise](https://mise.jdx.dev) pins Python, [uv](https://docs.astral.sh/uv/) and
[lefthook](https://lefthook.dev) in `mise.toml`, the only place the interpreter
version lives. Python is 3.14, which Home Assistant runs since 2026.3;
`requires-python` in `pyproject.toml` is the floor. The environment is the uv
project at the root with a committed `uv.lock`.

```sh
mise install
uv sync --locked --all-extras     # client, CAPTCHA solver, Home Assistant, tooling
lefthook install
```

Home Assistant is a dev dependency purely so `pyrefly` can check the integration
against real HA types. It is not needed to use the client.

## Git hooks

`lefthook install` wires the hooks in `lefthook.yml`:

| Hook | Runs |
| --- | --- |
| `pre-commit` | `ruff format` (restages the fixed files), `ruff check`, `check-secrets`, `check-invariants` |
| `commit-msg` | Conventional Commits, at most 72 chars |
| `pre-push` | `pyrefly`, `pytest`, `lint-imports`, the unused-code check, the duplicate-code check |

Together they run the same steps as `sh scripts/verify.sh`, split so a commit
stays fast. `--no-verify` only for a genuine WIP commit.

## Credentials

`.env` is gitignored; `.env.example` lists every variable the code reads. Nothing
reads credentials from anywhere else, and `scripts/check-secrets.sh` blocks the
obvious slips in the hook and in CI.

```sh
cp .env.example .env     # fill in region + credentials
```

| Variable | Meaning |
| --- | --- |
| `EPCUBE_REGION` | `EU`, `US` or `JP`: the one cluster the account lives on (see [Configuring it](installation.md#configuring-it)) |
| `EPCUBE_TOKEN` | Bearer token; the `Bearer ` prefix is optional. `uv run epcube login --save` mints one |
| `EPCUBE_EMAIL`, `EPCUBE_PASSWORD` | used only to mint a token; needs the `login` extra (`uv sync --extra login`) because sign-in is CAPTCHA-gated |
| `EPCUBE_SN` | optional: the plant serial, to skip the account lookup on every run |

The CLI resolves each setting from its flag first (`--region`, `--token`, `--sn`,
`--email`, `--password`), then the environment, then `.env`.

Be aware that the API returns the owner's name, postal address, GPS coordinates
and email on several endpoints. `epcube --json status` and a raw `probe` will
show all of it. The integration's diagnostics download redacts it, but a
hand-made dump does not.

## The CLI

```sh
uv run epcube login --save
uv run epcube status
```

`epcube series` prints curves at any scope, `epcube pv` the strings,
`epcube routes` the whole API surface and its coverage, and
`epcube probe <path>` calls a route that has no wrapper yet
([API endpoints](../architecture/api-endpoints.md)). Using it to check a change
against a real system is in [Testing](testing.md#against-real-hardware).

## Checks

The gates and what "done" means are in [AGENTS.md](../../AGENTS.md#workflow):

```sh
sh scripts/verify.sh
```

Each step also runs on its own:
`uv run <ruff check|ruff format|pyrefly check|lint-imports|pytest>`, and
`uv run python scripts/check-unused.py` for unused code (vulture).
`uv run python scripts/check-invariants.py [rule ...]` runs the style rules
(`dashes`, `source-size`, `comments`, `barrels`, `catalog`), all of them when
none is named ([Testing](testing.md#the-verification-bar) lists what each
catches). After adding, renaming or removing a public class, function or constant,
regenerate the `## Catalog` section of `AGENTS.md` (`catalog` fails while it is
stale):

```sh
uv run python scripts/catalog.py
```

`sh scripts/build-release.sh` builds the HACS bundle `epcube.zip`
([Releasing](releasing.md#the-release-bundle)).
