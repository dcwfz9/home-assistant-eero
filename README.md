[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

> **Fork of [schmittx/home-assistant-eero](https://github.com/schmittx/home-assistant-eero)** (MIT), which has had no release since 1.8.1 (September 2025). Version 1.8.2 is 1.8.1 with these fixes for Home Assistant 2026.7 to 2026.11:
> - upstream PR #186: `via_device_id` instead of the deprecated `via_device` (removed in Home Assistant 2027.8; already raised on the image platform, so the Wi-Fi QR code image never appeared)
> - upstream PR #170 (with #169): device trackers built on `BaseScannerEntity`, so people and zones count them again (issue #167); no `KeyError` in device cleanup on Python 3.14
> - upstream PR #181: entities of a client that leaves the API go unavailable instead of raising on every update
> - upstream PR #184: setup is retried by Home Assistant when the first eero refresh fails (issue #165)
> - Wi-Fi QR codes encode UTF-8 (a name like "Derek’s Guest" crashed with a Latin-1 error, issue #183) and escape the characters the QR format reserves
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

## Coming Soon
- TBD, feature requests are welcome.
