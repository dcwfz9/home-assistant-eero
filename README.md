[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

> **Fork of [schmittx/home-assistant-eero](https://github.com/schmittx/home-assistant-eero)** (MIT), which has had no release since 1.8.1 (September 2025). Version 1.8.2 is 1.8.1 with these fixes for Home Assistant 2026.7 to 2026.11:
> - upstream PR #186: `via_device_id` instead of the deprecated `via_device` (removed in Home Assistant 2027.8; already raised on the image platform, so the Wi-Fi QR code image never appeared)
> - upstream PR #170 (with #169): device trackers built on `BaseScannerEntity`, so people and zones count them again (issue #167); no `KeyError` in device cleanup on Python 3.14
> - upstream PR #181: entities of a client that leaves the API go unavailable instead of raising on every update
> - upstream PR #184: setup is retried by Home Assistant when the first eero refresh fails (issue #165)
> - Wi-Fi QR codes encode UTF-8 (a name like "Derek’s Guest" crashed with a Latin-1 error, issue #183) and escape the characters the QR format reserves
>
> Version 1.9.0 adds:
> - an `eero_new_device` event when a device joins a network for the first time (see [New devices](#new-devices))
> - a **DHCP Reservations** sensor per network (the count, with each reservation's IP, MAC and description as an attribute), plus upstream PR #173: `ip_reserved` and `reserved_ip` on client trackers and the `eero.set_reservation` and `eero.delete_reservation` actions
> - upstream PR #187: a **Signal Bars** sensor (eero's 0-5 score, as in the app) for wireless clients, and PR #174: `band`, `channel` and `channel_width` on wireless client trackers
> - no more errors when eero sends an empty `connectivity`, `interface` or `source` for a client (wired clients, issue #168)
>
> Version 1.9.1: `eero.set_reservation` replaces a device's existing reservation (eero refuses a second one for the same MAC and has no update call), so it can rename or move one. If eero refuses the new reservation, the old one is put back.
>
> Version 1.9.2: the setup and options flows always include the advanced step (polling interval, timeout, saved responses). They used `show_advanced_options`, which Home Assistant removes in 2027.6.
>
> Version 1.10.0: upstream PR #159, entities use Home Assistant's `has_entity_name`, so the device name isn't doubled (`sensor.office_office_status` becomes `sensor.office_status` on new installs; existing entity IDs stay as they are, only display names change). #159 imported `UNDEFINED` from `homeassistant.const`, which Home Assistant 2026.11 doesn't have, so the integration failed to import; that's fixed here.
>
> Version 1.11.0: PoE power sensors, in watts, for an eero that supplies PoE (the eero PoE Gateway): **PoE Power** (measured across all ports), **PoE Power Allocated** (what the connected devices negotiated) and **PoE Power Budget** (what the eero can supply), plus a **PoE Port N Power** sensor for each PoE port, with `power_state`, `negotiated_power` and `delivered_power` as attributes. A port's sensor is enabled when its port is powering a device (`POWER_ENABLED`) at the time the sensor is first created, and disabled otherwise; turn the others on in the entity settings.
# Eero Home Assistant Integration
Custom component to allow control of Eero networks in [Home Assistant](https://home-assistant.io).

## Credit
- [@343max's eero-client project](https://github.com/343max/eero-client) - Basic API auth and refresh methods
- [@jrlucier's eero_tracker project](https://github.com/jrlucier/eero_tracker) - Initial Home Assistant idea

## Install
1. Ensure Home Assistant is updated to version 2025.2.0 or newer.
2. Use HACS and add as a [custom repo](https://hacs.xyz/docs/faq/custom_repositories); or download and manually move to the `custom_components` folder.
3. Once the integration is installed follow the standard process to setup via UI and search for `eero`.
4. Follow the prompts.

## Options
- Networks, resources, and activity metrics can be updated via integration options.
- The inclusion method for clients can be toggled between whitelisting (include only selected clients) or blacklisting (exclude only selected clients).
- If `Advanced Mode` is enabled for the current profile, additional options are available (interval, timeout, and response logging).

## Notes
- This integration does not support login via Amazon account. A workaround is to create a new account without Amazon login and add that account as another network admin. Refer to this [post](https://github.com/schmittx/home-assistant-eero/issues/77#issuecomment-1960875926) for step-by-step instructions.

## Currently Working
- Multiple networks supported
- Control network properties (ex. guest network, Eero Plus features, Eero Labs features)
- Pause access for profiles and/or clients
- Control content filters for profiles
- Device tracker entities for clients and profiles (wireless clients also report `band`, `channel`, and `channel_width` attributes)
- Sensors for various metrics
- Button entities to control features that require network restarts
- Select and time entities to control nightlight features for Eero Beacon devices
- Image entities to display QR code for joining main network and guest network
- Sensors for activity data (requires Eero Plus subscription)
- Set blocked apps for profiles (requires Eero Plus subscription)
- Update entities for Eero device firmware management
- Control backup networks (requires Eero Plus subscription)
- Read and manage DHCP reservations (static IPs) for clients

## DHCP Reservations
Client `device_tracker` entities expose whether their current IP is a static DHCP reservation:
- `ip_reserved` (bool) — whether the client's IP is reserved
- `reserved_ip` — the reserved IP address, when one exists

Two services create or remove reservations (pin an IP to a MAC address):

**`eero.set_reservation`** — create or update a reservation
| Field | Required | Description |
| --- | --- | --- |
| `mac` | yes | MAC address of the device |
| `ip` | yes | IP address to assign |
| `name` | no | Description shown for the reservation |
| `target_network` | no | Network name(s)/ID(s); defaults to all |

**`eero.delete_reservation`** — remove a reservation
| Field | Required | Description |
| --- | --- | --- |
| `mac` | yes | MAC address of the device |
| `target_network` | no | Network name(s)/ID(s); defaults to all |

### Example: one-tap "reserve" button on a dashboard
Because each `device_tracker` exposes its live `mac` and `ip`, you can pin a device to
its **current** IP straight from a dashboard button. A small script reads those
attributes and toggles the reservation:

```yaml
# scripts.yaml
eero_toggle_reservation:
  alias: "eero: toggle reservation"
  fields:
    tracker:
      description: The eero device_tracker to reserve/unreserve
  sequence:
    - choose:
        - conditions: "{{ state_attr(tracker, 'ip_reserved') | default(false) }}"
          sequence:
            - service: eero.delete_reservation
              data:
                mac: "{{ state_attr(tracker, 'mac') }}"
        - conditions: "{{ (state_attr(tracker, 'ip') | default('')) not in ['', 'None', none] }}"
          sequence:
            - service: eero.set_reservation
              data:
                mac: "{{ state_attr(tracker, 'mac') }}"
                ip: "{{ state_attr(tracker, 'ip') }}"
                name: "{{ state_attr(tracker, 'host_name') or tracker }}"
```

Any button can then call it with a device's entity, e.g. a `tap_action`:

```yaml
tap_action:
  action: perform-action
  perform_action: script.eero_toggle_reservation
  data:
    tracker: device_tracker.my_device
```

Tapping once reserves the device at its current IP; tapping again releases it.

## Coming Soon
- TBD, feature requests are welcome.

## New devices

After every update the integration compares each configured network's device list with the devices it has seen there
before (kept in `.storage/eero.known_devices.<entry id>`). A device the network lists for the first time fires an
`eero_new_device` event with `network`, `mac`, `name`, `hostname`, `manufacturer`, `ip`, `connected`,
`connection_type`, `connected_to`, `device_type`, `private_mac` and `guest`. The first update after installing only
records the devices that are already there. A phone that rotates its private Wi-Fi address shows up as new each time.

```yaml
automation:
  - alias: "New device on the Wi-Fi"
    triggers:
      - trigger: event
        event_type: eero_new_device
    actions:
      - action: notify.notify
        data:
          title: New device on {{ trigger.event.data.network }}
          message: >-
            {{ trigger.event.data.name }} ({{ trigger.event.data.manufacturer or 'unknown maker' }}),
            {{ trigger.event.data.ip }} on the {{ trigger.event.data.connected_to }} eero
```
