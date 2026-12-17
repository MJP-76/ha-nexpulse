"""Sensor platform for Nexpulse."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfDataRate, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util import dt as dt_util

from .coordinator import NexpulseConfigEntry, NexpulseCoordinator
from .entity import NexpulseEntity


def _round(value: Any) -> float | None:
    """Round a numeric value, keeping None as None."""
    if value is None:
        return None
    return round(float(value), 3)


def _latest(data: dict[str, Any]) -> dict[str, Any]:
    """Return the latest result payload."""
    status = data.get("status") or {}
    latest = status.get("latest")
    return latest if isinstance(latest, dict) else {}


def _stats(data: dict[str, Any]) -> dict[str, Any]:
    """Return the stats payload."""
    stats = data.get("stats")
    return stats if isinstance(stats, dict) else {}


def _stat_attr(data: dict[str, Any], metric: str, name: str) -> Any:
    """Return one aggregate from a stats metric block."""
    block = _stats(data).get(metric)
    if not isinstance(block, dict):
        return None
    value = block.get(name)
    return _round(value) if isinstance(value, (int, float)) else value


def _latest_value(name: str) -> Callable[[dict[str, Any]], float | None]:
    """Build a value function reading a numeric field from the latest result."""

    def _value(data: dict[str, Any]) -> float | None:
        return _round(_latest(data).get(name))

    return _value


def _latest_timestamp(data: dict[str, Any]) -> Any:
    """Return when the latest result finished (or started)."""
    latest = _latest(data)
    raw = latest.get("finished_at") or latest.get("started_at")
    if not raw:
        return None
    return dt_util.parse_datetime(str(raw))


def _latest_result_attributes(data: dict[str, Any]) -> dict[str, Any]:
    """Return detail attributes of the latest result."""
    latest = _latest(data)
    keys = (
        "id",
        "source",
        "trigger",
        "source",
        "status",
        "server_id",
        "server_name",
        "server_location",
        "isp",
        "external_ip",
        "result_url",
        "started_at",
        "finished_at",
        "below_plan",
        "error_code",
        "schedule_id",
    )
    return {key: latest[key] for key in dict.fromkeys(keys) if latest.get(key) is not None}


def _stats_attributes(metric: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Build an attribute function for one stats metric block."""

    def _attributes(data: dict[str, Any]) -> dict[str, Any]:
        attributes: dict[str, Any] = {"range": data.get("stats_range")}
        for name in ("avg", "min", "max", "median"):
            value = _stat_attr(data, metric, name)
            if value is not None:
                attributes[name] = value
        return attributes

    return _attributes


def _tests_attributes(data: dict[str, Any]) -> dict[str, Any]:
    """Return attributes for the test count sensor."""
    stats = _stats(data)
    attributes: dict[str, Any] = {"range": data.get("stats_range")}
    for key in ("ok", "failed", "below_plan"):
        if stats.get(key) is not None:
            attributes[key] = stats[key]
    return attributes


def _tests_value(data: dict[str, Any]) -> int | None:
    """Return the number of tests in the stats range."""
    value = _stats(data).get("tests")
    return int(value) if value is not None else None


@dataclass(frozen=True, kw_only=True)
class NexpulseSensorDescription(SensorEntityDescription):
    """Describes a Nexpulse sensor."""

    value_fn: Callable[[dict[str, Any]], Any]
    attr_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


SENSORS: tuple[NexpulseSensorDescription, ...] = (
    NexpulseSensorDescription(
        key="latest_download",
        translation_key="latest_download",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("download_mbps"),
    ),
    NexpulseSensorDescription(
        key="latest_upload",
        translation_key="latest_upload",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("upload_mbps"),
    ),
    NexpulseSensorDescription(
        key="latest_ping",
        translation_key="latest_ping",
        icon="mdi:timer-sand",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("ping_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_jitter",
        translation_key="latest_jitter",
        icon="mdi:pulse",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("jitter_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_ping_low",
        translation_key="latest_ping_low",
        icon="mdi:arrow-collapse-down",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("ping_low_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_ping_high",
        translation_key="latest_ping_high",
        icon="mdi:arrow-collapse-up",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("ping_high_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_packet_loss",
        translation_key="latest_packet_loss",
        icon="mdi:percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("packet_loss"),
    ),
    NexpulseSensorDescription(
        key="latest_loaded_down",
        translation_key="latest_loaded_down",
        icon="mdi:timer-plus-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("loaded_down_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_loaded_up",
        translation_key="latest_loaded_up",
        icon="mdi:timer-plus-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_latest_value("loaded_up_ms"),
    ),
    NexpulseSensorDescription(
        key="latest_timestamp",
        translation_key="latest_timestamp",
        icon="mdi:clock-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_latest_timestamp,
    ),
    NexpulseSensorDescription(
        key="latest_result",
        translation_key="latest_result",
        icon="mdi:information-outline",
        value_fn=lambda data: _latest(data).get("status"),
        attr_fn=_latest_result_attributes,
    ),
    NexpulseSensorDescription(
        key="stats_download_avg",
        translation_key="stats_download_avg",
        icon="mdi:download-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _stat_attr(data, "download_mbps", "avg"),
        attr_fn=_stats_attributes("download_mbps"),
    ),
    NexpulseSensorDescription(
        key="stats_upload_avg",
        translation_key="stats_upload_avg",
        icon="mdi:upload-network",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _stat_attr(data, "upload_mbps", "avg"),
        attr_fn=_stats_attributes("upload_mbps"),
    ),
    NexpulseSensorDescription(
        key="stats_ping_avg",
        translation_key="stats_ping_avg",
        icon="mdi:timer-sand",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _stat_attr(data, "ping_ms", "avg"),
        attr_fn=_stats_attributes("ping_ms"),
    ),
    NexpulseSensorDescription(
        key="stats_jitter_avg",
        translation_key="stats_jitter_avg",
        icon="mdi:pulse",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: _stat_attr(data, "jitter_ms", "avg"),
        attr_fn=_stats_attributes("jitter_ms"),
    ),
    NexpulseSensorDescription(
        key="stats_tests",
        translation_key="stats_tests",
        icon="mdi:counter",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_tests_value,
        attr_fn=_tests_attributes,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NexpulseConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Nexpulse sensors."""
    coordinator: NexpulseCoordinator = entry.runtime_data
    async_add_entities(
        NexpulseSensor(coordinator, entry, description)
        for description in SENSORS
    )


class NexpulseSensor(NexpulseEntity, SensorEntity):
    """A sensor backed by the Nexpulse coordinator."""

    entity_description: NexpulseSensorDescription

    def __init__(
        self,
        coordinator: NexpulseCoordinator,
        entry: NexpulseConfigEntry,
        description: NexpulseSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes, if the description provides them."""
        if self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.coordinator.data) or None
