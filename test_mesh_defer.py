"""Self-check for DatabaseHelper.defer_message_subscription: a locally refused send (mesh
NA/NN) must not count a send try, only push the next attempt into the future.
Run: ./env/bin/python3 test_mesh_defer.py
"""
from datetime import datetime, timedelta

from datamodel.datamodel import MessageSubscriptionData
from datamodel.db_helper import DatabaseHelper


class FakeDB:
    def __init__(self, row):
        self.row = row

    def get_table_object(self, table, id):
        return self.row

    def save_table_object(self, row, commit):
        pass


def main():
    savedDB = DatabaseHelper.db
    try:
        # never sent: SendFailedDate is the base the fetch logic measures the delay from
        row = MessageSubscriptionData()
        row.id = 1
        row.NoOfSendTries = 2
        row.FetchedForSending = datetime.now()
        DatabaseHelper.db = FakeDB(row)
        DatabaseHelper.defer_message_subscription(1, 5_000_000)
        assert row.FetchedForSending is None
        assert row.SendFailedDate is not None
        assert row.RetryDelay == 5_000_000
        assert row.NoOfSendTries == 2  # a deferred send is not a tried send

        # sent earlier and waiting for ack: the delay is measured from SentDate,
        # so the time already elapsed must be included or the row becomes selectable at once
        sent = datetime.now() - timedelta(seconds=4)
        row = MessageSubscriptionData()
        row.id = 2
        row.SentDate = sent
        DatabaseHelper.db = FakeDB(row)
        DatabaseHelper.defer_message_subscription(2, 5_000_000)
        elapsedUS = int((datetime.now() - sent).total_seconds() * 1_000_000)
        assert 9_000_000 <= row.RetryDelay <= elapsedUS + 5_000_000 + 1000
        assert row.SendFailedDate is None
        assert row.NoOfSendTries == 0
    finally:
        DatabaseHelper.db = savedDB
    print("ok")


if __name__ == "__main__":
    main()
