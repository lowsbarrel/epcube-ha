# Documentation

Long-form documentation. The terse contract for contributors and agents is
[AGENTS.md](../AGENTS.md); product truth is in [PRODUCT.md](../PRODUCT.md).
Every claim should hold against the code, and a change that alters behaviour
updates its doc in the same commit.

## Architecture

- [Overview](architecture/overview.md)
- [API endpoints](architecture/api-endpoints.md)

## Guides

- [Installation](guides/installation.md)
- [Local development](guides/local-development.md)
- [Testing](guides/testing.md)
- [Releasing](guides/releasing.md)

## Decisions

ADRs are numbered `NNNN-kebab-title.md` and never renumbered. Each has Status,
Context, Decision, Alternatives and Consequences. A superseded ADR stays, with
its status pointing at the one that replaced it.

| ADR                                                      | Title                                          | Status   |
| -------------------------------------------------------- | ---------------------------------------------- | -------- |
| [0001](decisions/0001-tooling-from-dmcharts-and-borc.md) | Tooling copied from dmcharts and borc          | accepted |
| [0002](decisions/0002-async-only-client.md)              | Async-only client                              | accepted |
| [0003](decisions/0003-vendored-client-in-hacs-zip.md)    | Vendor `epcube_api` into the HACS zip          | accepted |
| [0004](decisions/0004-one-coordinator-one-snapshot.md)   | One coordinator and one snapshot per cycle     | accepted |
| [0005](decisions/0005-complete-switchmode-writes.md)     | Complete `switchMode` writes from a fresh read | accepted |
| [0006](decisions/0006-strictness.md)                     | Strictness settings                            | accepted |
| [0007](decisions/0007-import-layers.md)                  | Import layers enforced by import-linter        | accepted |
| [0008](decisions/0008-home-assistant-2026-11-floor.md)   | Home Assistant 2026.11 floor: httpx2, probatio | accepted |

## Conventions for docs

- **One home per concept.** A fact lives in exactly one doc; the others link to it.
- **Short and current** beats long and stale. Delete what stops being true.
- **Say why, not just what.** The what is in the code; the why is why the doc exists.
