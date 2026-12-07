from __future__ import annotations

from typing import TYPE_CHECKING

from .base import EndpointGroup

if TYPE_CHECKING:
    from ..models.base import JSON


class VppEndpoints(EndpointGroup):
    async def user_info(self) -> JSON:
        return await self._get("vpp/userInfo")

    async def programs(self) -> JSON:
        return await self._get("vpp/allPrograms")

    async def site_programs(self, site_id: str | None = None) -> JSON:
        return await self._get("vpp/site/programs", siteId=site_id)

    async def enrollments(self) -> JSON:
        return await self._get("vpp/enrollments")

    async def enrollment_status(self) -> JSON:
        return await self._get("vpp/globalEnrollmentStatus")

    async def events(self) -> JSON:
        return await self._get("vpp/events")

    async def global_soc(self) -> JSON:
        return await self._get("vpp/flip/getGlobalSoc")


class SmartBreakerEndpoints(EndpointGroup):
    async def graph(self, dev_id: str, **params: JSON) -> JSON:
        return await self._get("smartBreaker/queryDataGraph", devId=dev_id, **params)

    async def add(self, **body: JSON) -> JSON:
        return await self._post("smartBreaker/addDevice", body)

    async def update(self, **body: JSON) -> JSON:
        return await self._post("smartBreaker/updateDevice", body)

    async def save_settings(self, **body: JSON) -> JSON:
        return await self._post("smartBreaker/saveSettingData", body)


class MessageEndpoints(EndpointGroup):
    async def list(self, **params: JSON) -> JSON:
        return await self._get("message/messageList", **params)

    async def types(self) -> JSON:
        return await self._get("message/messageTypeInfo")

    async def read_all(self) -> JSON:
        return await self._post("message/readAll")

    async def set_push(self, *, enabled: bool) -> JSON:
        return await self._post("message/changeMsgPushStatus", {"status": "1" if enabled else "0"})


class SupportEndpoints(EndpointGroup):
    async def help_list(self, **params: JSON) -> JSON:
        return await self._get("help/helpList", **params)

    async def help_detail(self, help_id: str) -> JSON:
        return await self._get("help/helpDetail", id=help_id)

    async def install_log(self, **params: JSON) -> JSON:
        return await self._get("installLog/queryInstallLogInfo", **params)

    async def weather(self, **params: JSON) -> JSON:
        return await self._get("weatherApi/weather/getWeather", **params)
