# Product

What EP Cube is and how to install it lives in [README.md](README.md); how it
is built lives in [docs/](docs/README.md). This file holds only the product
truth and does not restate them.

## Platform

Home Assistant custom integration, installed through HACS or from a release
zip (Home Assistant 2026.11 or later), plus `epcube_api`, an async Python
client with an `epcube` command line.

## Users

- **Home Assistant users who own an EP Cube home battery** and want its power
  flows, energy totals, health and settings in Home Assistant and its Energy
  dashboard.
- **Developers and tinkerers** who script against the EP Cube cloud API with
  the client or the CLI, and extend its route coverage.
- Both have an EP Cube account on one regional cluster (EU, US or JP).

## Product Purpose

Read the undocumented EP Cube cloud API properly, including the parts no other
integration touches (five-minute history, per-string solar telemetry, a
measured battery power reading), and turn it into Home Assistant entities,
controls and services for one EP Cube system. Success: the battery is fully
visible and controllable from Home Assistant, and changing one setting never
resets another.

## Operating Context

- Talks only to the EP Cube cloud for the account's region; no other server,
  no telemetry.
- The access token lives in Home Assistant's config entry; the CLI reads it
  from the environment or a gitignored `.env`.
- The API returns the owner's name, address, GPS coordinates and email on
  several endpoints; the diagnostics download redacts them, raw CLI output
  does not.
- The API is undocumented and may change without notice.

## Capabilities and Constraints

- Live power, measured battery power, per-string solar, Energy dashboard
  sensors, health indicators and redacted diagnostics.
- Controls for operating mode, reserve levels and charge from grid, plus
  services for the tariff calendar and timed battery overrides.
- Every write carries the complete device configuration.
- One coordinator feeds every entity, so adding entities costs no extra
  requests.
- Releases only through HACS; the integration copied from the source tree does
  not load.
- No history before installation: there is no backfill.

## Brand Commitments

- Unofficial, and unaffiliated with EP Cube, Canadian Solar or CSI Solar; never
  imply otherwise.
- The README is in English and Italian ([README.it.md](README.it.md)); the two
  stay in step.
- Licensed under the [MIT License](LICENSE).
