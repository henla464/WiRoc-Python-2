"""Self-check for the ATC+MESHSTATE / ATC+MESHTOPO parsers across the old and new
firmware wire formats (alloc ver / demodfloor+parentsnr / age ms inserted positionally).
Run with the device venv: python3 test_mesh_at_parsers.py
"""
import sys
import types

try:
    import creedsolo  # noqa: F401  (device-only dependency)
except ModuleNotFoundError:
    stub = types.ModuleType("creedsolo")

    class ReedSolomonError(Exception):
        pass

    class RSCodec:
        def __init__(self, *args, **kwargs):
            pass

    stub.ReedSolomonError = ReedSolomonError
    stub.RSCodec = RSCodec
    sys.modules["creedsolo"] = stub

from loraradio.LoraRadioRAK3172 import LoraRadioRAK3172

STATE = "ATC+MESHSTATE="
TOPO = "ATC+MESHTOPO="
BASE_STATE = "1:0:3:0:2:4"              # enabled..alloc
TAIL = ":1:9:1:-100:35:2:1:2:2:1"       # parent,hops,cost,demodfloor,parentsnr,neighbours,epoch,overhead,ackms,standby
COUNTERS = ":10:11:12:13:14:15:7"       # tx_ok..last_type


def main():
    # Old firmware: no allocver.
    value = LoraRadioRAK3172.ParseMeshStateResponse(STATE + BASE_STATE + TAIL)
    assert "allocver" not in value and value["parent"] == 1 and value["standby"] == 1, value
    assert value["demodfloor"] == -100 and value["parentsnr"] == 35, value

    # New firmware: allocver between alloc and parent, with and without counters.
    value = LoraRadioRAK3172.ParseMeshStateResponse(STATE + BASE_STATE + ":7" + TAIL)
    assert value["allocver"] == 7 and value["parent"] == 1 and value["standby"] == 1, value
    value = LoraRadioRAK3172.ParseMeshStateResponse(STATE + BASE_STATE + ":7" + TAIL + COUNTERS)
    assert value["allocver"] == 7 and value["adopt"] == 15 and value["last_type"] == 7, value

    # Newest firmware: own device id (12 hex chars) appended last; hex letters must not reach int().
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + TAIL + ":10BDA3F9750E")
    assert "allocver" not in value and value["standby"] == 1, value
    assert value["devid"] == "10BDA3F9750E", value
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + ":7" + TAIL + COUNTERS + ":AABBCCDDEEFF")
    assert value["allocver"] == 7 and value["last_type"] == 7, value
    assert value["devid"] == "AABBCCDDEEFF", value

    # Ghost-source diagnostic: own devid + six unk_* fields, sentinel and populated.
    GHOST = ":0:000000000000:0:0:0:0"
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + ":7" + TAIL + COUNTERS + ":AABBCCDDEEFF" + GHOST)
    assert value["devid"] == "AABBCCDDEEFF" and value["allocver"] == 7, value
    assert value["unk_type"] == 0 and value["unk_devid"] == "000000000000", value
    assert value["unk_last_hop"] == 0 and value["unk_rssi"] == 0, value
    assert value["unk_snr"] == 0 and value["unk_age_ms"] == 0, value
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + ":7" + TAIL + COUNTERS + ":AABBCCDDEEFF:8:44BDB3B9AEAE:9:-101:-7:1234567")
    assert value["unk_type"] == 8 and value["unk_devid"] == "44BDB3B9AEAE", value
    assert value["unk_last_hop"] == 9 and value["unk_rssi"] == -101, value
    assert value["unk_snr"] == -7 and value["unk_age_ms"] == 1234567, value

    # Newest firmware: tx_host/rx_downlink counters and the eight-field unk tail (unk_src, unk_plen).
    COUNTERS9 = ":10:11:12:13:14:15:16:17:7"  # tx_ok..adopt:tx_host:rx_downlink:last_type
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + ":7" + TAIL + COUNTERS9 + ":AABBCCDDEEFF:8:3:40:44BDB3B9AEAE:9:-101:-7:1234567")
    assert value["allocver"] == 7 and value["tx_host"] == 16 and value["rx_downlink"] == 17, value
    assert value["last_type"] == 7 and value["devid"] == "AABBCCDDEEFF", value
    assert value["unk_type"] == 8 and value["unk_src"] == 3 and value["unk_plen"] == 40, value
    assert value["unk_devid"] == "44BDB3B9AEAE" and value["unk_last_hop"] == 9, value
    assert value["unk_rssi"] == -101 and value["unk_snr"] == -7 and value["unk_age_ms"] == 1234567, value

    # Eight-field sentinel (8 zero segments after the own devid).
    value = LoraRadioRAK3172.ParseMeshStateResponse(
        STATE + BASE_STATE + ":7" + TAIL + COUNTERS9 + ":AABBCCDDEEFF:0:0:0:000000000000:0:0:0:0")
    assert value["tx_host"] == 16 and value["rx_downlink"] == 17, value
    assert value["unk_type"] == 0 and value["unk_src"] == 0 and value["unk_plen"] == 0, value
    assert value["unk_devid"] == "000000000000" and value["unk_last_hop"] == 0, value

    # Topology, old row shapes (with and without neighbours).
    rows = LoraRadioRAK3172.ParseMeshTopologyResponse(TOPO + "3:1:001122334455:1=5,2=9|4:3:665544332211")
    assert rows[0] == {"addr": 3, "parent": 1, "deviceId": "001122334455",
                       "neighbours": [{"addr": 1, "cost": 5}, {"addr": 2, "cost": 9}]}, rows[0]
    assert rows[1]["neighbours"] == [] and "ageMs" not in rows[1], rows[1]

    # Topology, new row shapes (age between id and neighbour list; never-reported sentinel).
    rows = LoraRadioRAK3172.ParseMeshTopologyResponse(
        TOPO + "3:1:001122334455:1200:1=5|4:3:665544332211:4294967295")
    assert rows[0]["ageMs"] == 1200 and rows[0]["neighbours"] == [{"addr": 1, "cost": 5}], rows[0]
    assert rows[1]["ageMs"] == 4294967295 and rows[1]["neighbours"] == [], rows[1]

    # Out-of-range cost is passed through unchanged (only warn-logged), not clamped/dropped.
    rows = LoraRadioRAK3172.ParseMeshTopologyResponse(TOPO + "3:1:001122334455:1=163")
    assert rows[0]["neighbours"] == [{"addr": 1, "cost": 163}], rows[0]

    # WIROC_FW_VERSION 2+: neighbour cost is "<effectivecost>/<rawcost>". "cost" holds
    # effectivecost (what's actually used for routing); rawCost is the extra diagnostic field.
    rows = LoraRadioRAK3172.ParseMeshTopologyResponse(
        TOPO + "3:1:001122334455:1200:5=3/2,6=0/0")
    assert rows[0]["neighbours"] == [{"addr": 5, "cost": 3, "rawCost": 2},
                                      {"addr": 6, "cost": 0, "rawCost": 0}], rows[0]

    # "avoid" sentinel (9) on both sides of the slash.
    rows = LoraRadioRAK3172.ParseMeshTopologyResponse(TOPO + "3:1:001122334455:0:7=9/9")
    assert rows[0]["neighbours"] == [{"addr": 7, "cost": 9, "rawCost": 9}], rows[0]

    print("all mesh AT parser checks passed")


if __name__ == '__main__':
    main()
