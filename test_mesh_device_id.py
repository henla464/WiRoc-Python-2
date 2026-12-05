"""Self-check for mesh device id derivation: the id is only ever the radio's own BT
address -- a failed lookup must stay retryable and must never invent an id (a synthesized
id shows up as a ghost mesh node).
Run: python3 test_mesh_device_id.py
"""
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
        def get_setting(key):
            value = settStore.get(key)
            return None if value is None else mock.Mock(Value=value)

        def set_setting(key, value):
            settStore[key] = value

        # an empty or malformed address is not an identity, and is never adopted
        assert HardwareAbstraction.IsValidBTAddress("6C:A2:AB:EB:A0:1F")
        assert not HardwareAbstraction.IsValidBTAddress("")
        assert not HardwareAbstraction.IsValidBTAddress(None)
        assert not HardwareAbstraction.IsValidBTAddress("12:34")
        SettingsClass.TheBTAddress = "NoBTAddress"
        HardwareAbstraction.Instance = FakeHW(["", "6C:A2:AB:EB:A0:1F"])
        assert SettingsClass.GetBTAddress() == "NoBTAddress"
        assert SettingsClass.GetBTAddress() == "6C:A2:AB:EB:A0:1F"

        with mock.patch.object(DatabaseHelper, "get_setting_by_key", side_effect=get_setting), \
                mock.patch.object(SettingsClass, "SetSetting", side_effect=set_setting):
            # a failed lookup must stay retryable
            SettingsClass.TheBTAddress = "NoBTAddress"
            HardwareAbstraction.Instance = FakeHW(["NoBTAddress", "6C:A2:AB:EB:A0:1F"])
            assert SettingsClass.GetBTAddress() == "NoBTAddress"

            # no BT address: no id is invented, even when an old random one is stored
            HardwareAbstraction.Instance = FakeHW(["NoBTAddress"])
            settStore["MeshDeviceID"] = "0123456789AB"
            assert SettingsClass.GetMeshDeviceID() is None

            # a malformed address yields no id either
            SettingsClass.TheBTAddress = "NoBTAddress"
            HardwareAbstraction.Instance = FakeHW(["12:34"])
            assert SettingsClass.GetMeshDeviceID() is None
            assert settStore["MeshDeviceID"] == "0123456789AB"

            # with a real address the id is derived from it and a stale fallback is healed
            SettingsClass.TheBTAddress = "NoBTAddress"
            HardwareAbstraction.Instance = FakeHW(["6C:A2:AB:EB:A0:1F"])
            assert SettingsClass.GetMeshDeviceID() == "6CA2ABEBA01F"
            assert settStore["MeshDeviceID"] == "6CA2ABEBA01F"
    finally:
        SettingsClass.TheBTAddress, HardwareAbstraction.Instance = savedBT, savedInst
    print("ok")


if __name__ == "__main__":
    main()
