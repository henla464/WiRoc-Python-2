"""Self-check for mesh device id derivation: a failed BT-address lookup must not
be frozen for the process lifetime, and a random fallback id must be replaced by
the BT-derived id once the address is known.
Run: python3 test_mesh_device_id.py
"""
import re
from unittest import mock

from chipGPIO.hardwareAbstraction import HardwareAbstraction
from settings.settings import DatabaseHelper, SettingsClass


class FakeHW:
    def __init__(self, values):
        self.values = list(values)

    def GetBTAddress(self):
        return self.values.pop(0) if len(self.values) > 1 else self.values[0]


def main():
    savedBT, savedInst = SettingsClass.TheBTAddress, HardwareAbstraction.Instance
    settStore = {}
    try:
        # a failed lookup must stay retryable
        SettingsClass.TheBTAddress = "NoBTAddress"
        HardwareAbstraction.Instance = FakeHW(["NoBTAddress", "6C:A2:AB:EB:A0:1F"])
        assert SettingsClass.GetBTAddress() == "NoBTAddress"
        assert SettingsClass.GetBTAddress() == "6C:A2:AB:EB:A0:1F"

        def get_setting(key):
            value = settStore.get(key)
            return None if value is None else mock.Mock(Value=value)

        def set_setting(key, value):
            settStore[key] = value

        def device_id():
            SettingsClass.GetMeshDeviceID.cache.clear()
            return SettingsClass.GetMeshDeviceID()

        with mock.patch.object(DatabaseHelper, "get_setting_by_key", side_effect=get_setting), \
                mock.patch.object(SettingsClass, "SetSetting", side_effect=set_setting):
            # a stored random fallback is healed from the BT address
            settStore["MeshDeviceID"] = "0123456789AB"
            assert device_id() == "6CA2ABEBA01F"
            assert settStore["MeshDeviceID"] == "6CA2ABEBA01F"
            # no BT address yet: the stored id is kept
            SettingsClass.TheBTAddress = "NoBTAddress"
            HardwareAbstraction.Instance = FakeHW(["NoBTAddress"])
            assert device_id() == "6CA2ABEBA01F"
            # no BT address and nothing stored: random 12-hex is persisted
            settStore.pop("MeshDeviceID")
            random_id = device_id()
            assert re.fullmatch(r"[0-9A-F]{12}", random_id)
            assert settStore["MeshDeviceID"] == random_id
    finally:
        SettingsClass.TheBTAddress, HardwareAbstraction.Instance = savedBT, savedInst
    print("ok")


if __name__ == "__main__":
    main()
