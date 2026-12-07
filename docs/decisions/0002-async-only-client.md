# 0002 Async-only client

Status: accepted

## Context

An earlier draft had one set of endpoint definitions serving both a sync and an
async client, by returning "the value, or an awaitable of it". It worked at
runtime and was unverifiable at type-check time: no single signature is honestly
typed as both awaitable and not, so the type checker rejected every call site on
one side or the other. Both real consumers, Home Assistant and the `epcube` CLI,
are happy in an event loop.

## Decision

`epcube_api` is async-only and fully typed. `EpCubeAsyncClient` is the one
client; `AsyncTransport` is the one transport, built on httpx2, which Home
Assistant already ships (ADR 0008).

## Alternatives

- **Dual-mode endpoints.** One definition for both worlds, but no honest type
  for it; pyrefly strict ([0006](0006-strictness.md)) would reject it or need
  suppressions everywhere.
- **Sync-only client.** Would block Home Assistant's event loop or force every
  call into an executor.
- **Two parallel clients.** Every endpoint written twice, with two homes for
  one concept.

## Consequences

- Every call site type-checks under the strict preset.
- Scripts that use the client run it under `asyncio.run`, as the README example
  and the CLI do.
- A sync facade could be added later; it would be mechanical
  ([Architecture](../architecture/overview.md#why-the-client-is-async-only)).
