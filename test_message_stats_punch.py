"""Self-check for per-punch message stats (card/station/time decode + DB migration).

Run on a device/venv with the full WiRoc dependency set:
    python3 test_message_stats_punch.py
Uses a temp SQLite DB; touches no real WiRoc.db.
"""
import os
import struct
import tempfile

from datamodel.datamodel import SIMessage, MessageStatsData
from datamodel.MessageHelper import MessageHelper
from datamodel.db_helper import DatabaseHelper
from databaselib.db import DB
from databaselib.datamapping import DataMapping
from utils.utils import Utils


def make_si_bytes(cardNo, stationNo, hour, minute, second):
    si = SIMessage()
    si.AddHeader(SIMessage.SIPunch)
    si.AddByte((stationNo >> 8) & 0xFF)   # station hi
    si.AddByte(stationNo & 0xFF)          # station lo
    si.AddByte(0)                          # card series (SI5)
    si.AddByte((cardNo >> 16) & 0xFF)
    si.AddByte((cardNo >> 8) & 0xFF)
    si.AddByte(cardNo & 0xFF)
    si.AddByte(0)                          # 24h/day/week (12h AM)
    totalSecs = hour * 3600 + minute * 60 + second
    si.AddByte((totalSecs >> 8) & 0xFF)    # TH
    si.AddByte(totalSecs & 0xFF)           # TL
    si.AddByte(0)                          # sub-second
    si.AddByte(0); si.AddByte(0); si.AddByte(0)  # memory
    si.AddFooter()
    return si.GetByteArray()


class _FakeSinglePunch:
    def __init__(self, siBytes):
        self._si = siBytes

    def GetMessageSubType(self):
        return "SIMessage"

    def GetSIMessageByteArray(self):
        return self._si


class _FakeDoublePunch:
    def __init__(self, siBytes1, siBytes2):
        self._s = (siBytes1, siBytes2)

    def GetMessageSubType(self):
        return "SIMessageDouble"

    def GetSIMessageByteTuple(self):
        return self._s


def test_get_punch_list():
    b = make_si_bytes(12345, 123, 10, 30, 45)
    punches = MessageHelper.GetPunchList(_FakeSinglePunch(b))
    assert punches == [(12345, 123, 10 * 360000 + 30 * 6000 + 45 * 100)], punches

    b2 = make_si_bytes(54321, 456, 1, 2, 3)
    punches = MessageHelper.GetPunchList(_FakeDoublePunch(b, b2))
    assert punches == [(12345, 123, 3784500), (54321, 456, 1 * 360000 + 2 * 6000 + 3 * 100)], punches


def test_sirap_roundtrip():
    si = SIMessage()
    si.AddPayload(make_si_bytes(12345, 123, 10, 30, 45))
    packed = Utils.GetSirapDataFromSIData(si)
    _, station, card, _, time = struct.unpack("<cHIII", packed)
    assert station == 123, station
    assert card == 12345, card
    assert time == 378450, time


def test_db_migration_and_add_punch_stats():
    path = os.path.join(tempfile.mkdtemp(), "WiRoc.db")
    original = DatabaseHelper.db
    try:
        DatabaseHelper.db = DB(path, DataMapping())
        # Simulate a pre-upgrade table (original columns only).
        DatabaseHelper.db.execute_SQL(
            "CREATE TABLE MessageStatsData (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "AdapterInstanceName TEXT, MessageSubTypeName TEXT, Status TEXT, NoOfMessages INT, "
            "Uploaded INT, FetchedForUpload TIMESTAMP, CreatedDate TIMESTAMP)")
        DatabaseHelper._ensure_message_stats_columns()
        for col in ("MessageID", "SICardNumber", "StationNumber", "PunchTime", "PunchNumber"):
            n = DatabaseHelper.db.get_scalar_by_SQL(
                "SELECT COUNT(*) FROM pragma_table_info('MessageStatsData') WHERE name = ?", (col,))
            assert n == 1, f"missing column {col}"

        DatabaseHelper.add_punch_stats("adapter", "SIMessageDouble", "Received", "abcd",
                                       [(12345, 123, 378450), (54321, 456, 100)])
        rows = DatabaseHelper.db.get_table_objects_by_SQL(
            MessageStatsData, "SELECT * FROM MessageStatsData ORDER BY id")
        assert len(rows) == 2, len(rows)
        assert rows[0].PunchNumber == 1 and rows[1].PunchNumber == 2
        assert rows[0].MessageID == "abcd" and rows[1].MessageID == "abcd"
        assert rows[0].SICardNumber == 12345 and rows[1].SICardNumber == 54321
        assert rows[0].StationNumber == 123 and rows[1].StationNumber == 456
        assert rows[0].NoOfMessages == 1 and rows[1].NoOfMessages == 1
    finally:
        DatabaseHelper.db = original


if __name__ == "__main__":
    test_get_punch_list()
    test_sirap_roundtrip()
    test_db_migration_and_add_punch_stats()
    print("OK: per-punch message stats self-check passed")
