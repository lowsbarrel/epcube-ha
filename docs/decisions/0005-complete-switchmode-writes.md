# 0005 Complete `switchMode` writes from a fresh read

Status: accepted

## Context

`device/switchMode` writes the operating mode, the reserve levels and the tariff
calendar, and it treats a field that is absent from the payload as "reset this
to default".
Sending `{"devId": ..., "workStatus": "3"}` to switch to backup mode also wipes
the tariff calendar and both reserve levels. The API accepts writes it ignores
too: `allowChargingXiaGrid` is read-only on the hardware tested, yet every
attempt returned HTTP 200
([API endpoints](../architecture/api-endpoints.md#known-write-limitation)).

## Decision

- A write is a model, never a dict. `SwitchModeRequest` declares every field
  the endpoint understands, each with a non-`None` default, so serialisation
  drops none of them (`evChargerReserveSoc` aside, which is sent only for
  time-of-use).
- It is built only by `SwitchModeRequest.from_config(...)` from a fresh
  `ModeConfig` read, and changed with `.with_changes(...)`, which carries the
  rest through untouched.
- Time-of-use calendars are written with
  `client.device.set_tou_schedule(...)`; a window list left as `None` keeps its
  current value and an empty list clears it deliberately.
- Home Assistant writes go through one locked `EpCubeCoordinator.async_write`,
  which holds the lock across the read, the write and the refresh.
- A write the device may refuse is read back, and the integration raises if the
  device did not take it.

## Alternatives

- **Patch only the changed field.** The natural REST shape, and exactly the
  shape this endpoint punishes.
- **Cache the last read and write from it.** Saves a request, but writes back
  whatever another client (the app, another service call) changed in between.
- **Hand-built dicts with a helper that fills the rest.** A partial payload
  stays expressible, and the next field the helper forgets is wiped silently.

## Consequences

- A partial payload is not expressible, and a test asserts that even an empty
  config produces a complete one ([Testing](../guides/testing.md#the-offline-suite)).
- Every write costs one extra read.
- Adding a field to `SwitchModeRequest` without a default is a bug; `AGENTS.md`
  lists it as an invariant.
- Two services cannot interleave on the same device.
