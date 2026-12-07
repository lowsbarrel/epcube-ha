# Code organization

Keep the codebase clean by giving each thing **one home** and reusing it, never
restating a fact that already lives somewhere. Read this before adding a file,
and search for an existing home before creating a new one. Architecture goes
in `docs/architecture/`, guides in `docs/guides/`, ADRs in `docs/decisions/`,
product truth in `PRODUCT.md`, all in English.

## The shape

A Home Assistant integration for EP Cube home batteries, on an async client
that reaches the whole undocumented cloud API. Two halves, one uv project; all
commands run from the repo root.

- **Client** (`epcube_api/`): httpx2 transport, pydantic models, endpoint
  wrappers, CLI, CAPTCHA login. Async only (ADR 0002).
- **Integration** (`custom_components/epcube/`): config flow, one coordinator,
  entities, services, diagnostics (ADR 0004).
- Every read is **entity → coordinator → `client.snapshot()` → endpoint
  wrapper → `AsyncTransport` → pydantic model**. No entity issues its own
  request: the coordinator owns one `Snapshot` per cycle and entities read from
  it. An endpoint wrapper is thin: build the `Request`, call the transport,
  parse into a model. Retries and error mapping live only in `transport.py`.
- `lint-imports` enforces the layers (ADR 0007): in the client `cli` over
  `client : auth` over `endpoints` over `transport` over `models` over
  `const : exceptions`; in the integration the platforms, `services`,
  `diagnostics` and `config_flow` over `entity` over
  `coordinator : override : battery` over `const`. The client never imports
  `homeassistant`; the integration imports only the `epcube_api` package
  surface, never its submodules.
- `epcube_api` is not on PyPI. `scripts/build-release.sh` vendors it into the
  HACS zip and rewrites the imports (ADR 0003), so integration modules stay
  flat: the rewrite covers only top-level `custom_components/epcube/*.py`.
- An entity subclasses its platform base (`EpCubeSensorEntity`,
  `EpCubeBinarySensorEntity`, `EpCubeNumberEntity`, `EpCubeSwitchEntity`) or
  `EpCubeEntity` alone. Home Assistant narrows `entity_description` and
  `_attr_device_class` in every platform class, and pyrefly strict rejects
  setting them on a class with two entity parents; the empty bases exist so the
  class that sets them has one. Keep a subclass's own description in
  `self._description` rather than re-annotating `entity_description`.

## One home per concept

| Concept                     | Its one home                                                                    |
| --------------------------- | ------------------------------------------------------------------------------- |
| Version                     | `pyproject.toml` = `manifest.json` = `epcube_api.__version__`                   |
| Toolchain versions          | `mise.toml` (Python, uv, lefthook); `requires-python` is the floor              |
| Minimum Home Assistant      | `hacs.json`                                                                     |
| Configuration / environment | `.env.example`, read by `cli.py`, explained in `docs/guides/local-development.md` |
| Protocol constants          | `epcube_api/const.py`: base URLs, user agent, enums                             |
| API calls                   | `epcube_api/endpoints/`, one module per area                                    |
| HTTP behaviour              | `epcube_api/transport.py`: retries, both error layers                           |
| Response and request shapes | `epcube_api/models/`, pydantic                                                  |
| Errors                      | `epcube_api/exceptions.py`                                                      |
| The API surface             | `epcube_api/registry.py`, prose in `docs/architecture/api-endpoints.md`         |
| CLI copy                    | `epcube_api/cli.py`                                                             |
| Integration copy            | `custom_components/epcube/strings.json` = `translations/en.json`                |
| Import layers               | `[tool.importlinter]` in `pyproject.toml`                                       |
| Invariant rules             | `scripts/check-invariants.py`                                                   |
| Git hooks                   | `lefthook.yml`                                                                  |
| The "done" bar              | `scripts/verify.sh`                                                             |
| License                     | `LICENSE`                                                                       |

## Where new code goes

| You're adding                         | Put it in                                                                |
| ------------------------------------- | ------------------------------------------------------------------------ |
| A wrapper for an API route            | `epcube_api/endpoints/<area>.py`                                         |
| A response shape                      | `epcube_api/models/<area>.py`                                            |
| A request body                        | `epcube_api/models/requests.py`                                          |
| A newly discovered route              | `epcube_api/registry.py` **and** `docs/architecture/api-endpoints.md`    |
| A value coercion the API forces on us | `epcube_api/models/base.py`                                              |
| Cross-cutting HTTP behaviour          | `epcube_api/transport.py`                                                |
| A CLI command                         | `epcube_api/cli.py`                                                      |
| Home Assistant glue                   | a flat module in `custom_components/epcube/`                             |
| A test                                | `tests/test_<area>.py`, shared fixtures in `tests/conftest.py`           |
| An architectural decision             | `docs/decisions/NNNN-kebab-title.md`                                     |

## Catalog

Generated by `uv run python scripts/catalog.py`; `check-invariants` fails when it is stale. Search it before writing a helper, model or entity, and extend what is listed instead of adding a sibling.

- `epcube_api.auth`: Solution, solve_challenge, async_login
- `epcube_api.cli`: ENV_FILE, load_env, setting, save_token, build_client, emit, row, dump, print_details, cmd_status, cmd_series, cmd_pv, cmd_login, cmd_probe, cmd_routes, build_parser, utf8_stdout, main
- `epcube_api.client`: RawEndpoints, EpCubeAsyncClient
- `epcube_api.const`: USER_AGENT, DEFAULT_LANGUAGE, DEFAULT_TIMEOUT, DEFAULT_CONNECT_TIMEOUT, DEFAULT_MAX_ATTEMPTS, DEFAULT_BACKOFF, RATE_LIMIT_BACKOFF_MULTIPLIER, Region, BASE_URLS, WorkMode, Scope, SystemStatus, DayType, DEFAULT_WORKDAYS, DEFAULT_NON_WORKDAYS
- `epcube_api.endpoints.account`: AccountEndpoints, PublicEndpoints
- `epcube_api.endpoints.base`: EndpointGroup, parse_list, parse_model
- `epcube_api.endpoints.data`: DataEndpoints
- `epcube_api.endpoints.device`: DeviceEndpoints
- `epcube_api.endpoints.extras`: VppEndpoints, SmartBreakerEndpoints, MessageEndpoints, SupportEndpoints
- `epcube_api.exceptions`: EpCubeError, EpCubeConnectionError, EpCubeTimeoutError, EpCubeAPIError, EpCubeAuthError, EpCubeForbiddenError, EpCubeRateLimitError, EpCubeServerError, EpCubeNotFoundError, EpCubeResponseError, EpCubeCaptchaError, EpCubeLoginError
- `epcube_api.models.account`: Account
- `epcube_api.models.base`: JSON, to_int_enum, EpCubeModel
- `epcube_api.models.device`: DeviceSummary, DeviceDetail, Warranty, NetworkInfo, PvString, PvStrings, OutageEvent
- `epcube_api.models.energy`: EnergyTotals, SeriesReading, SeriesPoint, EnergySeries
- `epcube_api.models.live`: LiveSnapshot
- `epcube_api.models.mode`: TouWindow, ModeConfig
- `epcube_api.models.requests`: TouWindows, TouSchedule, SwitchModeRequest
- `epcube_api.models.snapshot`: Snapshot
- `epcube_api.registry`: Verified, Route, ROUTES, by_group, coverage
- `epcube_api.transport`: normalize_token, redact, Request, CallRecord, TransportConfig, TransportOptions, AsyncTransport
- `custom_components.epcube.battery`: BatteryEnergyAccumulator
- `custom_components.epcube.binary_sensor`: EpCubeBinaryDescription, BINARY_SENSORS, async_setup_entry, EpCubeBinarySensorEntity, EpCubeBinarySensor
- `custom_components.epcube.config_flow`: REGION_SELECTOR, STEP_TOKEN_SCHEMA, STEP_CREDENTIALS_SCHEMA, EpCubeConfigFlow, EpCubeOptionsFlow
- `custom_components.epcube.const`: DOMAIN, MANUFACTURER, PLATFORMS, CONF_REGION, CONF_SN, CONF_DEVICE_ID, CONF_SCAN_INTERVAL, CONF_STATISTICS_INTERVAL, CONF_ENABLE_SERIES, CONF_ENABLE_STATISTICS, DEFAULT_SCAN_INTERVAL, MIN_SCAN_INTERVAL, MAX_SCAN_INTERVAL, DEFAULT_STATISTICS_INTERVAL, MIN_STATISTICS_INTERVAL, MAX_STATISTICS_INTERVAL, DEFAULT_ENABLE_SERIES, DEFAULT_ENABLE_STATISTICS
- `custom_components.epcube.coordinator`: EpCubeConfigEntry, EpCubeCoordinator
- `custom_components.epcube.diagnostics`: REDACT, async_get_config_entry_diagnostics
- `custom_components.epcube.entity`: EpCubeEntity
- `custom_components.epcube.number`: EpCubeNumberDescription, NUMBERS, async_setup_entry, EpCubeNumberEntity, EpCubeNumber
- `custom_components.epcube.override`: STORE_VERSION, CHARGE, DISCHARGE, HOLD, Override, OverrideManager
- `custom_components.epcube.select`: OPTIONS, BY_MODE, async_setup_entry, EpCubeModeSelect
- `custom_components.epcube.sensor`: ValueFn, EpCubeSensorDescription, SENSORS, async_setup_entry, EpCubeSensorEntity, EpCubeSensor, EpCubePvSensor, EpCubeOverrideSensor, EpCubeBatteryEnergySensor
- `custom_components.epcube.services`: SERVICE_SET_TOU_SCHEDULE, SERVICE_SET_OPERATING_MODE, SERVICE_FORCE_CHARGE, SERVICE_FORCE_DISCHARGE, SERVICE_HOLD_BATTERY, SERVICE_CLEAR_OVERRIDE, ATTR_DEVICE_ID, ATTR_TARGET_SOC, ATTR_DURATION, ATTR_MODE, ATTR_RESERVE_SOC, ATTR_APPLY, MODES, WINDOW_KEYS, SOC, DURATION, SCHEMA_TOU, SCHEMA_MODE, SCHEMA_CHARGE, SCHEMA_DISCHARGE, SCHEMA_HOLD, SCHEMA_CLEAR, async_register_services, async_unregister_services
- `custom_components.epcube.switch`: async_setup_entry, EpCubeSwitchEntity, EpCubeGridChargingSwitch

## Stay clean

- **Reuse before you write.** Extend an existing module; don't fork a
  parallel path.
- **One invariant runner.** `uv run python scripts/check-invariants.py` runs
  every rule and reports all violations at once (`... check-invariants.py <rule>`
  runs one): `dashes`, `source-size`, `comments`, `barrels`, `catalog`.
- **Delete, don't accumulate.** Dead code fails `scripts/check-unused.py`
  (vulture; Home Assistant hooks, pydantic fields and API enum members are
  exempt), duplicated code fails pylint `duplicate-code`.
- **No barrel files.** The `__init__.py` of `epcube_api`, `models` and
  `endpoints` are the public surface, and `custom_components/epcube/__init__.py`
  is the integration's entry; every other `__init__.py` stays empty.
- **Write almost no comments.** Default zero; at most 2 per file, one line
  each, only for a constraint the code cannot state: an API quirk, a protocol
  rule, a security invariant, an order that looks wrong but is required. No
  docstrings, banners, narration, history, TODOs or commented-out code. Tool
  directives (`# noqa`, `# type: ignore`, `# pyrefly: ignore`,
  `# pragma: no cover`, `# shellcheck`) don't count. Configs (`*.toml`,
  root `*.yml`, `.github/`) carry none. A rationale too long for one line goes
  in `docs/`.
- **Files stay under 400 lines**, tests included. Split by responsibility: a
  sibling module, or one test file per area.
- **No en or em dashes** anywhere: code, docs, copy. ASCII hyphen, a colon or
  parentheses.
- **Match the surroundings** in naming and idiom.

# Invariants

- **A `switchMode` write is always a complete payload built from a fresh read**
  (ADR 0005). The endpoint treats an absent field as "reset to default", so a
  partial body silently wipes the tariff calendar and both reserve levels. Go
  through `SwitchModeRequest.from_config(await client.device.mode(dev_id))` and
  `.with_changes(...)`; never hand-build the dict, and never add a field to that
  model without a default.
- **Field names are verified against a live response, never guessed.** The
  API's casing is not self-consistent (`backUpPower` but `backupLoadsMode`,
  `defTimeZone` but `devId`, `off_ON_Grid_Hint`, the misspelled
  `selfConsumptioinReserveSoc`). A wrong alias fails silently as `None`.
- **Every response model keeps unknown fields** (`extra="allow"` on
  `EpCubeModel`), so a firmware update adds data to `.extras` rather than
  losing it.
- **Both error layers are checked on every response.** The EU cluster uses HTTP
  status codes; US and JP answer HTTP 200 with the real code in the body's
  `status`. Reading only `response.status_code` turns an expired token there
  into an empty success.
- **A scope and its date format travel together.** Use `Scope.format_date`; a
  full date with `Scope.YEAR` is a server-side 500, not a validation error.
- **Only the live read may fail a snapshot.** Supplementary endpoints are
  best-effort and record into `Snapshot.errors`.
- **Test fixtures preserve the API's quirks**: numbers as strings, mixed
  casing, `workParam` as a JSON string, `hasValue` always 0. A tidied fixture
  protects nothing.
- **One version, three places.** Bump `pyproject.toml`, `manifest.json`
  (version and requirement) and `epcube_api.__version__` together; the release
  workflow refuses a tag that disagrees with any of them.
- **One platform floor.** The code targets Python 3.14 syntax (`except A, B:`)
  and Home Assistant's httpx2 client and probatio schemas, so the minimum Home
  Assistant in `hacs.json` is 2026.11, the first release shipping httpx2
  (ADR 0008). Raising Python means raising that floor and `mise.toml` in the
  same change.
- **Secrets live in `.env` only**, which is gitignored; `.env.example` lists
  the variables with empty values. Never commit a token, a password or a real
  payload carrying the owner's address or coordinates.

# Python

- uv manages the environment; `uv.lock` is committed and CI installs with
  `uv sync --locked`. Change dependencies in `pyproject.toml`, then `uv lock`;
  `exclude-newer = "7 days"` keeps new releases out for a week.
- ruff `select = ["ALL"]` (ignores only `D`, `COM812`, `ISC001`, `CPY`; tests
  also `S101`, `PLR2004`, `S105`, `S106`; `cli.py` `T201`; `epcube_api` `TID252`,
  since the vendored copy must import itself relatively, ADR 0003), `ruff format`,
  pyrefly strict, pytest with `-W error --strict-markers --strict-config`,
  branch coverage 100% (ADR 0006). A `# noqa` only where a rule conflicts with
  an external contract (a Home Assistant signature, an optional import).

## Style

Based on the [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html).
ruff enforces most of it. The rules below need judgement:

- **Deliberate deviations:** no docstrings (names, types and `docs/` carry the
  meaning), lines up to 100 characters, and importing names
  (`from x import Y`) is fine.
- **Exceptions:** raise the `epcube_api.exceptions` type a caller can act on;
  plain built-ins (`ValueError`) only for programming mistakes. Keep `try`
  bodies to the one call that can fail. Error mapping lives in `transport.py`;
  the coordinator turns client errors into Home Assistant ones.
- **No mutable global state.** Module level holds constants only; state lives
  in the client, the coordinator or an entity. Nothing runs at import.
- **Functions stay small:** past about 40 lines, split by responsibility.
- **Comprehensions:** one `for` and at most one `if`, except a plain flatten;
  otherwise write the loop.
- **Avoid power features:** no metaclasses, import hacks or `getattr` on
  computed names when a mapping would do. No `@staticmethod`; `@classmethod`
  only for named constructors (`from_config`).
- **Truthiness:** `if not items:` for sequences; `is None` for optionals.
- **Resources:** the httpx2 client and files are closed with `async with` /
  `with`; never rely on garbage collection.
- **Names:** descriptive, no abbreviations outside the API's own vocabulary.
  Private: one leading `_`, never `__`. Type aliases with `type Name = ...`.
- **Types:** annotate every function; prefer abstract parameter types
  (`Sequence`, `Mapping`) and concrete return types.
- **Be consistent** with the surrounding file before any rule above.

# Naming

- Branches: `<type>/<kebab-summary>`, e.g. `feat/pv-string-sensors`.
- Commits and PR titles: Conventional Commits, `type(scope): imperative
  summary`, lowercase, at most 72 chars. Types: feat, fix, docs, refactor,
  perf, test, build, ci, chore, revert. The `commit-msg` hook and CI reject
  violations.
- Python modules snake_case; scripts in `scripts/` kebab-case.
- Keep identifiers consistent across layers, so one concept reads the same in
  the model, the entity and its translation key.
- ADRs: `docs/decisions/NNNN-kebab-title.md`.

# Git & PRs

- Commit and push only when asked. Work on a branch off `main`; land it
  through a squash-merged pull request whose title is the commit subject,
  after green `ci` and `semgrep` checks (`.github/rulesets/`, applied by
  `.github/repo-setup.sh`). Admins may bypass the `main` ruleset; that is the
  exception, not the workflow.
- Hooks come from `lefthook.yml`, installed by `lefthook install`.
  `--no-verify` only for a genuine WIP commit.
- Releases are tags `vMAJOR.MINOR.PATCH` on `main`: the release re-runs the
  bar, builds `epcube.zip` and publishes it; HACS installs releases only.
- Never commit secrets or `.env*`; never force-push `main`. Third-party
  actions are pinned to a commit SHA.

# Workflow

- `mise install && uv sync --locked --all-extras && lefthook install` sets up
  everything (`docs/guides/local-development.md`).
- Done means `sh scripts/verify.sh` is green: `check-secrets`,
  `check-invariants`, `ruff check`, `ruff format --check`, `pyrefly check`,
  `lint-imports`, `check-unused`, pylint `duplicate-code`, `pytest`. CI runs
  the same script, then builds the HACS bundle and runs hassfest, trivy and
  semgrep; the release adds HACS validation.
- After adding or renaming a public function, class or constant run
  `uv run python scripts/catalog.py` and commit `AGENTS.md`.
- Update `docs/` and both READMEs (`README.md`, `README.it.md`) in the same
  change that alters behaviour or user-facing copy. `translations/en.json` is a
  copy of `strings.json`; change both.
- A change that touches the API is proven against a real system:
  `uv run epcube status`, `uv run epcube probe <path>`, or a running Home
  Assistant. The offline suite cannot tell a wrong sign or alias from a right
  one.
- Dependabot bumps `uv.lock` and the pinned actions weekly after a seven-day
  cooldown.
