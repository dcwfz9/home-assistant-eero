"""Fire an event when a device joins a network that eero has never listed there before.

Every update already carries each network's whole device list (eero keeps the devices it has seen, connected or
not), so a MAC address missing from the saved list is a device new to the network. The first update of a network
only records what is there, so the devices it already had never fire. A phone that rotates its private Wi-Fi
address shows up as a new device each time it rotates, the same as in the eero app.
"""

from __future__ import annotations

from collections.abc import Iterable
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

EVENT_NEW_DEVICE = f"{DOMAIN}_new_device"
STORAGE_VERSION = 1
SAVE_DELAY_S = 10


def new_macs(known: dict[str, list[str]], network_id: str, macs: Iterable[str]) -> tuple[set[str], bool]:
    """Return the MACs a network lists that known doesn't, and whether known had the network.

    Updates known in place. A network seen for the first time is recorded and returns no new MACs.
    """
    current = {mac.lower() for mac in macs if mac}
    if network_id not in known:
        known[network_id] = sorted(current)
        return set(), False
    seen = set(known[network_id])
    new = current - seen
    if new:
        known[network_id] = sorted(seen | new)
    return new, True


async def async_setup_new_device_events(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    coordinator: DataUpdateCoordinator,
    network_ids: list[str],
) -> None:
    """Fire eero_new_device after each update for every device a configured network lists for the first time."""
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.known_devices.{config_entry.entry_id}")
    known: dict[str, list[str]] = await store.async_load() or {}

    @callback
    def check() -> None:
        if not coordinator.last_update_success or coordinator.data is None:
            return
        changed = False
        for network in coordinator.data.networks:
            if network.id not in network_ids:
                continue
            clients = {client.mac.lower(): client for client in network.clients if client.mac}
            new, had_network = new_macs(known, network.id, clients)
            changed = changed or not had_network or bool(new)
            for mac in sorted(new):
                client = clients[mac]
                data = {
                    "network": network.name,
                    "mac": mac,
                    "name": client.name,
                    "hostname": client.hostname,
                    "manufacturer": client.manufacturer,
                    "ip": client.ip,
                    "connected": client.connected,
                    "connection_type": client.connection_type,
                    "connected_to": client.source_location,
                    "device_type": client.device_type,
                    "private_mac": client.is_private,
                    "guest": client.is_guest,
                }
                _LOGGER.info("New device on %s: %s", network.name, data)
                hass.bus.async_fire(EVENT_NEW_DEVICE, data)
        if changed:
            store.async_delay_save(lambda: known, SAVE_DELAY_S)

    check()
    config_entry.async_on_unload(coordinator.async_add_listener(check))
