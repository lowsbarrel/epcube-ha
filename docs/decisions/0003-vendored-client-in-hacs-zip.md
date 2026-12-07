# 0003 Vendor `epcube_api` into the HACS zip

Status: accepted

## Context

The integration imports `epcube_api`, which is not published to PyPI. A bare
copy of `custom_components/epcube/` from the source tree therefore fails to
load in Home Assistant. The client is also useful on its own, with its own CLI,
so it should keep one home in the repo rather than live inside the integration.

## Decision

- The source keeps `epcube_api/` and `custom_components/epcube/` separate.
- `scripts/build-release.sh` builds `epcube.zip`: the integration with
  `epcube_api/` vendored inside it and the absolute `from epcube_api` imports
  rewritten to relative ones. It fails if an absolute import survives, and
  imports the vendored client under the name Home Assistant will use.
- HACS installs releases only (`hide_default_branch` and `zip_release` in
  `hacs.json`), so users always get the built bundle.
- CI builds the bundle on every pull request; the release workflow builds and
  publishes it ([Releasing](../guides/releasing.md#the-release-bundle)).

## Alternatives

- **Publish `epcube-api` to PyPI.** The manifest would declare
  `epcube-api==<version>` and the zip would be the integration folder alone.
  It adds a second release channel to keep in step; if it ever happens, the
  vendoring step disappears.
- **Move the client inside `custom_components/epcube/`.** Self-contained, but
  the client and CLI would then live inside a Home Assistant package and could
  not be used or tested without it.
- **Git submodule or a copy committed twice.** Two homes for one concept.

## Consequences

- The only thing Home Assistant installs from PyPI is `pydantic`; httpx2
  ships with it.
- Integration modules stay flat, and import only `from epcube_api import ...`,
  because the rewrite covers top-level `custom_components/epcube/*.py` only
  ([0007](0007-import-layers.md)).
- Copying `custom_components/epcube/` from the source tree does not work; the
  READMEs and [Installation](../guides/installation.md) say so.
