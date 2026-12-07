from __future__ import annotations

from typing import TYPE_CHECKING, overload

from ..models.base import JSON, EpCubeModel
from ..transport import AsyncTransport, Request

if TYPE_CHECKING:
    from collections.abc import Callable


class EndpointGroup:
    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    @overload
    async def _call(self, request: Request, parse: None = None, /) -> JSON: ...
    @overload
    async def _call[T](self, request: Request, parse: Callable[[JSON], T], /) -> T: ...
    async def _call[T](
        self, request: Request, parse: Callable[[JSON], T] | None = None, /
    ) -> JSON | T:
        payload = await self._transport.request(request)
        return payload if parse is None else parse(payload)

    @overload
    async def _get(self, path: str, parse: None = None, /, **params: JSON) -> JSON: ...
    @overload
    async def _get[T](self, path: str, parse: Callable[[JSON], T], /, **params: JSON) -> T: ...
    async def _get[T](
        self, path: str, parse: Callable[[JSON], T] | None = None, /, **params: JSON
    ) -> JSON | T:
        return await self._call(Request("GET", path, params=params), parse)

    async def _post(
        self, path: str, body: dict[str, JSON] | None = None, /, **params: JSON
    ) -> JSON:
        return await self._call(Request("POST", path, params=params or None, json=body))


def parse_list[M: EpCubeModel](model: type[M]) -> Callable[[JSON], list[M]]:
    def _parse(payload: JSON) -> list[M]:
        if not isinstance(payload, list):
            return []
        return [model.model_validate(item) for item in payload]

    return _parse


def parse_model[M: EpCubeModel](model: type[M]) -> Callable[[JSON], M]:
    def _parse(payload: JSON) -> M:
        return model.model_validate(payload or {})

    return _parse
