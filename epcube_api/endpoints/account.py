from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import Account
from ..transport import Request
from .base import EndpointGroup, parse_model

if TYPE_CHECKING:
    from ..models.base import JSON


class AccountEndpoints(EndpointGroup):
    async def base(self) -> Account:
        return await self._get("user/user/base", parse_model(Account))

    async def firmware_info(self) -> JSON:
        return await self._get("user/user/queryFirmwareInfo")

    async def service_data(self) -> JSON:
        return await self._get("user/user/serviceData")

    async def set_language(self, language: str) -> JSON:
        return await self._post("user/user/saveUserLanguage", {"language": language})

    async def edit_profile(self, **fields: JSON) -> JSON:
        return await self._post("user/user/editUserInfo", fields)

    async def change_password(self, old_password: str, new_password: str) -> JSON:
        return await self._post(
            "user/user/changePwdByOld",
            {"oldPassword": old_password, "newPassword": new_password},
        )


class PublicEndpoints(EndpointGroup):
    async def captcha(self, client_uid: str) -> JSON:
        return await self._call_public("open/common/captcha/get", {"clientUid": client_uid})

    async def verify_captcha(self, client_uid: str, token: str, point_json: str) -> JSON:
        return await self._call_public(
            "open/common/captcha/check",
            {"clientUid": client_uid, "token": token, "pointJson": point_json},
        )

    async def login(self, username: str, password: str, captcha_verification: str) -> JSON:
        return await self._call_public(
            "open/common/login",
            {
                "userName": username,
                "password": password,
                "captchaVerification": captcha_verification,
            },
        )

    async def request_email_code(self, email: str) -> JSON:
        return await self._call_public("open/common/getEmailCode", {"email": email})

    async def app_version(self) -> JSON:
        return await self._call_public("open/version/update", {})

    async def _call_public(self, path: str, body: dict[str, JSON]) -> JSON:
        return await self._call(Request("POST", path, json=body, auth=False))
