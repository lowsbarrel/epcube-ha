# 0007 Import layers enforced by import-linter

Status: accepted

## Context

Every read follows one shape: entity, coordinator, `client.snapshot()`,
endpoint wrapper, `AsyncTransport`, pydantic model. Retries and error mapping
live only in `transport.py`, and endpoint wrappers stay thin. The client is
useful without Home Assistant, and the release script rewrites only
`from epcube_api` imports in top-level integration modules
([0003](0003-vendored-client-in-hacs-zip.md)). Review alone does not keep an
import from quietly crossing those lines.

## Decision

Four import-linter contracts in `pyproject.toml`, run by `lint-imports` in
`scripts/verify.sh`, the pre-push hook and CI:

- **Client layers**, top to bottom: `cli`, then `client` and `auth`
  (independent of each other), `endpoints`, `transport`, `models`, then `const`
  and `exceptions`.
- **Integration layers** inside `custom_components.epcube`: the platforms and
  entry points (`sensor`, `binary_sensor`, `number`, `select`, `switch`,
  `diagnostics`, `config_flow`, `services`), then `entity`, then
  `coordinator`, `override` and `battery`, then `const`.
- **The client stays free of Home Assistant**: `epcube_api` may not import
  `homeassistant` or `custom_components`.
- **The integration uses the client's public surface**: it imports from
  `epcube_api` itself, never from its submodules.

## Alternatives

- **Rules in `AGENTS.md` only.** Cheap, but nothing fails when one is broken.
- **A hand-written check in `check-invariants.py`.** Possible with `ast`, but a
  second implementation of what import-linter already does.
- **Split the client into its own repo.** Enforces the boundary by packaging,
  at the cost of the vendoring and versioning it would add.

## Consequences

- A transport concern cannot leak into a model, and an endpoint cannot reach
  the CLI.
- The client can be used and tested without Home Assistant installed.
- Anything the integration needs from the client is exported from
  `epcube_api/__init__.py`, which keeps the release rewrite trivial.
- Adding a module means placing it in a layer; one that fits nowhere is a sign
  the layering needs an ADR.
