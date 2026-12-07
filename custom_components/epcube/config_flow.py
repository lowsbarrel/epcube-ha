from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, override

import probatio
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_TOKEN
from homeassistant.core import callback
from homeassistant.helpers.httpx_client import get_async_client
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from epcube_api import (
    EpCubeAsyncClient,
    EpCubeAuthError,
    EpCubeConnectionError,
    EpCubeError,
    EpCubeLoginError,
    Region,
)

from .const import (
    CONF_ENABLE_SERIES,
    CONF_ENABLE_STATISTICS,
    CONF_REGION,
    CONF_SCAN_INTERVAL,
    CONF_SN,
    CONF_STATISTICS_INTERVAL,
    DEFAULT_ENABLE_SERIES,
    DEFAULT_ENABLE_STATISTICS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STATISTICS_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MAX_STATISTICS_INTERVAL,
    MIN_SCAN_INTERVAL,
    MIN_STATISTICS_INTERVAL,
)

if TYPE_CHECKING:
    from .coordinator import EpCubeConfigEntry

_LOGGER = logging.getLogger(__name__)

REGION_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        # hassfest requires [a-z0-9-_]+ translation keys; Region.parse() takes either case.
        options=[region.value.lower() for region in Region],
        mode=SelectSelectorMode.DROPDOWN,
        translation_key="region",
    )
)

STEP_TOKEN_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_REGION, default=Region.EU.value.lower()): REGION_SELECTOR,
        probatio.Required(CONF_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)

STEP_CREDENTIALS_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_REGION, default=Region.EU.value.lower()): REGION_SELECTOR,
        probatio.Required("email"): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)),
        probatio.Required("password"): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


def _login_available() -> bool:
    try:
        import cv2  # noqa: F401, PLC0415
        from Crypto.Cipher import AES  # noqa: F401, PLC0415
        from PIL import Image  # noqa: F401, PLC0415
    except ImportError:
        return False
    return True


class EpCubeConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @override
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if not await self.hass.async_add_executor_job(_login_available):
            return await self.async_step_token()
        return self.async_show_menu(step_id="user", menu_options=["token", "credentials"])

    async def async_step_token(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            result = await self._validate(user_input[CONF_REGION], user_input[CONF_TOKEN], errors)
            if result is not None:
                return result
        return self.async_show_form(step_id="token", data_schema=STEP_TOKEN_SCHEMA, errors=errors)

    async def async_step_credentials(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            client = EpCubeAsyncClient(
                region=user_input[CONF_REGION],
                http_client=get_async_client(self.hass),
            )
            try:
                token = await client.login(user_input["email"], user_input["password"])
            except EpCubeLoginError:
                errors["base"] = "invalid_auth"
            except EpCubeConnectionError:
                errors["base"] = "cannot_connect"
            except EpCubeError as err:
                _LOGGER.debug("login failed: %s", err)
                errors["base"] = "captcha_failed"
            else:
                result = await self._validate(user_input[CONF_REGION], token, errors)
                if result is not None:
                    return result
        return self.async_show_form(
            step_id="credentials", data_schema=STEP_CREDENTIALS_SCHEMA, errors=errors
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:  # noqa: ARG002
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_TOKEN]
            client = EpCubeAsyncClient(
                region=entry.data[CONF_REGION],
                token=token,
                http_client=get_async_client(self.hass),
            )
            try:
                await client.account.base()
            except EpCubeAuthError:
                errors["base"] = "invalid_auth"
            except EpCubeError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: token})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_TOKEN): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    )
                }
            ),
            description_placeholders={"region": Region.parse(entry.data[CONF_REGION]).value},
            errors=errors,
        )

    async def _validate(
        self, region: str, token: str, errors: dict[str, str]
    ) -> ConfigFlowResult | None:
        client = EpCubeAsyncClient(
            region=region, token=token, http_client=get_async_client(self.hass)
        )
        try:
            account = await client.account.base()
            serial = account.def_dev_sg_sn
            if not serial:
                errors["base"] = "no_device"
                return None
            await client.device.home_info(serial)
        except EpCubeAuthError:
            # A region mismatch is indistinguishable from an expired token; the message names both.
            errors["base"] = "invalid_auth"
            return None
        except EpCubeError as err:
            _LOGGER.debug("validation failed: %s", err)
            errors["base"] = "cannot_connect"
            return None

        await self.async_set_unique_id(serial)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"EP Cube {serial[-6:]}",
            data={
                CONF_REGION: region,
                CONF_TOKEN: token,
                CONF_SN: serial,
            },
        )

    @staticmethod
    @callback
    @override
    def async_get_options_flow(config_entry: EpCubeConfigEntry) -> OptionsFlow:
        return EpCubeOptionsFlow()


class EpCubeOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_SCAN_INTERVAL,
                        default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=5,
                            unit_of_measurement="s",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    probatio.Required(
                        CONF_STATISTICS_INTERVAL,
                        default=options.get(CONF_STATISTICS_INTERVAL, DEFAULT_STATISTICS_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_STATISTICS_INTERVAL,
                            max=MAX_STATISTICS_INTERVAL,
                            step=60,
                            unit_of_measurement="s",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    probatio.Required(
                        CONF_ENABLE_SERIES,
                        default=options.get(CONF_ENABLE_SERIES, DEFAULT_ENABLE_SERIES),
                    ): BooleanSelector(),
                    probatio.Required(
                        CONF_ENABLE_STATISTICS,
                        default=options.get(CONF_ENABLE_STATISTICS, DEFAULT_ENABLE_STATISTICS),
                    ): BooleanSelector(),
                }
            ),
        )
