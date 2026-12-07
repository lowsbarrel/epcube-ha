# Testing

## The verification bar

"Done" has one definition: everything [`scripts/verify.sh`](../../scripts/verify.sh)
runs. CI calls that script, and the lefthook hooks run the same steps split
between commit and push ([Local development](local-development.md#git-hooks)),
so it cannot mean two different things.

```sh
sh scripts/verify.sh
```

| Step | Tool | Catches |
| --- | --- | --- |
| `check-secrets` | zero-dependency scan | credentials about to be committed |
| `check-invariants` | `scripts/check-invariants.py` | em and en dashes anywhere, files over 400 lines, docstrings, comment blocks, more than 2 comments in a file, any comment in configs (`*.toml`, root `*.yml`, `.github/`), a non-empty `__init__.py` outside the public surface, a stale catalog in `AGENTS.md` |
| `lint` | `ruff check` + `ruff format --check` | style, import order, common bugs (`select = ["ALL"]`) |
| `types` | `pyrefly`, strict preset | wrong types, bad overrides, misuse of the Home Assistant API |
| `deps` | `lint-imports` | an import that crosses a layer ([ADR 0007](../decisions/0007-import-layers.md)) |
| `unused` | `scripts/check-unused.py` (vulture) | dead functions, classes and variables; Home Assistant hooks, pydantic fields and API enum members are exempt |
| `dupes` | `pylint` duplicate-code | copy-pasted blocks of six lines or more |
| `test` | `pytest` | behaviour, at **100% statement and branch coverage**, every warning an error |

Coverage is part of the bar rather than an optional extra. `epcube_api` is the
only thing between Home Assistant and an undocumented API, and an untested
branch there fails quietly on someone's battery. `fail_under = 100` in
`pyproject.toml` enforces it, branch coverage included, so a new `if` without a
test for both sides fails the push and CI.

Two exclusions, both deliberate: the `if __name__ == "__main__"` console-script
guard, and `if TYPE_CHECKING` import blocks. Neither runs under test.

Reaching 100% found four real bugs that nothing else had:

- the coercers passed unrecognised values through to pydantic, so a single odd
  field would fail validation and take the **entire** response down
- `asyncio.iscoroutinefunction` is deprecated and slated for removal
- `load_env()` sat outside the CLI's try block, so an interrupt there escaped
  unhandled
- `SwitchModeRequest.api_dump` restated its base rather than calling it

CI adds checks the Python toolchain cannot do: **hassfest** (manifest and
translation validity), **trivy** (vulnerable dependencies, secrets,
misconfiguration) and **semgrep** (static analysis) on every change, and
**HACS validation** (that the published release is installable) once a release
exists ([Releasing](releasing.md#ci)).

## The offline suite

`tests/` runs the real client against `httpx2.MockTransport`. No network, no
credentials, no recorded cassettes to rot. The fixtures are written by hand from
observed payloads.

They deliberately preserve the API's quirks:

- numbers as strings (`"0.70"`, `"15.0kWh"`)
- the misspelled `selfConsumptioinReserveSoc`, whose correctly-spelled twin the
  server silently ignores
- `workParam` as a JSON _string_ rather than an object
- `hasValue` reading `0` on every point of a real series, populated or not
- the real casing: `backUpPower`, `defTimeZone`

**A fixture that tidies those up stops protecting anything.** Several of them
encode bugs that were live before the fixture existed.

Beyond parsing, the suite covers:

- **The write trap.** That a mode change still sends the tariff calendar and both
  reserve levels, that `activeWeek` is coerced to strings, and that even an empty
  config produces a complete payload.
- **Both error layers.** HTTP 401, and HTTP 200 carrying `status: 401` the way the
  US and JP clusters report it.
- **Degradation.** That a failing statistics endpoint leaves the live data intact
  and records into `Snapshot.errors`.
- **Sign and source conventions.** That battery power comes out positive when
  charging, and that solar prefers the sources which agree with each other.

## Against real hardware

The CLI is the fastest way to see whether a change survives contact with a real
system:

```sh
uv run epcube status                  # one screen
uv run epcube --json status           # everything, for diffing
uv run epcube series --scope month --field solar_electricity
uv run epcube probe device/getAssetData --param devId=1234
```

`epcube probe` is for routes with no wrapper yet; see
[API endpoints](../architecture/api-endpoints.md). A 404 means the route does not exist; a 500
usually means it does exist and the parameters are wrong.

## The integration, in a real Home Assistant

The offline suite and the type checker both pass on code that is still wrong
about the device. Two bugs were found only by running the integration against a
live system: the battery-power **sign** was inverted, and `live.solar_power`
turned out not to be total PV production at all.

Add the integration to a real Home Assistant instance, then check the entity states.
Look for `unknown` or `unavailable`: against a healthy system every entity should
carry a value, and the coordinator should log `success: True` on each interval.

Cross-check anything suspicious against `epcube status` and the raw payload.
That is how both of the above were caught.

## Writing tests

- A bug fix comes with a test that fails before it and passes after.
- Prefer a fixture that reproduces the real payload over one that is convenient.
- Keep tests isolated: no shared mutable state, clean up what you create.
- The mechanical checks catch slips only; they are not a substitute for review.
