from __future__ import annotations

from datetime import date

import pytest

from epcube_api import EnergySeries, LiveSnapshot, Scope, SeriesReading
from epcube_api.models.snapshot import Snapshot


def test_live_mode_is_none_for_an_unknown_value() -> None:
    assert LiveSnapshot.model_validate({"workStatus": "9"}).mode is None
    assert LiveSnapshot.model_validate({}).mode is None


def test_load_and_battery_power_need_their_inputs() -> None:
    empty = LiveSnapshot.model_validate({})
    assert empty.load_power is None
    assert empty.battery_power is None

    partial = LiveSnapshot.model_validate({"backUpPower": 100})
    assert partial.load_power == 1000
    assert partial.battery_power is None

    full = LiveSnapshot.model_validate(
        {"solarPower": 1000, "gridPower": 0, "backUpPower": 100, "nonBackUpPower": 50}
    )
    assert full.load_power == 1500
    assert full.battery_power == 8500


def test_live_power_agrees_with_the_series_for_the_same_instant() -> None:
    # Both payloads were read from one system at 13:05 on 2026-12-26.
    live = LiveSnapshot.model_validate({"solarPower": 422, "gridPower": 0, "backUpPower": 224})
    series = SeriesReading.model_validate({"solarPower": 4.22, "gridPower": 0, "backUpPower": 2.24})
    assert live.solar_power == pytest.approx(series.solar_power_w)
    assert live.load_power == pytest.approx(series.load_power_w)


def test_load_electricity_sums_backup_and_non_backup() -> None:
    assert LiveSnapshot.model_validate({}).load_electricity is None
    # One circuit present is enough; the absent one counts as zero.
    assert LiveSnapshot.model_validate({"backUpElectricity": 7.06}).load_electricity == 7.06
    full = LiveSnapshot.model_validate({"backUpElectricity": 7.06, "nonBackUpElectricity": 1.2})
    assert full.load_electricity == pytest.approx(8.26)


def test_snapshot_ignores_a_series_whose_latest_point_lacks_the_value() -> None:
    series = EnergySeries.from_api(
        [{"nodeName": "10:00", "scopeType": "1", "nodeVo": {"id": "1", "batterySoc": 50}}],
        scope=Scope.DAY,
        queried=date(2026, 9, 2),
    )
    snap = Snapshot(
        dev_id="1",
        live=LiveSnapshot.model_validate({"solarPower": 100, "gridPower": 0, "backUpPower": 10}),
        series=series,
    )
    assert snap.battery_power_w == 900
    assert snap.solar_power_w == 1000
