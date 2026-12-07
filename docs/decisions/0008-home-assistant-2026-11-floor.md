# 0008 Home Assistant 2026.11 floor: httpx2 and probatio

Status: accepted

## Context

Home Assistant 2026.11 replaced httpx with httpx2 (`get_async_client` returns
an `httpx2.AsyncClient`) and voluptuous with probatio in its config
validation. It no longer installs httpx, and the HACS bundle asks Home
Assistant for `pydantic` only ([0003](0003-vendored-client-in-hacs-zip.md)),
so a client built on httpx fails to import there. The dev environment pinned
Home Assistant 2026.8, whose `pillow==12.3.0` pin carries HIGH and CRITICAL
advisories that trivy rejects; pillow 13 arrives with Home Assistant 2026.11.

## Decision

- `epcube_api` is built on httpx2, the client Home Assistant hands to
  integrations, and the CLI uses the same library.
- Service and config flow schemas use probatio, as Home Assistant core does.
- `hacs.json` requires Home Assistant 2026.11.0; the dev dependency is
  `homeassistant>=2026.11.0`, so pyrefly checks against the types users run.

## Alternatives

- **Support both httpx and httpx2.** Two transports for one wire protocol,
  every test twice, and pyrefly can only check one Home Assistant at a time.
- **Ship httpx as a bundle requirement.** Keeps older Home Assistant working,
  but leaves a second HTTP stack beside Home Assistant's shared client and
  keeps the dev pin with the vulnerable pillow.

## Consequences

- Home Assistant 2026.3 to 2026.10 no longer get updates through HACS; their
  last release is 0.2.2.
- respx is gone: the suite already runs on `httpx2.MockTransport`.
