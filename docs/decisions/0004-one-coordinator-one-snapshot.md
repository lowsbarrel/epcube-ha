# 0004 One coordinator and one snapshot per cycle

Status: accepted

## Context

An EP Cube system is read through a cloud API, several endpoints per refresh.
Some reads are cheap and change every minute (live, mode, PV); others are heavy
and change little (device details, outages, totals, the five-minute series).
Supplementary endpoints are less reliable than the live read, and entities
bound to them should not take the live data down when they fail.

## Decision

- `EpCubeCoordinator` is the only thing that reads. Each cycle it calls
  `client.snapshot(...)` once and stores one `Snapshot`; every entity reads from
  it and no entity issues its own request.
- Two cadences: the live tier every update interval, the heavy reads on a
  slower statistics loop. Between runs of that loop the coordinator carries the
  slow sections forward (`_carry_slow_sections`).
- Only the live read may fail a snapshot. A supplementary read that fails
  records into `Snapshot.errors`, and entities bound to that section go
  unavailable rather than reporting a stale value as current.
- Writes go through the same coordinator (`async_write`), under one lock
  ([0005](0005-complete-switchmode-writes.md)).

## Alternatives

- **One request per entity.** Simple per entity, but the request count grows
  with every entity added, and entities could disagree about the same moment.
- **One coordinator per endpoint.** Finer cadences, but several refresh loops
  to keep consistent and no single picture of a cycle for writes and
  diagnostics.
- **Fail the cycle on any read error.** One slow statistics route would blank
  the live data.

## Consequences

- Adding an entity costs no extra requests.
- Diagnostics can show which sections were degraded in a cycle.
- Values with several sources (battery power, solar power) are chosen once per
  snapshot and the entity names its source in a `source` attribute
  ([Architecture](../architecture/overview.md#the-integration)).
