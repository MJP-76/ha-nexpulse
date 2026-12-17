# Nexpulse for Home Assistant

Custom integration for [nexpulse](https://github.com/DerKezorm/nexpulse), the self-hosted homelab speed test tracker. It reads results and statistics from the nexpulse REST API v1 and can start a new test from Home Assistant.

[![Hassfest](https://github.com/MJP-76/ha-nexpulse/actions/workflows/hassfest.yml/badge.svg)](https://github.com/MJP-76/ha-nexpulse/actions/workflows/hassfest.yml)
[![HACS Validation](https://github.com/MJP-76/ha-nexpulse/actions/workflows/hacs.yml/badge.svg)](https://github.com/MJP-76/ha-nexpulse/actions/workflows/hacs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Features

- **Latest result sensors**: download, upload, ping, jitter, ping low/high, packet loss, latency under load (download/upload), last test timestamp, and a latest result sensor with server, ISP, source, trigger, plan status and more as attributes.
- **Statistics sensors** over a configurable range (`24h`, `7d`, `30d`, `90d`, `all`): average download, upload, ping and jitter with min/max/median attributes, plus test counts (total, ok, failed, below plan).
- **Test running binary sensor** with live progress attributes (phase, server, current throughput) while a test is in progress. Polling switches to every 5 seconds while a test is running.
- **Start test button** using a configurable source (`cloudflare`, `librespeed`, `ookla`, `iperf3`) and an optional server ID. The button is created only when the API key has `run` scope.
- **UI config flow** with URL + API key validation, reauthentication flow, and an options flow for poll interval, stats range, test source and server ID.
- Only depends on `aiohttp`, which Home Assistant already ships.

## Requirements

- A running nexpulse instance reachable from Home Assistant.
- An API key created in nexpulse under **Settings > Access and API**:
  - a **read** key for the sensors;
  - a **run** key if you also want the **Start test** button.

## Installation

### HACS

1. Open HACS in Home Assistant.
2. Open the three-dot menu and choose **Custom repositories**.
3. Add `https://github.com/MJP-76/ha-nexpulse` with category **Integration**.
4. Install **Nexpulse** and restart Home Assistant.

### Manual

Copy `custom_components/nexpulse` into your Home Assistant `config/custom_components/` folder and restart Home Assistant.

## Configuration

1. Go to **Settings > Devices & Services > Add Integration** and search for **Nexpulse**.
2. Enter the base URL of your nexpulse instance, for example `http://192.168.1.50:8440`, and the API key.
3. Optionally open the integration's **Configure** dialog to change:
   - **Poll interval**: seconds between polls (default 300, minimum 30).
   - **Statistics range**: range used for the average and test count sensors (default `7d`).
   - **Default test source**: source used by the Start test button (default `cloudflare`).
   - **Server ID**: optional server ID passed when starting a test.

## Entities

Entity IDs use the device name `Nexpulse`, for example `sensor.nexpulse_latest_download`.

| Entity | Unit | Description |
| --- | --- | --- |
| `sensor.nexpulse_latest_download` | Mbit/s | Download speed of the latest successful test |
| `sensor.nexpulse_latest_upload` | Mbit/s | Upload speed of the latest successful test |
| `sensor.nexpulse_latest_ping` | ms | Ping of the latest successful test |
| `sensor.nexpulse_latest_jitter` | ms | Jitter of the latest successful test |
| `sensor.nexpulse_latest_ping_low` | ms | Lowest ping |
| `sensor.nexpulse_latest_ping_high` | ms | Highest ping |
| `sensor.nexpulse_latest_packet_loss` | % | Packet loss, where the source measures it |
| `sensor.nexpulse_latest_loaded_down` | ms | Download latency under load |
| `sensor.nexpulse_latest_loaded_up` | ms | Upload latency under load |
| `sensor.nexpulse_latest_timestamp` | timestamp | When the latest test finished |
| `sensor.nexpulse_latest_result` | | Status of the latest result, with source, server, ISP, below-plan and more as attributes |
| `sensor.nexpulse_stats_download_avg` | Mbit/s | Average download over the configured range |
| `sensor.nexpulse_stats_upload_avg` | Mbit/s | Average upload over the configured range |
| `sensor.nexpulse_stats_ping_avg` | ms | Average ping over the configured range |
| `sensor.nexpulse_stats_jitter_avg` | ms | Average jitter over the configured range |
| `sensor.nexpulse_stats_tests` | | Number of tests in the configured range, with ok/failed/below-plan attributes |
| `binary_sensor.nexpulse_test_running` | | On while a test is running, with live progress attributes |
| `button.nexpulse_start_test` | | Starts a test (only with a run-scoped API key) |

## Example automation

Notify when a test finishes below the provider's plan:

```yaml
automation:
  - alias: Nexpulse below plan alert
    triggers:
      - trigger: state
        entity_id: sensor.nexpulse_latest_timestamp
    conditions:
      - condition: template
        value_template: "{{ state_attr('sensor.nexpulse_latest_result', 'below_plan') }}"
    actions:
      - action: notify.notify
        data:
          message: "Speed test below plan: {{ states('sensor.nexpulse_latest_download') }} Mbit/s down."
```

## Development

```bash
pip install -r requirements_test.txt
pytest
```

The tests use `pytest-homeassistant-custom-component` and mock the nexpulse API client.

## Disclaimer

This integration is not affiliated with or endorsed by the nexpulse project. nexpulse is its own project by DerKezorm and is licensed under AGPL-3.0; this integration only talks to its public HTTP API.
