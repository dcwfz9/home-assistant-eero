"""PoE power sensors, checked against eero cloud API data of an eero PoE Gateway.

The API tests need nothing installed. The sensor tests build the real sensor
entities and need Home Assistant (tests/requirements.txt); they are skipped without it.
"""

from copy import deepcopy
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]

GATEWAY = json.loads(
    """
{
  "url": "/2.2/eeros/100",
  "model": "eero PoE Gateway",
  "location": "Garage",
  "provide_device_power": {
    "power_capacity_mw": 98000, "physical_power_capacity_mw": 98000, "power_used_mw": 69700,
    "current_power_supply_unit_capacity_mw": 140000, "max_power_supply_unit_capacity_mw": 140000,
    "power_alert": null, "measured_power_mw": 14496
  },
  "ethernet_status": {
    "segmentId": "segment", "wiredInternet": true,
    "statuses": [
      {"interfaceNumber": "0", "port_name": "10", "hasCarrier": false, "isWanPort": false, "power_saving": false, "poe": null},
      {"interfaceNumber": "1", "port_name": "1", "hasCarrier": false, "poe": {"power_state": "POWER_ERROR_DISABLED", "measured_power_mw": null, "negotiated_power_mw": null, "delivered_power_mw": null}},
      {"interfaceNumber": "2", "port_name": "2", "hasCarrier": false, "poe": {"power_state": "POWER_STATE_UNKNOWN", "measured_power_mw": null, "negotiated_power_mw": null, "delivered_power_mw": null}},
      {"interfaceNumber": "5", "port_name": "5", "hasCarrier": true, "poe": {"power_state": "POWER_ENABLED", "measured_power_mw": 2955, "negotiated_power_mw": 15400, "delivered_power_mw": 13000}},
      {"interfaceNumber": "6", "port_name": "6", "hasCarrier": true, "poe": {"power_state": "POWER_ENABLED", "measured_power_mw": 1226, "negotiated_power_mw": 30000, "delivered_power_mw": 25500}},
      {"interfaceNumber": "8", "port_name": "8", "hasCarrier": true, "poe": {"power_state": "POWER_ENABLED", "measured_power_mw": 10315, "negotiated_power_mw": 24300, "delivered_power_mw": 25500}},
      {"interfaceNumber": "9", "port_name": "9", "hasCarrier": true, "isWanPort": true, "poe": null}
    ]
  }
}
"""
)

# An eero that doesn't supply PoE: provide_device_power is null. Its port data
# carries a poe object anyway, to show that it isn't what makes a PoE port.
POE_7 = {
    "url": "/2.2/eeros/200",
    "model": "eero PoE 7",
    "location": "Office",
    "provide_device_power": None,
    "ethernet_status": {
        "statuses": [
            {
                "interfaceNumber": "0",
                "port_name": "1",
                "hasCarrier": True,
                "poe": {"power_state": "POWER_ENABLED", "measured_power_mw": 5000},
            }
        ]
    },
    "power_info": {
        "power_source": "ETHERNET",
        "power_source_metadata": {"port": 0, "negotiated_power": 24300},
    },
}

PRO_7 = {
    "url": "/2.2/eeros/300",
    "model": "eero Pro 7",
    "location": "Den",
    "provide_device_power": None,
    "power_info": {"power_source": "USB"},
}

POE_PORT_ATTRIBUTES = {"power_state", "negotiated_power", "delivered_power"}


def load_eero_device():
    """Import EeroDevice without Home Assistant.

    api/eero.py only needs plain Python modules, but importing it as
    custom_components.eero.api.eero would first run custom_components/eero/__init__.py,
    which imports Home Assistant. So load the api folder as a package of its own.
    """
    package = ModuleType("eero_api")
    package.__path__ = [str(ROOT / "custom_components" / "eero" / "api")]
    sys.modules.setdefault("eero_api", package)
    return importlib.import_module("eero_api.eero").EeroDevice


EeroDevice = load_eero_device()


class PoEApiTests(unittest.TestCase):
    def eero(self, data=None, **changes):
        data = deepcopy(GATEWAY if data is None else data)
        data.update(changes)
        return EeroDevice(None, None, data)

    def test_gateway_power(self):
        gateway = self.eero()
        self.assertTrue(gateway.provides_poe)
        self.assertAlmostEqual(gateway.poe_power, 14.496)
        self.assertAlmostEqual(gateway.poe_power_allocated, 69.7)
        self.assertAlmostEqual(gateway.poe_power_budget, 98.0)

    def test_ports_are_the_ports_with_a_poe_object(self):
        # Port 10 and the WAN port 9 have "poe": null.
        self.assertEqual(list(self.eero().poe_ports), ["1", "2", "5", "6", "8"])

    def test_port_power(self):
        ports = self.eero().poe_ports
        self.assertAlmostEqual(ports["8"]["power"], 10.315)
        self.assertAlmostEqual(ports["5"]["power"], 2.955)
        # Not supplying power (measured_power_mw is null) is 0 W, not unknown.
        self.assertEqual(ports["1"]["power"], 0.0)
        self.assertEqual(ports["2"]["power"], 0.0)

    def test_port_attributes_are_there_when_reported(self):
        ports = self.eero().poe_ports
        self.assertEqual(ports["8"]["power_state"], "POWER_ENABLED")
        self.assertAlmostEqual(ports["8"]["negotiated_power"], 24.3)
        self.assertAlmostEqual(ports["8"]["delivered_power"], 25.5)
        self.assertEqual(
            ports["1"], {"power": 0.0, "power_state": "POWER_ERROR_DISABLED"}
        )

    def test_port_order_does_not_matter(self):
        gateway = deepcopy(GATEWAY)
        gateway["ethernet_status"]["statuses"].reverse()
        self.assertEqual(self.eero(gateway).poe_ports, self.eero().poe_ports)

    def test_eero_that_does_not_provide_poe(self):
        for data in (POE_7, PRO_7):
            with self.subTest(model=data["model"]):
                eero = self.eero(data)
                self.assertFalse(eero.provides_poe)
                self.assertIsNone(eero.poe_power)
                self.assertIsNone(eero.poe_power_allocated)
                self.assertIsNone(eero.poe_power_budget)
                self.assertEqual(eero.poe_ports, {})

    def test_missing_or_null_fields_are_unknown(self):
        supplies = [
            {},
            {
                "measured_power_mw": None,
                "power_used_mw": None,
                "power_capacity_mw": None,
            },
            {
                "measured_power_mw": "n/a",
                "power_used_mw": "n/a",
                "power_capacity_mw": "n/a",
            },
        ]
        for supply in supplies:
            with self.subTest(supply=supply):
                eero = self.eero(provide_device_power=supply)
                self.assertTrue(eero.provides_poe)
                self.assertIsNone(eero.poe_power)
                self.assertIsNone(eero.poe_power_allocated)
                self.assertIsNone(eero.poe_power_budget)

    def test_missing_port_data_does_not_raise(self):
        for changes in (
            {"ethernet_status": None},
            {"ethernet_status": {}},
            {"ethernet_status": {"statuses": None}},
            {"ethernet_status": {"statuses": [{"poe": {"measured_power_mw": 1}}]}},
            {"ethernet_status": {"statuses": [{"port_name": "1", "poe": "none"}]}},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(self.eero(**changes).poe_ports, {})
        gateway = deepcopy(GATEWAY)
        del gateway["ethernet_status"]
        self.assertEqual(self.eero(gateway).poe_ports, {})


HAS_HOME_ASSISTANT = importlib.util.find_spec("homeassistant") is not None

if HAS_HOME_ASSISTANT:
    sys.path.insert(0, str(ROOT))

    from homeassistant.helpers.entity import EntityCategory

    from custom_components.eero import sensor
    from custom_components.eero.api.account import EeroAccount
    from custom_components.eero.const import (
        CONF_ACTIVITY,
        CONF_MISCELLANEOUS,
        CONF_NETWORKS,
        CONF_RESOURCES,
        DATA_COORDINATOR,
    )


async def create_sensors(account, network_id, eero_ids):
    """Run the sensor platform's setup for an account and return the entities it adds."""
    hass = SimpleNamespace(
        data={
            "eero": {
                "entry": {
                    CONF_NETWORKS: [network_id],
                    CONF_ACTIVITY: {},
                    CONF_RESOURCES: {
                        network_id: {
                            "backup_networks": [],
                            "eeros": eero_ids,
                            "profiles": [],
                            "wired_clients": [],
                            "wired_clients_filter": "include",
                            "wireless_clients": [],
                            "wireless_clients_filter": "include",
                        }
                    },
                    CONF_MISCELLANEOUS: {
                        network_id: {
                            "prefix_network_name": False,
                            "suffix_connection_type": False,
                        }
                    },
                    DATA_COORDINATOR: SimpleNamespace(
                        data=account, last_update_success=True
                    ),
                }
            }
        }
    )
    entities = []
    await sensor.async_setup_entry(
        hass, SimpleNamespace(entry_id="entry"), entities.extend
    )
    return entities


@unittest.skipUnless(HAS_HOME_ASSISTANT, "Home Assistant is not installed")
class PoESensorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        network = {
            "url": "/2.2/networks/1",
            "name": "Home",
            "premium_status": "inactive",
            "eeros": {"count": 3, "data": [GATEWAY, POE_7, PRO_7]},
        }
        account = EeroAccount(None, {"networks": {"data": [network]}})
        entities = await create_sensors(account, "1", ["100", "200", "300"])
        self.poe = {
            entity.unique_id: entity
            for entity in entities
            if entity.entity_description.key.startswith("poe_")
        }

    async def test_eero_without_poe_support(self):
        # Stand-ins like the ones in test_startup.py: an id and a status, nothing else.
        node = SimpleNamespace(id="node", status="green", is_network=False)
        network = SimpleNamespace(
            id="network",
            name="Test network",
            status="connected",
            is_network=True,
            premium_enabled=False,
            clients=[],
            eeros=[node],
            backup_networks=[],
            profiles=[],
            resources=[node],
        )
        account = SimpleNamespace(
            networks=[network],
            resource_index={"network": (network, {"node": node})},
        )
        entities = await create_sensors(account, "network", ["node"])
        self.assertEqual(
            [entity.unique_id for entity in entities],
            ["network-status", "network-node-status"],
        )

    def test_only_the_gateway_gets_poe_sensors(self):
        self.assertEqual(
            sorted(self.poe),
            sorted(
                f"1-100-{key}"
                for key in (
                    "poe_power",
                    "poe_power_allocated",
                    "poe_power_budget",
                    "poe_port_1_power",
                    "poe_port_2_power",
                    "poe_port_5_power",
                    "poe_port_6_power",
                    "poe_port_8_power",
                )
            ),
        )

    def test_names(self):
        self.assertEqual(
            {entity.name for entity in self.poe.values()},
            {
                "PoE Power",
                "PoE Power Allocated",
                "PoE Power Budget",
                "PoE Port 1 Power",
                "PoE Port 2 Power",
                "PoE Port 5 Power",
                "PoE Port 6 Power",
                "PoE Port 8 Power",
            },
        )

    def test_values(self):
        for key, expected in {
            "poe_power": 14.496,
            "poe_power_allocated": 69.7,
            "poe_power_budget": 98.0,
            "poe_port_8_power": 10.315,
            "poe_port_5_power": 2.955,
            "poe_port_1_power": 0.0,
        }.items():
            with self.subTest(key=key):
                self.assertAlmostEqual(self.poe[f"1-100-{key}"].native_value, expected)

    def test_unit_and_classes(self):
        for entity in self.poe.values():
            with self.subTest(entity=entity.unique_id):
                description = entity.entity_description
                self.assertEqual(entity.native_unit_of_measurement, "W")
                self.assertEqual(description.device_class, "power")
        budget = self.poe["1-100-poe_power_budget"].entity_description
        self.assertIsNone(budget.state_class)
        self.assertEqual(budget.entity_category, EntityCategory.DIAGNOSTIC)
        for key, entity in self.poe.items():
            if key != "1-100-poe_power_budget":
                with self.subTest(entity=key):
                    description = entity.entity_description
                    self.assertEqual(description.state_class, "measurement")
                    self.assertIsNone(description.entity_category)
                    self.assertEqual(description.suggested_display_precision, 1)

    def test_only_powered_ports_are_enabled_by_default(self):
        self.assertEqual(
            {
                key: entity.entity_registry_enabled_default
                for key, entity in self.poe.items()
            },
            {
                "1-100-poe_power": True,
                "1-100-poe_power_allocated": True,
                "1-100-poe_power_budget": True,
                "1-100-poe_port_1_power": False,  # POWER_ERROR_DISABLED
                "1-100-poe_port_2_power": False,  # POWER_STATE_UNKNOWN
                "1-100-poe_port_5_power": True,
                "1-100-poe_port_6_power": True,
                "1-100-poe_port_8_power": True,
            },
        )

    def test_port_attributes(self):
        attributes = self.poe["1-100-poe_port_8_power"].extra_state_attributes
        self.assertEqual(set(attributes), POE_PORT_ATTRIBUTES)
        self.assertEqual(attributes["power_state"], "POWER_ENABLED")
        self.assertAlmostEqual(attributes["negotiated_power"], 24.3)
        self.assertAlmostEqual(attributes["delivered_power"], 25.5)
        # No negotiated or delivered power reported: those attributes are left out.
        self.assertEqual(
            self.poe["1-100-poe_port_1_power"].extra_state_attributes,
            {"power_state": "POWER_ERROR_DISABLED"},
        )
        self.assertEqual(self.poe["1-100-poe_power"].extra_state_attributes, {})


if __name__ == "__main__":
    unittest.main()
