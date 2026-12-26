from __future__ import annotations

import io
import json
import sys
from functools import partial
from typing import TYPE_CHECKING, Never

import httpx2
import pytest

from epcube_api import cli
from epcube_api.client import EpCubeAsyncClient

from .conftest import SN, Recorder
from .test_auth import Login

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # cli reads .env from the cwd, which holds a real token here; redirect it.
    monkeypatch.setattr(cli, "ENV_FILE", tmp_path / ".env")
    for name in (
        "EPCUBE_TOKEN",
        "EPCUBE_EMAIL",
        "EPCUBE_PASSWORD",
        "EPCUBE_REGION",
        "EPCUBE_SN",
    ):
        monkeypatch.delenv(name, raising=False)
    return tmp_path / ".env"


@pytest.fixture
def wired(monkeypatch: pytest.MonkeyPatch, recorder: Recorder) -> Recorder:
    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(recorder.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    return recorder


def run(*argv: str) -> int:
    return cli.main(list(argv))


def test_load_env_parses_and_ignores_noise(isolated_env: Path) -> None:
    isolated_env.write_text(
        "# a comment\n\nEPCUBE_TOKEN=\"quoted\"\nEPCUBE_REGION=EU\nnot a pair\nEPCUBE_SN='single'",
        encoding="utf-8",
    )
    values = cli.load_env()
    assert values == {
        "EPCUBE_TOKEN": "quoted",
        "EPCUBE_REGION": "EU",
        "EPCUBE_SN": "single",
    }


def test_load_env_without_a_file() -> None:
    assert cli.load_env() == {}


def test_setting_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    env = {"KEY": "from-dotenv"}
    assert cli.setting("KEY", "from-cli", env) == "from-cli"
    assert cli.setting("KEY", None, env) == "from-dotenv"
    monkeypatch.setenv("KEY", "from-environ")
    assert cli.setting("KEY", None, env) == "from-environ"
    assert cli.setting("MISSING", None, {}, "fallback") == "fallback"


def test_save_token_replaces_only_the_token_line(isolated_env: Path) -> None:
    isolated_env.write_text("EPCUBE_REGION=EU\nEPCUBE_TOKEN=old\nEPCUBE_SN=123\n", encoding="utf-8")
    cli.save_token("new")
    written = isolated_env.read_text(encoding="utf-8")
    assert 'EPCUBE_TOKEN="new"' in written
    assert "EPCUBE_TOKEN=old" not in written
    assert "EPCUBE_REGION=EU" in written
    assert "EPCUBE_SN=123" in written


def test_save_token_creates_the_file(isolated_env: Path) -> None:
    cli.save_token("fresh")
    assert 'EPCUBE_TOKEN="fresh"' in isolated_env.read_text(encoding="utf-8")


@pytest.mark.usefixtures("wired")
def test_status(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "status") == 0
    out = capsys.readouterr().out
    assert "EP Cube" in out
    assert "battery" in out
    assert "pv string 1" in out
    assert "wifi" in out
    assert "outages logged" in out


@pytest.mark.usefixtures("wired")
def test_status_reports_the_solar_source_consistently(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "status") == 0
    out = capsys.readouterr().out
    summary = next(line for line in out.splitlines() if "SoC" in line)
    detail = next(line for line in out.splitlines() if line.strip().startswith("solar "))
    assert "610" in summary  # from the series, not live.solar_power (510)
    assert "610" in detail
    assert "(series)" in detail


@pytest.mark.usefixtures("wired")
def test_status_as_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "--json", "status") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dev_id"]
    assert payload["live"]["battery_soc"] == 86


@pytest.mark.usefixtures("wired")
def test_status_without_the_series(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "status", "--no-series") == 0
    out = capsys.readouterr().out
    assert "(derived)" in out


def test_status_reports_degraded_sections(
    monkeypatch: pytest.MonkeyPatch, recorder: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    recorder.overrides["device/netWorkInfo"] = httpx2.Response(500, json={"message": "no"})

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(recorder.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client, max_attempts=1)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    assert run("--token", "t", "--sn", SN, "status") == 0
    assert "degraded sections" in capsys.readouterr().out


@pytest.mark.usefixtures("wired")
def test_series(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "series") == 0
    out = capsys.readouterr().out
    assert "day series" in out
    assert "five minutes" in out


@pytest.mark.usefixtures("wired")
def test_series_with_an_explicit_date_and_scope(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        run("--token", "t", "--sn", SN, "series", "--scope", "month", "--date", "2026-09-02") == 0
    )
    assert "month series" in capsys.readouterr().out


@pytest.mark.usefixtures("wired")
def test_series_as_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "--json", "series") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["scope"] == 1
    assert payload["points"]


@pytest.mark.usefixtures("wired")
def test_series_with_a_non_watt_field_draws_no_bars(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "series", "--field", "battery_soc") == 0
    assert "█" not in capsys.readouterr().out


@pytest.mark.usefixtures("wired")
def test_pv(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "pv") == 0
    out = capsys.readouterr().out
    assert "PV1 (active)" in out
    assert "PV3 (idle)" in out
    assert "total" in out


@pytest.mark.usefixtures("wired")
def test_pv_as_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "--sn", SN, "--json", "pv") == 0
    assert len(json.loads(capsys.readouterr().out)["strings"]) == 4


@pytest.mark.usefixtures("wired")
def test_probe_success(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "probe", "device/netWorkInfo", "--param", "devId=1234") == 0
    assert "OK" in capsys.readouterr().out


@pytest.mark.usefixtures("wired")
def test_probe_failure_exits_nonzero(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "probe", "device/nope") == 1
    assert "FAIL" in capsys.readouterr().out


def test_routes_lists_the_surface(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("routes") == 0
    out = capsys.readouterr().out
    assert "routes discovered in the app" in out
    assert "device/homeDeviceInfo" in out
    assert "client.device.home_info" in out


def test_routes_can_filter(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("routes", "--group", "vpp", "--wrapped") == 0
    out = capsys.readouterr().out
    assert "vpp/" in out
    assert "device/homeDeviceInfo" not in out


def test_login_without_credentials(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("login") == 1
    assert "need an email and password" in capsys.readouterr().out


def test_login_saves_the_token(
    monkeypatch: pytest.MonkeyPatch, isolated_env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script = Login()

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(script.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    assert run("login", "--email", "a@b.c", "--password", "pw", "--save") == 0
    out = capsys.readouterr().out
    assert "signing in" in out
    assert "saved to" in out
    assert 'EPCUBE_TOKEN="issued-token"' in isolated_env.read_text(encoding="utf-8")


def test_login_prints_the_token_when_not_saving(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = Login()

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(script.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    assert run("login", "--email", "a@b.c", "--password", "pw") == 0
    assert "issued-token" in capsys.readouterr().out


def test_an_api_error_becomes_exit_1(
    monkeypatch: pytest.MonkeyPatch, recorder: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    recorder.overrides["user/user/base"] = httpx2.Response(401, json={"message": "stale"})

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(recorder.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    assert run("--token", "stale", "status") == 1
    assert "error:" in capsys.readouterr().out


def test_an_interrupt_becomes_exit_130(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_argv: list[str] | None = None) -> Never:
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "load_env", boom)
    assert cli.main(["routes"]) == 130


def test_output_is_utf8_even_on_a_windows_pipe(monkeypatch: pytest.MonkeyPatch) -> None:
    pipe = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", pipe)
    assert cli.main(["routes"]) == 0
    pipe.flush()
    assert pipe.encoding == "utf-8"
    assert "·" in pipe.buffer.getvalue().decode("utf-8")


def test_a_stream_without_reconfigure_is_left_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert cli.main(["routes"]) == 0


def test_no_command_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        cli.main([])


def test_a_bad_region_becomes_exit_1(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("EPCUBE_REGION", "MARS")
    assert run("--token", "t", "status") == 1
    assert "unknown region" in capsys.readouterr().out


def test_a_malformed_param_becomes_exit_1(capsys: pytest.CaptureFixture[str]) -> None:
    assert run("--token", "t", "probe", "device/x", "--param", "devId") == 1
    assert "error:" in capsys.readouterr().out


def test_a_bad_date_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        run("--token", "t", "series", "--date", "2026-13-01")


def test_status_with_every_optional_section_missing(
    monkeypatch: pytest.MonkeyPatch, recorder: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    for route in (
        "device/getSwitchMode",
        "device/userDeviceInfo",
        "device/getSolarPvPower",
        "device/netWorkInfo",
        "device/queryDataElectricityV2",
        "device/getDevPowerCutLog",
        "device/deviceList",
        "device/queryDataGraphV2",
    ):
        recorder.overrides[route] = httpx2.Response(500, json={"message": "down"})
    recorder.overrides["device/homeDeviceInfo"] = httpx2.Response(
        200, json={"status": 200, "data": {"devId": "1234"}}
    )

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(recorder.handler))
    factory = partial(EpCubeAsyncClient, http_client=http_client, max_attempts=1)
    monkeypatch.setattr(cli, "EpCubeAsyncClient", factory)
    assert run("--token", "t", "--sn", SN, "status") == 0

    out = capsys.readouterr().out
    assert "EP Cube 1234" in out
    assert "degraded sections" in out

    report = out.split("degraded sections")[0]
    for absent in ("battery power", "solar ", "mode ", "model", "pv string", "wifi", "today"):
        assert absent not in report
