__author__ = 'henla464'

from collections import defaultdict
import time as _time

from datamodel.datamodel import *
from databaselib.db import DB
from databaselib.datamapping import DataMapping
from datetime import timedelta, datetime


class DatabaseHelper:
    db = DB("WiRoc.db", DataMapping())
    WiRocLogger = logging.getLogger('WiRoc')
    WiRocLogger = logging.getLogger('WiRoc')

    @classmethod
    def init(cls) -> None:
        pass

    @classmethod
    def ensure_tables_created(cls) -> None:
        DatabaseHelper.WiRocLogger.debug("DatabaseHelper::ensure_tables_created()")
        cls.init()
        db = cls.db
        table = SettingData()
        db.ensure_table_created(table)
        table = ErrorCodeData()
        db.ensure_table_created(table)
        table = ChannelData()
        db.ensure_table_created(table)
        table = MessageBoxData()
        db.ensure_table_created(table)
        table = MessageBoxArchiveData()
        db.ensure_table_created(table)
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageBoxArchiveData_origid "
                       "ON MessageBoxArchiveData (OrigId)")
        table = SubscriberData()
        db.ensure_table_created(table)
        table = MessageTypeData()
        db.ensure_table_created(table)
        table = TransformData()
        db.ensure_table_created(table)
        table = SubscriptionData()
        db.ensure_table_created(table)
        table = MessageSubscriptionData()
        db.ensure_table_created(table)
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionData_subscriptionid "
                       "ON MessageSubscriptionData (SubscriptionId)")
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionData_messageboxid "
                       "ON MessageSubscriptionData (MessageBoxId)")
        table = MessageSubscriptionArchiveData()
        db.ensure_table_created(table)
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionArchiveData_messageboxid "
                       "ON MessageSubscriptionArchiveData (MessageBoxId)")
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionArchiveData_subscribertype "
                       "ON MessageSubscriptionArchiveData (SubscriberTypeName)")
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionArchiveData_sentdate "
                       "ON MessageSubscriptionArchiveData (SentDate)")
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_MessageSubscriptionArchiveData_sendfaileddate "
                       "ON MessageSubscriptionArchiveData (SendFailedDate)")
        table = InputAdapterInstances()
        db.ensure_table_created(table)
        table = BlenoPunchData()
        db.ensure_table_created(table)
        table = TestPunchData()
        db.ensure_table_created(table)
        table = RepeaterMessageBoxData()
        db.ensure_table_created(table)
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_RepeaterMessageBoxData_messageid "
                       "ON RepeaterMessageBoxData (MessageID)")
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_RepeaterMessageBoxData_lastseentime "
                       "ON RepeaterMessageBoxData (LastSeenTime)")
        table = RepeaterMessageBoxArchiveData()
        db.ensure_table_created(table)
        table = MessageStatsData()
        db.ensure_table_created(table)
        cls._ensure_message_stats_columns()
        table = ReceivedLoraMessageData()
        db.ensure_table_created(table)
        db.execute_SQL("CREATE INDEX IF NOT EXISTS idx_ReceivedLoraMessageData_subtype_created "
                       "ON ReceivedLoraMessageData (MessageSubTypeName, CreatedDate)")
        table = BluetoothSerialPortData()
        db.ensure_table_created(table)
        table = TimeOnAirData()
        db.ensure_table_created(table)
        table = Sequences()
        db.ensure_table_created(table)

    @classmethod
    def _ensure_message_stats_columns(cls) -> None:
        # Add any MessageStatsData columns missing from an existing (pre-upgrade) table.
        # ensure_table_created() is CREATE IF NOT EXISTS, so it never alters an old table.
        db = cls.db
        for column_name, column_type in MessageStatsData.columns:
            exists = db.get_scalar_by_SQL(
                "SELECT COUNT(*) FROM pragma_table_info('MessageStatsData') WHERE name = ?",
                (column_name,))
            if not exists:
                db.execute_SQL("ALTER TABLE MessageStatsData ADD COLUMN " + column_name +
                               " " + DataMapping.get_database_type(column_type))

    @classmethod
    def drop_all_tables(cls) -> None:
        DatabaseHelper.WiRocLogger.debug("DatabaseHelper::drop_all_tables()")
        cls.init()
        db = cls.db
        table = SettingData()
        db.drop_table(table)
        table = ErrorCodeData()
        db.drop_table(table)
        table = ChannelData()
        db.drop_table(table)
        table = MessageBoxData()
        db.drop_table(table)
        table = MessageBoxArchiveData()
        db.drop_table(table)
        table = SubscriberData()
        db.drop_table(table)
        table = MessageTypeData()
        db.drop_table(table)
        table = TransformData()
        db.drop_table(table)
        table = SubscriptionData()
        db.drop_table(table)
        table = MessageSubscriptionData()
        db.drop_table(table)
        table = MessageSubscriptionArchiveData()
        db.drop_table(table)
        table = InputAdapterInstances()
        db.drop_table(table)
        table = BlenoPunchData()
        db.drop_table(table)
        table = TestPunchData()
        db.drop_table(table)
        table = RepeaterMessageBoxData()
        db.drop_table(table)
        table = RepeaterMessageBoxArchiveData()
        db.drop_table(table)
        table = BluetoothSerialPortData()
        db.drop_table(table)
        table = ReceivedLoraMessageData()
        db.drop_table(table)
        table = TimeOnAirData()
        db.drop_table(table)
        table = Sequences()
        db.drop_table(table)

    @classmethod
    def truncate_setup_tables(cls) -> None:
        DatabaseHelper.WiRocLogger.debug("DatabaseHelper::truncate_setup_tables()")
        cls.init()
        db = cls.db
        db.execute_SQL("DELETE FROM SubscriptionData")
        db.execute_SQL("DELETE FROM TransformData")
        db.execute_SQL("DELETE FROM InputAdapterInstances")
        db.execute_SQL("DELETE FROM SubscriberData")
        db.execute_SQL("DELETE FROM MessageTypeData")
        db.execute_SQL("DELETE FROM MessageSubscriptionData")

    @classmethod
    def delete_punches(cls) -> None:
        DatabaseHelper.WiRocLogger.debug("DatabaseHelper::delete_punches()")
        cls.init()
        db = cls.db
        db.execute_SQL("DELETE FROM BlenoPunchData")
        db.execute_SQL("DELETE FROM MessageSubscriptionArchiveData")
        db.execute_SQL("DELETE FROM MessageSubscriptionData")
        db.execute_SQL("DELETE FROM MessageBoxArchiveData")
        db.execute_SQL("DELETE FROM MessageBoxData")
        db.execute_SQL("DELETE FROM TestPunchData")
        db.execute_SQL("DELETE FROM RepeaterMessageBoxData")
        db.execute_SQL("DELETE FROM RepeaterMessageBoxArchiveData")

    # Sequences
    @classmethod
    def get_next_punch_sequence_number(cls) -> int:
        cls.init()
        sql = "SELECT Value FROM Sequences WHERE Name = 'Punch'"
        current = cls.db.get_scalar_by_SQL(sql)
        if current is None:
            cls.db.execute_SQL("INSERT INTO Sequences (Name, Value) VALUES ('Punch', 1)")
            return 1
        next_val = current + 1
        cls.db.execute_SQL("UPDATE Sequences SET Value = ? WHERE Name = 'Punch'", (next_val,))
        return next_val

    # Settings
    @classmethod
    def save_setting(cls, settingData: SettingData) -> SettingData:
        cls.init()
        sd = cls.get_setting_by_key(settingData.Key)
        if sd is None:
            sd = cls.db.save_table_object(settingData, True)
        else:
            sd.Value = settingData.Value
            sd = cls.db.save_table_object(sd, True)
        return sd

    @classmethod
    def get_setting(cls, id: int) -> SettingData | None:
        cls.init()
        sd = cls.db.get_table_object(SettingData, str(id))
        return sd

    @classmethod
    def get_settings(cls) -> list[SettingData]:
        cls.init()
        rows = cls.db.get_table_objects(SettingData)
        return rows

    @classmethod
    def get_setting_by_key(cls, key: str) -> SettingData | None:
        cls.init()
        row_list = cls.db.get_table_objects_by_SQL(SettingData, "SELECT * FROM SettingData WHERE Key = '" + key + "'")
        if len(row_list) == 0:
            return None
        return row_list[0]

    @classmethod
    def get_error_codes(cls) -> list[ErrorCodeData]:
        cls.init()
        rows = cls.db.get_table_objects(ErrorCodeData)
        return [row for row in rows if len(row.Message) > 0]

    @classmethod
    def save_error_code(cls, errorCodeData: ErrorCodeData) -> int:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(SubscriberData, "SELECT * FROM ErrorCodeData WHERE Code = '" +
                                               errorCodeData.Code + "'")
        if len(rows) > 0:
            errorCodeData.id = rows[0].id

        return cls.db.save_table_object(errorCodeData, False)

    # Subscriber
    @classmethod
    def save_subscriber(cls, subscriberData: SubscriberData) -> int:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(SubscriberData, "SELECT * FROM SubscriberData WHERE TypeName = '" +
                                               subscriberData.TypeName + "' and InstanceName = '" +
                                               subscriberData.InstanceName + "'")
        if len(rows) == 0:
            return cls.db.save_table_object(subscriberData, False)
        else:
            # nothing to update
            return rows[0].id

    @classmethod
    def get_subscribers(cls) -> list[SubscriberView]:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(
                SubscriberView, "SELECT "
                "SubscriberData.id, SubscriberData.TypeName, SubscriberData.InstanceName, "
                "SubscriptionData.Enabled, MsgIn.Name MessageInName, MsgIn.MessageSubTypeName MessageInSubTypeName, "
                "MsgOut.Name MessageOutName, MsgOut.MessageSubTypeName MessageOutSubTypeName, "
                "TransformData.Enabled as TransformEnabled, "
                "TransformData.Name as TransformName "
                "from SubscriptionData JOIN SubscriberData "
                "ON SubscriptionData.SubscriberId = SubscriberData.Id "
                "JOIN TransformData ON TransformData.Id = SubscriptionData.TransformId "
                "JOIN MessageTypeData MsgIn on MsgIn.Id = TransformData.InputMessageTypeId "
                "JOIN MessageTypeData MsgOut on MsgOut.Id = TransformData.OutputMessageTypeId")
        return rows

    @classmethod
    def get_subscriber_by_subscription_id(cls, subscriptionId: int) -> list[SubscriberView]:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(
            SubscriberView,
            "SELECT "
            "SubscriberData.id, SubscriberData.TypeName, SubscriberData.InstanceName, "
            "SubscriptionData.Enabled, MsgIn.Name MessageInName, MsgIn.MessageSubTypeName MessageInSubTypeName, "
            "MsgOut.Name MessageOutName, MsgOut.MessageSubTypeName MessageOutSubTypeName, "
            "TransformData.Enabled as TransformEnabled, "
            "TransformData.Name as TransformName "
            "from SubscriptionData JOIN SubscriberData "
            "ON SubscriptionData.SubscriberId = SubscriberData.Id "
            "JOIN TransformData ON TransformData.Id = SubscriptionData.TransformId "
            "JOIN MessageTypeData MsgIn on MsgIn.Id = TransformData.InputMessageTypeId "
            "JOIN MessageTypeData MsgOut on MsgOut.Id = TransformData.OutputMessageTypeId "
            "WHERE SubscriptionData.id = %s" % subscriptionId)
        return rows

    @classmethod
    def save_message_type(cls, messageTypeData: MessageTypeData) -> MessageTypeData | int:
        cls.init()
        sql = "SELECT * FROM MessageTypeData WHERE Name = ? AND MessageSubTypeName = ?"
        rows = cls.db.get_table_objects_by_SQL(MessageTypeData, sql, (messageTypeData.Name, messageTypeData.MessageSubTypeName))
        if len(rows) == 0:
            return cls.db.save_table_object(messageTypeData, False)
        else:
            # nothing to update
            return rows[0].id

    # Transforms
    @classmethod
    def save_transform(cls, transformData: TransformData) -> int:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(TransformData, "SELECT * FROM TransformData WHERE Name = '" +
                                                              transformData.Name + "'")
        if len(rows) > 0:
            transformData.id = rows[0].id
        return cls.db.save_table_object(transformData, False)

    @classmethod
    def set_transform_enabled(cls, enabled: bool, transformName: str) -> None:
        cls.init()
        dbValue = DataMapping.get_database_value(enabled)
        sql = ("UPDATE TransformData SET Enabled = " + str(dbValue) + " " +
               "WHERE TransformData.Name = '" + transformName + "'")
        DatabaseHelper.WiRocLogger.debug(sql)
        cls.db.execute_SQL(sql)

    # Subscriptions
    @classmethod
    def save_subscription(cls, subscriptionData: SubscriptionData) -> int:
        cls.init()
        rows = cls.db.get_table_objects_by_SQL(SubscriptionData,
                                               "SELECT * FROM SubscriptionData WHERE "
                                               "SubscriberId = " + str(subscriptionData.SubscriberId) +
                                               " and TransformId = " + str(subscriptionData.TransformId))
        if len(rows) > 0:
            subscriptionData.id = rows[0].id
        return cls.db.save_table_object(subscriptionData, False)

    @classmethod
    def get_subscriptions_by_input_message_type_id(cls, messageTypeId: int) -> list[SubscriptionData]:
        cls.init()
        sql = ("SELECT SubscriptionData.* FROM TransformData JOIN SubscriptionData "
               "ON TransformData.id = SubscriptionData.TransformId "
               "WHERE TransformData.Enabled = 1 AND SubscriptionData.Enabled = 1 AND "
               "InputMessageTypeID = " + str(messageTypeId))
        rows = cls.db.get_table_objects_by_SQL(SubscriptionData, sql)
        return rows

    @classmethod
    def get_subscription_view_by_input_message_type(cls, messageTypeName: str, messageSubTypeName: str) -> list[SubscriptionViewData]:
        cls.init()
        sql = ("SELECT SubscriptionData.*, TransformData.Name as TransformName, SubscriberData.TypeName as SubscriberTypeName "
               "FROM TransformData JOIN SubscriptionData ON TransformData.id = SubscriptionData.TransformId "
               "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
               "JOIN MessageTypeData ON MessageTypeData.id = TransformData.InputMessageTypeID "
               "WHERE TransformData.Enabled = 1 AND SubscriptionData.Enabled = 1 AND "
               "MessageTypeData.Name = '" + str(messageTypeName) + "' AND MessageSubTypeName = '" + str(messageSubTypeName) + "'")
        rows = cls.db.get_table_objects_by_SQL(SubscriptionViewData, sql)
        return rows

    @classmethod
    def update_subscriptions(cls, enabled: bool, deleteAfterSent: bool, subscriberTypeName: str) -> None:
        cls.init()
        sql = ("UPDATE SubscriptionData SET Enabled = " + str(1 if enabled else 0) + ", "
               "DeleteAfterSent = " + str(1 if deleteAfterSent else 0) + " WHERE SubscriberId IN "
               "(SELECT id from SubscriberData WHERE SubscriberData.TypeName = '" + str(subscriberTypeName) + "')")
        cls.db.execute_SQL(sql)

    @classmethod
    def update_subscription(cls, enabled: bool, deleteAfterSent: bool, subscriberTypeName: str, transformName: str, maxTries: int | None = None) -> None:
        cls.init()
        maxTriesSQL = ""
        if maxTries is not None:
            maxTriesSQL = ", MaxTries = " + str(maxTries)
        sql = ("UPDATE SubscriptionData SET Enabled = " + str(1 if enabled else 0) + ", "
               "DeleteAfterSent = " + str(1 if deleteAfterSent else 0) +
               maxTriesSQL + " WHERE SubscriberId IN "
               "(SELECT id from SubscriberData WHERE SubscriberData.TypeName = '" + str(subscriberTypeName) + "') "
               "AND TransformId IN "
               "(SELECT id from TransformData WHERE TransformData.Name = '" + str(transformName) + "') ")
        cls.db.execute_SQL(sql)

    # MessageSubscriptions
    @classmethod
    def get_no_of_message_subscriptions_by_message_box_id(cls, msgBoxId: int) -> int:
        cls.init()
        sql = "SELECT count(*) FROM MessageSubscriptionData WHERE MessageBoxId = %s" % msgBoxId
        no = cls.db.get_scalar_by_SQL(sql)
        return no

    @classmethod
    def update_messageid(cls, subscriptionId: int, messageID: bytearray) -> None:
        cls.init()
        sql = "UPDATE MessageSubscriptionData SET MessageID = ? WHERE id = ?"
        cls.db.execute_SQL(sql, (messageID, subscriptionId))

    @classmethod
    def save_message_subscription(cls, messageSubscription: MessageSubscriptionData) -> None:
        cls.init()
        cls.db.save_table_object(messageSubscription, False)

    @classmethod
    def archive_message_subscription_view_after_sent(cls, messageSubscriptionId: int) -> None:
        cls.init()
        messageSubscriptionView = DatabaseHelper.get_message_subscriptions_view_by_id(messageSubscriptionId)
        msa = MessageSubscriptionArchiveData()
        msa.OrigId = messageSubscriptionView.id
        msa.MessageID = messageSubscriptionView.MessageID
        msa.AckReceivedFromReceiver = messageSubscriptionView.AckReceivedFromReceiver
        msa.SentDate = datetime.now()
        msa.NoOfSendTries = messageSubscriptionView.NoOfSendTries + 1
        msa.FindAdapterTryDate = messageSubscriptionView.FindAdapterTryDate
        msa.FindAdapterTries = messageSubscriptionView.FindAdapterTries
        msa.SendFailedDate = messageSubscriptionView.SendFailedDate
        msa.AckReceivedDate = messageSubscriptionView.AckReceivedDate
        msa.Delay = messageSubscriptionView.Delay
        msa.RetryDelay = messageSubscriptionView.RetryDelay
        msa.FindAdapterRetryDelay = messageSubscriptionView.FindAdapterRetryDelay
        msa.MessageBoxId = messageSubscriptionView.MessageBoxId
        msa.SubscriptionId = messageSubscriptionView.SubscriptionId
        msa.SubscriberTypeName = messageSubscriptionView.SubscriberTypeName
        msa.TransformName = messageSubscriptionView.TransformName
        cls.db.save_table_object(msa, False)
        cls.db.delete_table_object(MessageSubscriptionData, messageSubscriptionView.id)
        remainingMsgSub = cls.get_no_of_message_subscriptions_by_message_box_id(messageSubscriptionView.MessageBoxId)
        if remainingMsgSub == 0:
            cls.archive_message_box(messageSubscriptionView.MessageBoxId)

    @classmethod
    def archive_message_subscription_view_not_sent(cls, messageSubscriptionId: int) -> None:
        cls.init()
        messageSubscriptionView = DatabaseHelper.get_message_subscriptions_view_by_id(messageSubscriptionId)
        msa = MessageSubscriptionArchiveData()
        msa.OrigId = messageSubscriptionView.id
        msa.MessageID = messageSubscriptionView.MessageID
        msa.AckReceivedFromReceiver = messageSubscriptionView.AckReceivedFromReceiver
        msa.SentDate = messageSubscriptionView.SentDate
        if messageSubscriptionView.SendFailedDate is None:
            msa.SendFailedDate = datetime.now()
        else:
            msa.SendFailedDate = messageSubscriptionView.SendFailedDate
        msa.FindAdapterTryDate = messageSubscriptionView.FindAdapterTryDate
        msa.FindAdapterTries = messageSubscriptionView.FindAdapterTries
        msa.NoOfSendTries = messageSubscriptionView.NoOfSendTries
        msa.AckReceivedDate = messageSubscriptionView.AckReceivedDate
        msa.Delay = messageSubscriptionView.Delay
        msa.RetryDelay = messageSubscriptionView.RetryDelay
        msa.FindAdapterRetryDelay = messageSubscriptionView.FindAdapterRetryDelay
        msa.MessageBoxId = messageSubscriptionView.MessageBoxId
        msa.SubscriptionId = messageSubscriptionView.SubscriptionId
        msa.SubscriberTypeName = messageSubscriptionView.SubscriberTypeName
        msa.TransformName = messageSubscriptionView.TransformName
        cls.db.save_table_object(msa, False)
        cls.db.delete_table_object(MessageSubscriptionData, messageSubscriptionView.id)
        remainingMsgSub = cls.get_no_of_message_subscriptions_by_message_box_id(messageSubscriptionView.MessageBoxId)
        if remainingMsgSub == 0:
            cls.archive_message_box(messageSubscriptionView.MessageBoxId)

    @classmethod
    def increment_send_tries_and_set_sent_date(cls, messageSubscriptionId: int, retryDelay: float, sentDate: datetime) -> None:
        cls.init()
        msa = cls.db.get_table_object(MessageSubscriptionData, messageSubscriptionId)
        if msa is None:
            return None
        msa.SentDate = sentDate
        msa.NoOfSendTries = msa.NoOfSendTries + 1
        msa.FindAdapterTryDate = None
        msa.FindAdapterTries = 0
        # this method is called for messages that wait for an ack before being archived
        # we set a RetryDelay below to block it from being sent again until it timed out so no need to keep
        # the FetchedForSending block anymore.
        msa.FetchedForSending = None
        msa.RetryDelay = retryDelay
        msa.FindAdapterRetryDelay = 0
        cls.db.save_table_object(msa, False)

    @classmethod
    def clear_fetched_for_sending(cls, messageSubscriptionId: int) -> None:
        cls.init()
        msa = cls.db.get_table_object(MessageSubscriptionData, messageSubscriptionId)
        if msa is None:
            # row can be deleted by the background archive process while it is fetched here
            return None
        msa.FetchedForSending = None
        cls.db.save_table_object(msa, False)

    @classmethod
    def increment_send_tries_and_set_send_failed_date(cls, messageSubscriptionId: int, retryDelay: float, sendFailureDate: datetime) -> None:
        cls.init()
        msa = cls.db.get_table_object(MessageSubscriptionData, messageSubscriptionId)
        if msa is None:
            return None
        msa.SendFailedDate = sendFailureDate
        msa.NoOfSendTries = msa.NoOfSendTries + 1
        msa.FindAdapterTryDate = None
        msa.FindAdapterTries = 0
        msa.FetchedForSending = None
        msa.RetryDelay = retryDelay
        msa.FindAdapterRetryDelay = 0
        cls.db.save_table_object(msa, False)

    @classmethod
    def defer_message_subscription(cls, messageSubscriptionId: int, retryDelay: float) -> None:
        # Used when the radio refused locally (mesh NA/NN): nothing was sent, so the send try must not
        # count, only the next attempt move further into the future.
        cls.init()
        msa = cls.db.get_table_object(MessageSubscriptionData, messageSubscriptionId)
        if msa is None:
            return None
        if msa.SentDate is not None:
            # the retry-delay check measures from SentDate, so include the time already elapsed
            retryDelay += int((datetime.now() - msa.SentDate).total_seconds() * 1000000)
        else:
            msa.SendFailedDate = datetime.now()
        msa.FetchedForSending = None
        msa.RetryDelay = retryDelay
        cls.db.save_table_object(msa, False)

    @classmethod
    def increment_find_adapter_tries_and_set_find_adapter_try_date(cls, messageSubscriptionId: int, retryDelay: float) -> None:
        cls.init()
        msa = cls.db.get_table_object(MessageSubscriptionData, messageSubscriptionId)
        if msa is None:
            return None
        msa.FindAdapterTryDate = datetime.now()
        msa.FindAdapterTries = msa.FindAdapterTries + 1
        msa.FindAdapterRetryDelay = retryDelay
        cls.db.save_table_object(msa, False)

    @classmethod
    def set_ack_received_from_receiver_on_repeater_lora_ack_message_subscription(cls, messageID: bytearray) -> None:
        cls.init()
        sql = ("SELECT MessageSubscriptionData.* FROM MessageSubscriptionData JOIN SubscriptionData "
               "ON SubscriptionData.id = MessageSubscriptionData.SubscriptionId "
               "JOIN TransformData ON SubscriptionData.TransformId = TransformData.id "
               "WHERE TransformData.Name IN ('RepeaterSIMessageToLoraAckTransform', 'RepeaterSIMessageDoubleToLoraAckTransform') AND "
               "MessageSubscriptionData.MessageID = ? ORDER BY SentDate asc LIMIT 2")
        rows = cls.db.get_table_objects_by_SQL(MessageSubscriptionData, sql, (messageID,))

        for msd in rows:
            msd.AckReceivedFromReceiver = True
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::set_ack_received_from_receiver_on_repeater_lora_ack_message_subscription(): The ack sent from repeater to sender should indicate the message has been received by receiver")
            cls.db.save_table_object(msd, False)

    @classmethod
    def archive_lora_ack_message_subscription(cls, messageID: bytearray):
        cls.init()
        sql = ("SELECT MessageSubscriptionData.* FROM MessageSubscriptionData JOIN SubscriptionData "
               "ON SubscriptionData.id = MessageSubscriptionData.SubscriptionId "
               "JOIN TransformData ON SubscriptionData.TransformId = TransformData.id "
               "WHERE (TransformData.Name = 'LoraSIMessageToLoraAckTransform' OR TransformData.Name = 'LoraSIMessageDoubleToLoraAckTransform') AND "
               "MessageSubscriptionData.MessageID = ?")
        rows = cls.db.get_table_objects_by_SQL(MessageSubscriptionData, sql, (messageID, ))

        if len(rows) > 0:
            now = datetime.now()
            msd = rows[0]
            msa = MessageSubscriptionArchiveData()
            msa.OrigId = msd.id
            msa.MessageID = msd.MessageID
            msa.AckReceivedFromReceiver = msd.AckReceivedFromReceiver
            msa.SentDate = msd.SentDate
            msa.SendFailedDate = msd.SendFailedDate
            msa.FindAdapterTryDate = msd.FindAdapterTryDate
            msa.FindAdapterTries = msd.FindAdapterTries
            msa.NoOfSendTries = msd.NoOfSendTries
            msa.Delay = msd.Delay
            msa.RetryDelay = msd.RetryDelay
            msa.FindAdapterRetryDelay = msd.FindAdapterRetryDelay
            msa.AckReceivedDate = now
            msa.MessageBoxId = msd.MessageBoxId
            msa.SubscriptionId = msd.SubscriptionId
            subscriberView = DatabaseHelper.get_subscriber_by_subscription_id(msd.SubscriptionId)
            if len(subscriberView) > 0:
                msa.SubscriberTypeName = subscriberView[0].TypeName
                msa.TransformName = subscriberView[0].TransformName
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::archive_lora_ack_message_subscription(): Archive ack message because it was already sent when SIMessage was received")
            cls.db.save_table_object(msa, False)
            cls.db.delete_table_object(MessageSubscriptionData, msd.id)
            remainingMsgSub = cls.get_no_of_message_subscriptions_by_message_box_id(msd.MessageBoxId)
            if remainingMsgSub == 0:
                cls.archive_message_box(msd.MessageBoxId)

    @classmethod
    def archive_repeater_lora_message_subscriptions_after_ack(cls, messageID: bytearray, rssiValue: int, ackLinkQuality: int):
        # This method and archive_message_subscriptions_after_ack() are similar, this one only archives "repeater"
        # messages. It does so even if the ack matches a message sent long time ago.
        # archive_message_subscriptions_after_ack() archives all types of messages (including repeater) 
        # but only if the message was sent within the last 60 seconds. 
        #
        # This method doesn't have the time check, so will archive messages even if not sent yet.
        # This is useful if we see an ack meant for the sender (no need to forward it then). 
        #
        
        cls.init()
        sql = ("SELECT MessageSubscriptionData.* FROM MessageSubscriptionData JOIN SubscriptionData "
               "ON SubscriptionData.id = MessageSubscriptionData.SubscriptionId "
               "JOIN TransformData ON SubscriptionData.TransformId = TransformData.id "
               "WHERE (TransformData.Name = 'RepeaterSIMessageToLoraTransform' OR "
               "TransformData.Name = 'RepeaterStatusToLoraTransform' OR "
               "TransformData.Name = 'RepeaterSIMessageDoubleToLoraTransform') AND "
               "MessageSubscriptionData.MessageID = ? ORDER BY SentDate asc LIMIT 2")
        rows = cls.db.get_table_objects_by_SQL(MessageSubscriptionData, sql, (messageID, ))

        for msd in rows:
            now = datetime.now()
            msa = MessageSubscriptionArchiveData()
            msa.OrigId = msd.id
            msa.MessageID = msd.MessageID
            msa.AckReceivedFromReceiver = msd.AckReceivedFromReceiver
            msa.SentDate = msd.SentDate
            msa.SendFailedDate = msd.SendFailedDate
            msa.FindAdapterTryDate = msd.FindAdapterTryDate
            msa.FindAdapterTries = msd.FindAdapterTries
            msa.NoOfSendTries = msd.NoOfSendTries
            msa.Delay = msd.Delay
            msa.RetryDelay = msd.RetryDelay
            msa.FindAdapterRetryDelay = msd.FindAdapterRetryDelay
            msa.AckReceivedDate = now
            msa.AckRSSIValue = rssiValue
            msa.AckLinkQuality = ackLinkQuality
            msa.MessageBoxId = msd.MessageBoxId
            msa.SubscriptionId = msd.SubscriptionId
            subscriberView = DatabaseHelper.get_subscriber_by_subscription_id(msd.SubscriptionId)
            if len(subscriberView) > 0:
                msa.SubscriberTypeName = subscriberView[0].TypeName
                msa.TransformName = subscriberView[0].TransformName
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::archive_repeater_lora_message_subscription_after_ack(): Archive message because it was already received by receiver")
            cls.db.save_table_object(msa, False)
            cls.db.delete_table_object(MessageSubscriptionData, msd.id)
            remainingMsgSub = cls.get_no_of_message_subscriptions_by_message_box_id(msd.MessageBoxId)
            if remainingMsgSub == 0:
                cls.archive_message_box(msd.MessageBoxId)

    @classmethod
    def archive_message_subscriptions_after_ack(cls, messageID: bytearray, ackRSSIValue: int, ackLinkQuality: int):
        # Archiving is limited to those messages recently sent. We don't expect to receive ack,
        # for messages sent long ago, or for messages not yet sent. So to reduce the risk that we archive
        # a message that shouldn't be archived (due to receiving ack with corrupt hash, or if two 
        # messages has same hash) we limit it to recently sent message.
        #
        # Possible negative consequnce: If receiver is really slow sending back ack then we will not archive
        # the message even if we receive the ack. And then we will keep trying to send the message, and increase congestion.
        #
        cls.init()
        sixtySecondsAgo = datetime.now() - timedelta(seconds=60)
        # Oldest first: acks arrive in the order the messages were sent, so when two
        # messages share a hash the ack belongs to the older one.
        sql = ("SELECT MessageSubscriptionData.* FROM MessageSubscriptionData WHERE "
               "MessageID = ? AND SentDate > ? ORDER BY SentDate asc LIMIT 2")
        rows = cls.db.get_table_objects_by_SQL(MessageSubscriptionData, sql, (messageID, sixtySecondsAgo))

        for msd in rows:
            now = datetime.now()
            msa = MessageSubscriptionArchiveData()
            msa.OrigId = msd.id
            msa.MessageID = msd.MessageID
            msa.AckReceivedFromReceiver = msd.AckReceivedFromReceiver
            msa.SentDate = msd.SentDate
            msa.SendFailedDate = msd.SendFailedDate
            msa.FindAdapterTryDate = msd.FindAdapterTryDate
            msa.FindAdapterTries = msd.FindAdapterTries
            msa.NoOfSendTries = msd.NoOfSendTries
            msa.AckReceivedDate = now
            msa.Delay = msd.Delay
            msa.RetryDelay = msd.RetryDelay
            msa.FindAdapterRetryDelay = msd.FindAdapterRetryDelay
            msa.MessageBoxId = msd.MessageBoxId
            msa.AckRSSIValue = ackRSSIValue
            msa.AckLinkQuality = ackLinkQuality
            msa.SubscriptionId = msd.SubscriptionId
            subscriberView = DatabaseHelper.get_subscriber_by_subscription_id(msd.SubscriptionId)
            if len(subscriberView) > 0:
                msa.SubscriberTypeName = subscriberView[0].TypeName
                msa.TransformName = subscriberView[0].TransformName
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::archive_message_subscriptions_after_ack(): Archive message, messageID " + Utils.GetDataInHex(messageID, logging.DEBUG))
            cls.db.save_table_object(msa, False)
            cls.db.delete_table_object(MessageSubscriptionData, msd.id)
            remainingMsgSub = cls.get_no_of_message_subscriptions_by_message_box_id(msd.MessageBoxId)
            if remainingMsgSub == 0:
                cls.archive_message_box(msd.MessageBoxId)

    @classmethod
    def get_no_of_lora_messages_sent_not_acked(cls, startTime: datetime, endTime: datetime) -> int:
        cls.init()
        selectSQL = ("select sum(NoOfSendTries) from "
                     "(select sum(CASE WHEN MessageSubscriptionArchiveData.SendFailedDate is not null THEN NoOfSendTries ELSE NoOfSendTries-1 END) as NoOfSendTries from MessageSubscriptionArchiveData "
                     "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                     "where MessageSubscriptionArchiveData.SentDate >= ? and MessageSubscriptionArchiveData.SentDate < ? and "
                     "MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' and MessageBoxArchiveData.MessageTypeName <> 'STATUS' "
                     "and (MessageSubscriptionArchiveData.AckReceivedDate is not null or MessageSubscriptionArchiveData.SendFailedDate is not null) "
                     "union "
                     "select sum(CASE WHEN MessageSubscriptionData.SendFailedDate is not null THEN NoOfSendTries ELSE NoOfSendTries-1 END) as NoOfSendTries from MessageSubscriptionData "
                     "join SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                     "join SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                     "join MessageBoxData on MessageSubscriptionData.MessageBoxId = MessageBoxData.Id "
                     "where MessageSubscriptionData.SentDate >= ? and MessageSubscriptionData.SentDate < ? and "
                     "SubscriberData.TypeName = 'LORA' and MessageBoxData.MessageTypeName <> 'STATUS' "
                     "and (MessageSubscriptionData.AckReceivedDate is not null or MessageSubscriptionData.SendFailedDate is not null));")

        noOfMessages = cls.db.get_scalar_by_SQL(selectSQL, (startTime,endTime, startTime, endTime))
        if noOfMessages is None:
            return 0
        return noOfMessages

    @classmethod
    def get_if_all_lora_punches_succeeded(cls, startTime: datetime, endTime: datetime) -> bool:
        cls.init()
        # is there any messages that failed all retries?
        selectSQL = ("select count(*) from MessageSubscriptionArchiveData "
                     "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                     "where MessageSubscriptionArchiveData.SendFailedDate >= ? and MessageSubscriptionArchiveData.SendFailedDate < ?;")
        noOfMessages = cls.db.get_scalar_by_SQL(selectSQL, (startTime,endTime))
        return noOfMessages == 0

    @classmethod
    def get_no_of_received_lora_single_punch_messages(cls, startTime: datetime, endTime: datetime) -> int:
        cls.init()
        sql = ("SELECT COUNT(1) FROM ReceivedLoraMessageData "
               "WHERE MessageSubTypeName = 'SIMessage' AND CreatedDate >= ? AND CreatedDate < ?")
        return cls.db.get_scalar_by_SQL(sql, (startTime, endTime)) or 0

    @classmethod
    def get_no_of_received_lora_double_punch_messages(cls, startTime: datetime, endTime: datetime) -> int:
        cls.init()
        sql = ("SELECT COUNT(1) FROM ReceivedLoraMessageData "
               "WHERE MessageSubTypeName = 'SIMessageDouble' AND CreatedDate >= ? AND CreatedDate < ?")
        return cls.db.get_scalar_by_SQL(sql, (startTime, endTime)) or 0

    @classmethod
    def get_no_of_received_lora_status_messages(cls, startTime: datetime, endTime: datetime) -> int:
        cls.init()
        sql = ("SELECT COUNT(1) FROM ReceivedLoraMessageData "
               "WHERE MessageSubTypeName IN ('Status', 'Status2') AND CreatedDate >= ? AND CreatedDate < ?")
        return cls.db.get_scalar_by_SQL(sql, (startTime, endTime)) or 0

    @classmethod
    def get_no_of_sent_lora_single_punch_messages(cls, startTime: datetime, endTime: datetime) -> int:
        # NOTE: SentDate is only the timestamp of the last send attempt. Earlier retries may have
        # occurred before startTime even if SentDate falls within the window. Since endTime is
        # typically "now" this is an acceptable approximation.
        cls.init()
        archiveSQL = ("SELECT SUM(NoOfSendTries) FROM MessageSubscriptionArchiveData "
                      "JOIN MessageBoxArchiveData ON MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                      "WHERE MessageSubscriptionArchiveData.SentDate >= ? AND MessageSubscriptionArchiveData.SentDate < ? "
                      "AND MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                      "AND MessageBoxArchiveData.MessageSubTypeName = 'SIMessage'")
        archiveCount = cls.db.get_scalar_by_SQL(archiveSQL, (startTime, endTime))

        activeSQL = ("SELECT SUM(MessageSubscriptionData.NoOfSendTries) FROM MessageSubscriptionData "
                     "JOIN SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                     "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                     "JOIN MessageBoxData ON MessageSubscriptionData.MessageBoxId = MessageBoxData.Id "
                     "WHERE MessageSubscriptionData.SentDate >= ? AND MessageSubscriptionData.SentDate < ? "
                     "AND SubscriberData.TypeName = 'LORA' "
                     "AND MessageBoxData.MessageSubTypeName = 'SIMessage'")
        activeCount = cls.db.get_scalar_by_SQL(activeSQL, (startTime, endTime))

        return (activeCount or 0) + (archiveCount or 0)

    @classmethod
    def get_no_of_sent_lora_double_punch_messages(cls, startTime: datetime, endTime: datetime) -> int:
        # NOTE: SentDate is only the timestamp of the last send attempt. Earlier retries may have
        # occurred before startTime even if SentDate falls within the window. Since endTime is
        # typically "now" this is an acceptable approximation.
        cls.init()
        archiveSQL = ("SELECT SUM(NoOfSendTries) FROM MessageSubscriptionArchiveData "
                      "JOIN MessageBoxArchiveData ON MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                      "WHERE MessageSubscriptionArchiveData.SentDate >= ? AND MessageSubscriptionArchiveData.SentDate < ? "
                      "AND MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                      "AND MessageBoxArchiveData.MessageSubTypeName = 'SIMessageDouble'")
        archiveCount = cls.db.get_scalar_by_SQL(archiveSQL, (startTime, endTime))

        activeSQL = ("SELECT SUM(MessageSubscriptionData.NoOfSendTries) FROM MessageSubscriptionData "
                     "JOIN SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                     "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                     "JOIN MessageBoxData ON MessageSubscriptionData.MessageBoxId = MessageBoxData.Id "
                     "WHERE MessageSubscriptionData.SentDate >= ? AND MessageSubscriptionData.SentDate < ? "
                     "AND SubscriberData.TypeName = 'LORA' "
                     "AND MessageBoxData.MessageSubTypeName = 'SIMessageDouble'")
        activeCount = cls.db.get_scalar_by_SQL(activeSQL, (startTime, endTime))

        return (activeCount or 0) + (archiveCount or 0)

    @classmethod
    def get_no_of_sent_lora_status_messages(cls, startTime: datetime, endTime: datetime) -> int:
        # NOTE: SentDate is only the timestamp of the last send attempt. Earlier retries may have
        # occurred before startTime even if SentDate falls within the window. Since endTime is
        # typically "now" this is an acceptable approximation.
        cls.init()
        archiveSQL = ("SELECT SUM(NoOfSendTries) FROM MessageSubscriptionArchiveData "
                      "JOIN MessageBoxArchiveData ON MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                      "WHERE MessageSubscriptionArchiveData.SentDate >= ? AND MessageSubscriptionArchiveData.SentDate < ? "
                      "AND MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                      "AND MessageBoxArchiveData.MessageSubTypeName = 'Status'")
        archiveCount = cls.db.get_scalar_by_SQL(archiveSQL, (startTime, endTime))

        activeSQL = ("SELECT SUM(MessageSubscriptionData.NoOfSendTries) FROM MessageSubscriptionData "
                     "JOIN SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                     "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                     "JOIN MessageBoxData ON MessageSubscriptionData.MessageBoxId = MessageBoxData.Id "
                     "WHERE MessageSubscriptionData.SentDate >= ? AND MessageSubscriptionData.SentDate < ? "
                     "AND SubscriberData.TypeName = 'LORA' "
                     "AND MessageBoxData.MessageSubTypeName = 'Status'")
        activeCount = cls.db.get_scalar_by_SQL(activeSQL, (startTime, endTime))

        return (activeCount or 0) + (archiveCount or 0)

    _resubmitColMap = {'LORA': 'ResubmittedLora', 'SIRAP': 'ResubmittedSirap', 'ROC': 'ResubmittedRoc'}

    @classmethod
    def any_active_lora_subscriptions_not_acked(cls) -> bool:
        """Check if there are any active LORA message subscriptions not yet acked. LORA uses AckReceivedDate."""
        cls.init()
        sql = ("SELECT COUNT(1) FROM MessageSubscriptionData "
               "JOIN SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
               "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
               "WHERE SubscriberData.TypeName = 'LORA' "
               "AND MessageSubscriptionData.AckReceivedDate IS NULL")
        count = cls.db.get_scalar_by_SQL(sql)
        return (count or 0) > 0

    @classmethod
    def any_active_sent_subscriptions(cls, typeName: str) -> bool:
        """Check if there are any active subscriptions being sent for a given subscriber type (SIRAP, ROC, etc.)."""
        cls.init()
        sql = ("SELECT COUNT(1) FROM MessageSubscriptionData "
               "JOIN SubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
               "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
               "WHERE SubscriberData.TypeName = ? "
               "AND MessageSubscriptionData.SentDate IS NOT NULL")
        count = cls.db.get_scalar_by_SQL(sql, (typeName,))
        return (count or 0) > 0

    @classmethod
    def last_sirap_subscription_failed(cls) -> bool:
        """Check if the most recent SIRAP subscription in the archive has a SendFailedDate (i.e. failed)."""
        cls.init()
        sql = ("SELECT MessageSubscriptionArchiveData.SendFailedDate FROM MessageSubscriptionArchiveData "
               "WHERE MessageSubscriptionArchiveData.SubscriberTypeName = 'SIRAP' "
               "ORDER BY OrigId DESC LIMIT 1")
        sendFailedDate = cls.db.get_scalar_by_SQL(sql)
        return sendFailedDate is not None

    @classmethod
    def get_failed_lora_messages(cls, startTime: datetime, endTime: datetime) -> list[MessageBoxArchiveData]:
        """Get failed LORA messages for resubmit. LORA has extra conditions (ack not received, not Status)."""
        cls.init()
        selectSQL = ("select MessageBoxArchiveData.* from MessageSubscriptionArchiveData "
                     "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                     "where MessageSubscriptionArchiveData.SendFailedDate >= ? and MessageSubscriptionArchiveData.SendFailedDate < ? "
                     "and MessageSubscriptionArchiveData.AckReceivedDate IS NULL and MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                     "and MessageBoxArchiveData.MessageSubTypeName != 'Status' "
                     "and (MessageBoxArchiveData.ResubmittedLora = 0 or MessageBoxArchiveData.ResubmittedLora IS NULL)"
                     "order by MessageSubscriptionArchiveData.SendFailedDate desc LIMIT 1;")
        return cls.db.get_table_objects_by_SQL(MessageBoxArchiveData, selectSQL, (startTime, endTime))

    @classmethod
    def get_failed_messages(cls, startTime: datetime, endTime: datetime, typeName: str) -> list[MessageBoxArchiveData]:
        """Get failed messages for a given subscriber type (SIRAP, ROC)."""
        cls.init()
        resubmitCol = cls._resubmitColMap.get(typeName, 'ResubmittedSirap')
        selectSQL = (f"select MessageBoxArchiveData.* from MessageSubscriptionArchiveData "
                     "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                     "where MessageSubscriptionArchiveData.SendFailedDate >= ? and MessageSubscriptionArchiveData.SendFailedDate < ? "
                     f"and MessageSubscriptionArchiveData.SubscriberTypeName = ? "
                     f"and (MessageBoxArchiveData.{resubmitCol} = 0 or MessageBoxArchiveData.{resubmitCol} IS NULL) "
                     "order by MessageSubscriptionArchiveData.SendFailedDate desc LIMIT 1;")
        return cls.db.get_table_objects_by_SQL(MessageBoxArchiveData, selectSQL, (startTime, endTime, typeName))

    @classmethod
    def get_no_of_times_message_submitted_since_last_successful_send(cls, messageData: bytearray, typeName: str) -> int:
        """Count submissions of a message since the last successful send for a given subscriber type."""
        cls.init()
        selectLastSuccessSQL = ("SELECT SentDate FROM MessageSubscriptionArchiveData "
                                "WHERE MessageSubscriptionArchiveData.SubscriberTypeName = ? "
                                "AND MessageSubscriptionArchiveData.SendFailedDate IS NULL "
                                "ORDER BY id DESC LIMIT 1;")
        lastSuccessDate = cls.db.get_scalar_by_SQL(selectLastSuccessSQL, (typeName,))
        if lastSuccessDate is None:
            selectCountSQL = ("SELECT COUNT(MessageBoxArchiveData.OrigId) FROM MessageSubscriptionArchiveData "
                              "JOIN MessageBoxArchiveData ON MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                              "WHERE MessageSubscriptionArchiveData.SubscriberTypeName = ? "
                              "AND MessageBoxArchiveData.MessageData = ?;")
            count = cls.db.get_scalar_by_SQL(selectCountSQL, (typeName, messageData))
        else:
            selectCountSQL = ("SELECT COUNT(MessageBoxArchiveData.OrigId) FROM MessageSubscriptionArchiveData "
                              "JOIN MessageBoxArchiveData ON MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                              "WHERE MessageSubscriptionArchiveData.SubscriberTypeName = ? "
                              "AND MessageBoxArchiveData.MessageData = ? "
                              "AND MessageSubscriptionArchiveData.SentDate > ?;")
            count = cls.db.get_scalar_by_SQL(selectCountSQL, (typeName, messageData, lastSuccessDate))
        return count or 0

    @classmethod
    def get_no_of_times_lora_message_submitted_since_last_acked_message(cls, messageData: bytearray) -> int:
        cls.init()
        selectLastAckReceivedDateSQL = ("select MessageSubscriptionArchiveData.AckReceivedDate from MessageSubscriptionArchiveData "
                                        "where MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                                        "order by MessageSubscriptionArchiveData.AckReceivedDate desc LIMIT 1;")
        lastAckReceivedDate = cls.db.get_scalar_by_SQL(selectLastAckReceivedDateSQL)
        if lastAckReceivedDate is None:
            # No acked message yet, count all submissions
            selectCountSQL = ("select count(MessageBoxArchiveData.OrigId) from MessageSubscriptionArchiveData "
                              "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                              "where MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                              "and MessageBoxArchiveData.MessageData = ?;")
            count = cls.db.get_scalar_by_SQL(selectCountSQL, (messageData,))
        else:
            selectCountSQL = ("select count(MessageBoxArchiveData.OrigId) from MessageSubscriptionArchiveData "
                              "join MessageBoxArchiveData on MessageSubscriptionArchiveData.MessageBoxId = MessageBoxArchiveData.OrigId "
                              "where MessageSubscriptionArchiveData.SubscriberTypeName = 'LORA' "
                              "and MessageBoxArchiveData.MessageData = ? "
                              "and SendFailedDate > ?;")
            count = cls.db.get_scalar_by_SQL(selectCountSQL, (messageData, lastAckReceivedDate))
        return count or 0


    @classmethod
    def set_message_resubmitted(cls, messageBoxArchiveId: int, subscriberTypeName: str):
        cls.init()
        column = cls._resubmitColMap.get(subscriberTypeName, 'ResubmittedSirap')
        updateSQL = f"update MessageBoxArchiveData set {column} = 1 where MessageBoxArchiveData.id = ?"
        cls.db.execute_SQL(updateSQL, (messageBoxArchiveId,))

    @classmethod
    def repeater_messages_acked(cls, messageID: bytearray, ackRSSIValue: int, ackLinkQuality: int):
        cls.init()
        sql = ("SELECT RepeaterMessageBoxData.* FROM RepeaterMessageBoxData WHERE "
               "MessageID = ?")
        rows = cls.db.get_table_objects_by_SQL(RepeaterMessageBoxData, sql, (messageID, ))
        for msgToUpdate in rows:
            msgToUpdate.Acked = True
            msgToUpdate.NoOfTimesAckSeen = msgToUpdate.NoOfTimesAckSeen + 1
            msgToUpdate.AckRSSIValue = ackRSSIValue
            msgToUpdate.AckLinkQuality = ackLinkQuality
            if msgToUpdate.AckedTime is None:
                msgToUpdate.AckedTime = datetime.now()
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::repeater_messages_acked(): Marking RepeaterMessageBoxData message as acked")
            cls.db.save_table_object(msgToUpdate, False)

    @classmethod
    def archive_repeater_message_after_added_to_message_box(cls, repeaterMessageBoxId: int):
        cls.init()
        repeaterMessageBox: RepeaterMessageBoxData = cls.db.get_table_object(RepeaterMessageBoxData, repeaterMessageBoxId)
        msa = RepeaterMessageBoxArchiveData()
        msa.OrigId = repeaterMessageBox.id
        msa.MessageData = repeaterMessageBox.MessageData
        msa.MessageTypeName = repeaterMessageBox.MessageTypeName
        msa.PowerCycleCreated = repeaterMessageBox.PowerCycleCreated
        msa.InstanceName = repeaterMessageBox.InstanceName
        msa.MessageSubTypeName = repeaterMessageBox.MessageSubTypeName
        msa.ChecksumOK = repeaterMessageBox.ChecksumOK
        msa.MessageSource = repeaterMessageBox.MessageSource
        msa.SICardNumber = repeaterMessageBox.SICardNumber
        msa.SportIdentHour = repeaterMessageBox.SportIdentHour
        msa.SportIdentMinute = repeaterMessageBox.SportIdentMinute
        msa.SportIdentSecond = repeaterMessageBox.SportIdentSecond
        msa.MessageID = repeaterMessageBox.MessageID
        msa.AckRequested = repeaterMessageBox.AckRequested
        msa.SIStationNumber = repeaterMessageBox.SIStationNumber

        msa.SICardNumber2 = repeaterMessageBox.SICardNumber2
        msa.SportIdentHour2 = repeaterMessageBox.SportIdentHour2
        msa.SportIdentMinute2 = repeaterMessageBox.SportIdentMinute2
        msa.SportIdentSecond2 = repeaterMessageBox.SportIdentSecond2
        msa.SIStationNumber2 = repeaterMessageBox.SIStationNumber2

        msa.RepeaterRequested = repeaterMessageBox.RepeaterRequested
        msa.NoOfTimesSeen = repeaterMessageBox.NoOfTimesSeen
        msa.NoOfTimesAckSeen = repeaterMessageBox.NoOfTimesAckSeen
        msa.Acked = repeaterMessageBox.Acked
        msa.AckedTime = repeaterMessageBox.AckedTime
        msa.MessageBoxId = repeaterMessageBox.MessageBoxId
        msa.AddedToMessageBoxTime = datetime.now()
        msa.RSSIValue = repeaterMessageBox.RSSIValue
        msa.AckRSSIValue = repeaterMessageBox.AckRSSIValue
        msa.AckLinkQuality = repeaterMessageBox.AckLinkQuality
        msa.LastSeenTime = repeaterMessageBox.LastSeenTime
        msa.OrigCreatedDate = repeaterMessageBox.CreatedDate
        cls.db.save_table_object(msa, False)
        cls.db.delete_table_object(RepeaterMessageBoxData, repeaterMessageBoxId)

    # MessageSubscriptionView

    @classmethod
    def does_message_id_exist(cls, messageID: bytearray) -> bool:
        cls.init()
        sql = ("SELECT MessageSubscriptionData.id "
               "FROM MessageSubscriptionData "
               "WHERE MessageSubscriptionData.MessageID = ?")
        messageSubscriptions = cls.db.get_table_objects_by_SQL(MessageSubscriptionView, sql, (messageID,))
        if len(messageSubscriptions) > 0:
            return True
        return False

    @classmethod
    def get_message_subscriptions_view_by_id(cls, messageSubscriptionId: int) -> MessageSubscriptionView | None:
        cls.init()
        sql = ("SELECT MessageSubscriptionData.id, "
               "MessageSubscriptionData.MessageID, "
               "MessageSubscriptionData.AckReceivedFromReceiver, "
               "MessageSubscriptionData.SentDate, "
               "MessageSubscriptionData.SendFailedDate, "
               "MessageSubscriptionData.FindAdapterTryDate, "
               "MessageSubscriptionData.FindAdapterTries, "
               "MessageSubscriptionData.NoOfSendTries, "
               "MessageSubscriptionData.AckReceivedDate, "
               "MessageSubscriptionData.Delay, "
               "MessageSubscriptionData.RetryDelay, "
               "MessageSubscriptionData.FindAdapterRetryDelay, "
               "MessageSubscriptionData.MessageBoxId, "
               "MessageSubscriptionData.SubscriptionId, "
               "MessageSubscriptionData.FetchedForSending, "
               "SubscriptionData.DeleteAfterSent, "
               "SubscriptionData.Enabled, "
               "SubscriptionData.SubscriberId, "
               "SubscriberData.TypeName as SubscriberTypeName, "
               "SubscriberData.InstanceName as SubscriberInstanceName, "
               "TransformData.Name as TransformName, "
               "MessageBoxData.MessageData,"
               "MessageBoxData.CreatedDate as CreatedDate "
               "FROM TransformData JOIN SubscriptionData "
               "ON TransformData.id = SubscriptionData.TransformId "
               "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
               "JOIN MessageSubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
               "JOIN MessageBoxData ON MessageBoxData.id = MessageSubscriptionData.MessageBoxId "
               "WHERE MessageSubscriptionData.id = ?")
        messageSubscriptions = cls.db.get_table_objects_by_SQL(MessageSubscriptionView, sql, (messageSubscriptionId,))
        if len(messageSubscriptions) > 0:
            return messageSubscriptions[0]
        return None

    @classmethod
    def get_message_subscriptions_view_to_send(cls) -> tuple[int, MessageSubscriptionBatch | None]:
        sql = "SELECT count(MessageSubscriptionData.id) FROM MessageSubscriptionData"
        cls.init()
        cnt = cls.db.get_scalar_by_SQL(sql)
        if cnt > 0:

            sql = ("SELECT MessageSubscriptionData.id, "
                   "MessageSubscriptionData.MessageID, "
                   "MessageSubscriptionData.AckReceivedFromReceiver, "
                   "MessageSubscriptionData.SentDate, "
                   "MessageSubscriptionData.SendFailedDate, "
                   "MessageSubscriptionData.FindAdapterTryDate, "
                   "MessageSubscriptionData.FindAdapterTries, "
                   "MessageSubscriptionData.NoOfSendTries, "
                   "MessageSubscriptionData.AckReceivedDate, "
                   "MessageSubscriptionData.Delay, "
                   "MessageSubscriptionData.RetryDelay, "
                   "MessageSubscriptionData.FindAdapterRetryDelay, "
                   "MessageSubscriptionData.MessageBoxId, "
                   "MessageSubscriptionData.SubscriptionId, "
                   "MessageSubscriptionData.FetchedForSending, "
                   "SubscriptionData.DeleteAfterSent, "
                   "SubscriptionData.Enabled, "
                   "SubscriptionData.SubscriberId, "
                   "SubscriptionData.BatchSize, "
                   "SubscriptionData.MaxTries, "
                   "SubscriberData.TypeName as SubscriberTypeName, "
                   "SubscriberData.InstanceName as SubscriberInstanceName, "
                   "TransformData.Name as TransformName, "
                   "MessageBoxData.MessageData,"
                   "MessageBoxData.CreatedDate as CreatedDate "
                   "FROM TransformData JOIN SubscriptionData "
                   "ON TransformData.id = SubscriptionData.TransformId "
                   "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                   "JOIN MessageSubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                   "JOIN MessageBoxData ON MessageBoxData.id = MessageSubscriptionData.MessageBoxId "
                   "WHERE SubscriptionData.Enabled IS NOT NULL AND SubscriptionData.Enabled = 1 AND "
                   "TransformData.Enabled IS NOT NULL AND TransformData.Enabled = 1 "
                   "ORDER BY MessageBoxData.CreatedDate asc, "
                   "MessageSubscriptionData.SentDate asc")
            messageSubscriptions = cls.db.get_table_objects_by_SQL(MessageSubscriptionView, sql)

            now = datetime.now()
            messageSubscriptionBatch = None
            adapterTypesAlreadyHandlingMessages = set()
            for messageSubscription in messageSubscriptions:
                if messageSubscription.SubscriberTypeName in adapterTypesAlreadyHandlingMessages:
                    # a message has already been sent to this adapter or is waiting to be sent (been delayed)
                    # skip any following messages to the same adapter
                    #DatabaseHelper.WiRocLogger.debug('a message has already been sent to this adapter or is waiting to be sent (been delayed): ' + str(messageSubscription.SubscriberTypeName))
                    continue

                if messageSubscription.FetchedForSending is not None and messageSubscription.FetchedForSending < now < messageSubscription.FetchedForSending + timedelta(
                        seconds=12):
                    # recently fetched and is being sent by another thread
                    #DatabaseHelper.WiRocLogger.debug("Recently fetched and is being sent by another thread. Time fetched: " + str(messageSubscription.FetchedForSending))
                    adapterTypesAlreadyHandlingMessages.add(messageSubscription.SubscriberTypeName)
                    continue

                if messageSubscription.CreatedDate < now < messageSubscription.CreatedDate + timedelta(microseconds=messageSubscription.Delay):
                    # Should have an initial delay that has not passed yet
                    #DatabaseHelper.WiRocLogger.debug(f"Should have an initial delay that has not passed yet: Created: {messageSubscription.CreatedDate} Delay: {messageSubscription.Delay}")
                    adapterTypesAlreadyHandlingMessages.add(messageSubscription.SubscriberTypeName)
                    continue

                lastSendDate = messageSubscription.SentDate if messageSubscription.SentDate is not None else messageSubscription.SendFailedDate
                if lastSendDate is not None and lastSendDate < now < lastSendDate + timedelta(microseconds=messageSubscription.RetryDelay):
                    # has been sent, not yet passed the retry delay (may still be waiting for ack)
                    #DatabaseHelper.WiRocLogger.debug(f"has been sent, not yet passed the retry delay (may still be waiting for ack). RetryDelay: {messageSubscription.RetryDelay} Delayed until: {lastSendDate + timedelta(microseconds=messageSubscription.RetryDelay)}")
                    adapterTypesAlreadyHandlingMessages.add(messageSubscription.SubscriberTypeName)
                    continue

                if messageSubscription.FindAdapterTryDate is not None and messageSubscription.FindAdapterTryDate < now < messageSubscription.FindAdapterTryDate + timedelta(microseconds=messageSubscription.FindAdapterRetryDelay):
                    # should wait longer before trying to find adapter again
                    #DatabaseHelper.WiRocLogger.debug(f"Should wait longer before trying to find adapter again. FindAdapterRetryDelay {messageSubscription.FindAdapterRetryDelay}")
                    adapterTypesAlreadyHandlingMessages.add(messageSubscription.SubscriberTypeName)
                    continue

                if messageSubscription.NoOfSendTries >= messageSubscription.MaxTries:
                    # Message may have been sent, noOfSendTries incremented, passed the retry time
                    # BUT has not yet been archived. Just skip/should be ignored
                    #DatabaseHelper.WiRocLogger.debug("Message may have been sent, noOfSendTries incremented, passed the retry time BUT has not yet been archived. Just skip/should be ignored")
                    continue

                if messageSubscription.FindAdapterTries >= 5:
                    #DatabaseHelper.WiRocLogger.debug("Ignore messages exceeding find adapter tries. Has not yet been archived.")
                    # Ignore messages exceeding find adapter tries. Has not yet been archived.
                    continue

                if messageSubscriptionBatch is None:
                    messageSubscriptionBatch = MessageSubscriptionBatch()
                    messageSubscriptionBatch.AckReceivedFromReceiver = messageSubscription.AckReceivedFromReceiver
                    messageSubscriptionBatch.DeleteAfterSent = messageSubscription.DeleteAfterSent
                    messageSubscriptionBatch.SubscriberTypeName = messageSubscription.SubscriberTypeName
                    messageSubscriptionBatch.SubscriberInstanceName = messageSubscription.SubscriberInstanceName
                    messageSubscriptionBatch.TransformName = messageSubscription.TransformName
                    messageSubscriptionBatch.FindAdapterTries = messageSubscription.FindAdapterTries
                    item = MessageSubscriptionBatchItem()
                    item.id = messageSubscription.id
                    item.MessageData = messageSubscription.MessageData
                    item.NoOfSendTries = messageSubscription.NoOfSendTries
                    messageSubscriptionBatch.MessageSubscriptionBatchItems.append(item)
                else:
                    if (messageSubscriptionBatch.AckReceivedFromReceiver == messageSubscription.AckReceivedFromReceiver and
                            messageSubscriptionBatch.DeleteAfterSent == messageSubscription.DeleteAfterSent and
                            messageSubscriptionBatch.SubscriberTypeName == messageSubscription.SubscriberTypeName and
                            messageSubscriptionBatch.SubscriberInstanceName == messageSubscription.SubscriberInstanceName and
                            messageSubscriptionBatch.TransformName == messageSubscription.TransformName):
                        item = MessageSubscriptionBatchItem()
                        item.id = messageSubscription.id
                        item.MessageData = messageSubscription.MessageData
                        item.NoOfSendTries = messageSubscription.NoOfSendTries

                        messageSubscriptionBatch.MessageSubscriptionBatchItems.append(item)

                if messageSubscriptionBatch is not None and \
                        len(messageSubscriptionBatch.MessageSubscriptionBatchItems) >= messageSubscription.BatchSize:
                    # Batch is full
                    break

            if messageSubscriptionBatch is not None:
                for item in messageSubscriptionBatch.MessageSubscriptionBatchItems:
                    sql = "UPDATE MessageSubscriptionData SET FetchedForSending = ? WHERE Id = ?"
                    cls.db.execute_SQL(sql, (datetime.now(), item.id))
                return cnt, messageSubscriptionBatch
        return cnt, None

    @classmethod
    def get_message_subscriptions_view_to_archive(cls, limit: int = 100):
        sql = "SELECT count(MessageSubscriptionData.id) FROM MessageSubscriptionData "
        cls.init()
        cnt = cls.db.get_scalar_by_SQL(sql)
        if cnt > 0:
            # only archive messages that it is longer than 15 seconds ago they were sent
            # assume 15 seconds is long enough for all datarate settings
            fifteenSecondsAgo: datetime = datetime.now() - timedelta(seconds=15)
            sql = ("SELECT MessageSubscriptionData.id, "
                   "MessageSubscriptionData.MessageID, "
                   "MessageSubscriptionData.AckReceivedFromReceiver, "
                   "MessageSubscriptionData.SentDate, "
                   "MessageSubscriptionData.SendFailedDate, "
                   "MessageSubscriptionData.FindAdapterTryDate, "
                   "MessageSubscriptionData.FindAdapterTries, "
                   "MessageSubscriptionData.NoOfSendTries, "
                   "MessageSubscriptionData.Delay, "
                   "MessageSubscriptionData.RetryDelay, "
                   "MessageSubscriptionData.FindAdapterRetryDelay, "
                   "MessageSubscriptionData.AckReceivedDate, "
                   "MessageSubscriptionData.MessageBoxId, "
                   "MessageSubscriptionData.SubscriptionId, "
                   "MessageSubscriptionData.FetchedForSending, "
                   "SubscriptionData.DeleteAfterSent, "
                   "SubscriptionData.Enabled, "
                   "SubscriptionData.SubscriberId, "
                   "SubscriptionData.MaxTries, "
                   "SubscriberData.TypeName as SubscriberTypeName, "
                   "SubscriberData.InstanceName as SubscriberInstanceName, "
                   "TransformData.Name as TransformName, "
                   "MessageBoxData.MessageData, "
                   "MessageBoxData.CreatedDate "
                   "FROM TransformData JOIN SubscriptionData "
                   "ON TransformData.id = SubscriptionData.TransformId "
                   "JOIN SubscriberData ON SubscriberData.id = SubscriptionData.SubscriberId "
                   "JOIN MessageSubscriptionData ON MessageSubscriptionData.SubscriptionId = SubscriptionData.id "
                   "JOIN MessageBoxData ON MessageBoxData.id = MessageSubscriptionData.MessageBoxId "
                   "WHERE SubscriptionData.Enabled IS NOT NULL AND SubscriptionData.Enabled = 1 AND "
                   "TransformData.Enabled IS NOT NULL AND TransformData.Enabled = 1 AND "
                   "((MessageSubscriptionData.NoOfSendTries >= SubscriptionData.MaxTries AND (MessageSubscriptionData.SentDate < ? or MessageSubscriptionData.SendFailedDate < ?)) or MessageSubscriptionData.FindAdapterTries >= 5) AND "
                   # the main process marks rows it fetched for sending, leave those alone
                   "(MessageSubscriptionData.FetchedForSending IS NULL OR MessageSubscriptionData.FetchedForSending < ?) "
                   "ORDER BY MessageBoxData.CreatedDate desc "
                   "LIMIT %s") % limit
            return cls.db.get_table_objects_by_SQL(MessageSubscriptionView, sql, (fifteenSecondsAgo, fifteenSecondsAgo, fifteenSecondsAgo))
        return []

    @classmethod
    def change_future_sent_dates(cls) -> None:
        cls.init()
        sql = "SELECT * FROM MessageSubscriptionData ORDER BY SentDate desc"
        subs = cls.db.get_table_objects_by_SQL(MessageSubscriptionData, sql)
        now = datetime.now()
        for sub in subs:
            if sub.SentDate is not None and sub.SentDate > now:
                sub.SentDate = now
                cls.db.save_table_object(sub, False)
                DatabaseHelper.WiRocLogger.debug('Set future SentDate: ' + str(sub.SentDate) + " to: " + str(now))
            else:
                return

    @classmethod
    def change_future_created_dates(cls) -> None:
        cls.init()
        sql = "SELECT * FROM MessageBoxData ORDER BY CreatedDate desc"
        messageBoxDatas = cls.db.get_table_objects_by_SQL(MessageBoxData, sql)
        now = datetime.now()
        for msg in messageBoxDatas:
            if msg.CreatedDate > now:
                msg.CreatedDate = now
                cls.db.save_table_object(msg, False)
                DatabaseHelper.WiRocLogger.debug('Set future CreatedDate: ' + str(msg.CreatedDate) + " to: " + str(now))
            else:
                return

    @classmethod
    def save_message_box(cls, messageBoxData: MessageBoxData) -> int:
        # todo: test performance with using fixed sql to insert instead
        cls.init()
        return cls.db.save_table_object(messageBoxData, False)

    @classmethod
    def get_message_box_messages(cls) -> list[MessageBoxData]:
        cls.init()
        return cls.db.get_table_objects(MessageBoxData)

    @classmethod
    def archive_message_box(cls, msgBoxId: int):
        cls.init()
        sql = "INSERT INTO MessageBoxArchiveData (OrigId, MessageData," \
              "PowerCycleCreated, MessageTypeName, InstanceName, MessageSubTypeName, MessageSource, MemoryAddress," \
              "SICardNumber, SIStationSerialNumber, SportIdentHour, SportIdentMinute," \
              "SportIdentSecond, SIStationNumber," \
              "SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2," \
              "LowBattery, RSSIValue, LinkQuality, Channel, ChecksumOK, CreatedDate," \
              "PunchSequenceNumber1, PunchSequenceNumber2) SELECT id, MessageData," \
              "PowerCycleCreated, MessageTypeName, InstanceName, MessageSubTypeName, MessageSource, MemoryAddress," \
              "SICardNumber, SIStationSerialNumber, SportIdentHour, SportIdentMinute," \
              "SportIdentSecond, SIStationNumber, " \
              "SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2," \
              "LowBattery, RSSIValue, LinkQuality, Channel, ChecksumOK, CreatedDate," \
              "PunchSequenceNumber1, PunchSequenceNumber2 FROM " \
              "MessageBoxData WHERE Id = %s" % msgBoxId

        cls.db.execute_SQL(sql)
        cls.db.delete_table_object(MessageBoxData, msgBoxId)

    @classmethod
    def archive_message_box_without_subscriptions(cls):
        cls.init()
        sql = "INSERT INTO MessageBoxArchiveData (OrigId, MessageData," \
              "PowerCycleCreated, MessageTypeName, InstanceName, MessageSubTypeName, MessageSource, MemoryAddress," \
              "SICardNumber, SIStationSerialNumber, SportIdentHour, SportIdentMinute," \
              "SportIdentSecond, SIStationNumber, " \
              "SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2," \
              "LowBattery, RSSIValue, LinkQuality, Channel, ChecksumOK, CreatedDate," \
              "PunchSequenceNumber1, PunchSequenceNumber2) SELECT MessageBoxData.id, MessageData," \
              "PowerCycleCreated, MessageTypeName, InstanceName, MessageSubTypeName, MessageSource, MemoryAddress," \
              "SICardNumber, SIStationSerialNumber, SportIdentHour, SportIdentMinute," \
              "SportIdentSecond, SIStationNumber, " \
              "SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2," \
              "LowBattery, RSSIValue, LinkQuality, Channel, ChecksumOK, CreatedDate," \
              "PunchSequenceNumber1, PunchSequenceNumber2 FROM " \
              "MessageBoxData LEFT JOIN MessageSubscriptionData ON MessageBoxData.id = " \
              "MessageSubscriptionData.MessageboxId WHERE MessageSubscriptionData.id is null"
        cls.db.execute_SQL(sql)
        sql = "DELETE FROM MessageBoxData WHERE id in (SELECT MessageBoxData.id FROM " \
              "MessageBoxData LEFT JOIN MessageSubscriptionData ON MessageBoxData.id = " \
              "MessageSubscriptionData.MessageboxId WHERE MessageSubscriptionData.id IS NULL)"
        cls.db.execute_SQL(sql)

    @classmethod
    def save_repeater_message_box(cls, repeaterMessageBoxData):
        cls.init()
        msgID = repeaterMessageBoxData.MessageID
        sql = "SELECT RepeaterMessageBoxData.* FROM RepeaterMessageBoxData WHERE MessageID = ?"
        rows = cls.db.get_table_objects_by_SQL(RepeaterMessageBoxData, sql, (msgID,))
        if len(rows) > 0:
            msgToUpdate = rows[0]
            msgToUpdate.NoOfTimesSeen = msgToUpdate.NoOfTimesSeen + 1
            msgToUpdate.LastSeenTime = datetime.now()
            msgToUpdate.RSSIValue = repeaterMessageBoxData.RSSIValue
            return cls.db.save_table_object(msgToUpdate, False)
        else:
            repeaterMessageBoxData.LastSeenTime = datetime.now()
            return cls.db.save_table_object(repeaterMessageBoxData, False)

    @classmethod
    def archive_old_repeater_message(cls):
        cls.init()
        fiveMinutesAgo = datetime.now() - timedelta(seconds=300)

        sql = ("INSERT INTO RepeaterMessageBoxArchiveData (id, "
               "OrigId, MessageData, MessageTypeName, PowerCycleCreated, "
               "InstanceName, MessageSubTypeName, ChecksumOK, MessageSource, "
               "SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, SIStationNumber, "
               "SICardNumber2,SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2, "
               "MessageID, AckRequested, RepeaterRequested, NoOfTimesSeen, "
               "NoOfTimesAckSeen, Acked, AckedTime, MessageBoxId, RSSIValue, "
               "AckRSSIValue, AckLinkQuality, AddedToMessageBoxTime, LastSeenTime, OrigCreatedDate, "
               "CreatedDate) SELECT NULL, "
               "id as OrigId, MessageData, MessageTypeName, PowerCycleCreated, "
               "InstanceName, MessageSubTypeName, ChecksumOK, MessageSource, "
               "SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, SIStationNumber, "
               "SICardNumber2,SportIdentHour2, SportIdentMinute2, SportIdentSecond2, SIStationNumber2, "
               "MessageID, AckRequested, RepeaterRequested, NoOfTimesSeen, "
               "NoOfTimesAckSeen, Acked, AckedTime, MessageBoxId, RSSIValue, "
               "AckRSSIValue, AckLinkQuality, ? as AddedToMessageBoxTime, LastSeenTime, CreatedDate as OrigCreatedDate, "
               "? as CreatedDate "
               "FROM RepeaterMessageBoxData WHERE LastSeenTime < ?")
        cls.db.execute_SQL(sql, (datetime.now(), datetime.now(), fiveMinutesAgo))
        sql = "DELETE FROM RepeaterMessageBoxData WHERE LastSeenTime < ? "
        cls.db.execute_SQL(sql, (fiveMinutesAgo,))

    @classmethod
    def get_repeater_message_to_add(cls) -> RepeaterMessageBoxData | None:
        cls.init()
        repeaterMessages = cls.db.get_table_objects_by_SQL(RepeaterMessageBoxData,
                                                           "SELECT * FROM RepeaterMessageBoxData WHERE "
                                                           "(RepeaterRequested = 1 or NoOfTimesSeen > 1) ORDER BY "
                                                           "SportIdentHour, SportIdentMinute, SportIdentSecond LIMIT 1")
        if len(repeaterMessages) > 0:
            return repeaterMessages[0]
        return None

    # InputAdapterInstances
    @classmethod
    def update_input_adapter_instances(cls, inputAdapterObjects):
        cls.init()
        sql = "UPDATE InputAdapterInstances SET ToBeDeleted = 1"
        cls.db.execute_SQL(sql)
        for inputAdapter in inputAdapterObjects:
            sql = ("WITH new (TypeName, InstanceName, ToBeDeleted) AS "
                   "( VALUES('%s', '%s', 0) ) "
                   "INSERT OR REPLACE INTO InputAdapterInstances "
                   "(id, TypeName, InstanceName, ToBeDeleted) "
                   "SELECT old.id, new.TypeName, new.InstanceName, new.ToBeDeleted "
                   "FROM new LEFT JOIN InputAdapterInstances AS old "
                   "ON new.InstanceName = old.InstanceName") % (inputAdapter.GetTypeName(), inputAdapter.GetInstanceName())
            cls.db.execute_SQL(sql)
        sql = "DELETE FROM InputAdapterInstances WHERE ToBeDeleted = 1"
        cls.db.execute_SQL(sql)

    @classmethod
    def get_input_adapter_instances(cls):
        cls.init()
        inputAdapterInstances = cls.db.get_table_objects(InputAdapterInstances)
        return inputAdapterInstances

    # BlenoPunchData
    @classmethod
    def save_bleno_punch_data(cls, blenoPunchData):
        cls.init()
        cls.db.save_table_object(blenoPunchData, False)

    @classmethod
    def get_bleno_punches(cls):
        cls.init()
        return cls.db.get_table_objects(BlenoPunchData)

    @classmethod
    def delete_bleno_punch_data(cls, rowId):
        cls.init()
        cls.db.delete_table_object(BlenoPunchData, rowId)


    @classmethod
    def get_lowest_messageboxdata_id(cls) -> int:
        cls.init()
        msgBoxId = cls.db.get_scalar_by_SQL("SELECT min(id) FROM MessageBoxData")
        if msgBoxId is None:
            return 18446744073709551615 # sqlite max
        return msgBoxId

    # TestPunchData
    @classmethod
    def add_test_punch(cls, testBatchGuid, SINo, twelveHourTimer, twentyFourHour, subSecond):
        cls.init()
        testPunch = TestPunchData()
        testPunch.BatchGuid = testBatchGuid
        testPunch.MessageBoxId = None
        testPunch.TwelveHourTimer = twelveHourTimer
        testPunch.TwentyFourHour = twentyFourHour
        testPunch.SubSecond = subSecond
        testPunch.SICardNumber = SINo
        cls.db.save_table_object(testPunch, False)

    @classmethod
    def delete_other_test_punches(cls, testBatchGuid):
        cls.init()
        cls.db.execute_SQL("DELETE FROM TestPunchData WHERE BatchGuid <> '%s'" % testBatchGuid)
        return None

    @classmethod
    def get_test_punch_to_add(cls):
        cls.init()
        testPunches = cls.db.get_table_objects_by_SQL(TestPunchData, "SELECT * FROM TestPunchData WHERE AddedToMessageBox = 0 ORDER BY TwentyFourHour, TwelveHourTimer, SubSecond, id LIMIT 1")
        if len(testPunches) > 0:
            return testPunches[0]
        return None

    @classmethod
    def set_test_punch_added_to_message_box(cls, messageBoxId: int, testPunchId: int) -> None:
        cls.init()
        cls.db.execute_SQL("UPDATE TestPunchData SET AddedToMessageBox = 1, MessageBoxId = %s WHERE id = %s" % (messageBoxId, testPunchId))
        return None

    @classmethod
    def get_test_punches(cls, testBatchGuid: str, msgBoxId: int | None) -> list[TestPunchView]:
        cls.init()
        fifteenSecondsAgo: datetime = datetime.now() - timedelta(seconds=15)
        sql = f"""
        SELECT * FROM (
        SELECT 
            TestPunchData.id || '_' || ifnull(ms.id,'') as id, 
            TestPunchData.id as TestPunchId,
            TestPunchData.SICardNumber,
            TestPunchData.TwentyFourHour,
            TestPunchData.TwelveHourTimer,
            TestPunchData.SubSecond,
            TestPunchData.Fetched,
            TestPunchData.MessageBoxId, 
         	ms.NoOfSendTries,
            CASE 
                WHEN mb.id is null THEN 'Not added' 
                WHEN mb.id is not null and ms.id is null THEN 'No subscr.'
                WHEN mb.id is not null and ms.id is not null and ms.SendFailedDate is not null THEN 'Failed' 
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is null THEN 'Added' 
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is not null and ms.AckReceivedDate is not null THEN 'Acked'
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is not null and ms.AckReceivedDate is null and SubscriberData.TypeName IN ('SIRAP', 'ROC', 'SERIAL', 'SRR') THEN 'Sent' 
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is not null and ms.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms.NoOfSendTries >= SubscriptionData.MaxTries and ms.SentDate < '{fifteenSecondsAgo}' THEN 'Not acked' 
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is not null and ms.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms.ProgressStatus = 'ACTIVE' THEN 'Sent' 
                WHEN mb.id is not null and ms.id is not null and ms.SentDate is not null and ms.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms.ProgressStatus = 'ARCHIVED' THEN 'Not acked'
                ELSE 'Unknown' 
            END Status, 
            'TestPunch' as Type, 
            ms.AckRSSIValue, 
            ms.AckLinkQuality,
            SubscriberData.TypeName, 
            SubscriptionData.MaxTries 
	    FROM 
		    TestPunchData 
        LEFT JOIN 	
            (SELECT id FROM MessageBoxData
            UNION
            SELECT OrigId as id FROM MessageBoxArchiveData) mb
        ON TestPunchData.MessageBoxId = mb.id
        LEFT JOIN
            (SELECT id, NoOfSendTries, SentDate, AckReceivedDate, MessageBoxId, 0 as AckRSSIValue, 0 as AckLinkQuality, SubscriptionId, SendFailedDate, 'ACTIVE' as ProgressStatus
                FROM MessageSubscriptionData d
                WHERE NOT EXISTS (
                    SELECT 1 FROM MessageSubscriptionArchiveData a
                    WHERE a.OrigId = d.id
                )
            UNION
            SELECT OrigId as id, NoOfSendTries, SentDate, AckReceivedDate, MessageBoxId, AckRSSIValue, AckLinkQuality, SubscriptionId, SendFailedDate, 'ARCHIVED' as ProgressStatus
            FROM MessageSubscriptionArchiveData) ms
        ON TestPunchData.MessageBoxId = ms.MessageBoxId
        LEFT JOIN SubscriptionData ON SubscriptionData.Id = ms.SubscriptionId 
        LEFT JOIN SubscriberData ON SubscriberData.Id = SubscriptionData.SubscriberId
        WHERE BatchGuid = '{testBatchGuid}'

        UNION ALL 

        SELECT 
            'MSDID' || ms2.id as id, 
            null as TestPunchId,
            CASE
               WHEN mb2.MessageTypeName = 'STATUS' THEN 'STATUS'
               ELSE mb2.SICardNumber
            END SICardNumber,
            CASE 
                WHEN mb2.SportIdentHour is not null and cast(mb2.SportIdentHour as integer) >= 12 THEN 1 
                ELSE 0 
            END TwentyFourHour, 
            CASE 
                WHEN mb2.SportIdentHour is null THEN 0
                WHEN cast(mb2.SportIdentHour as integer)>= 12 THEN (cast(mb2.SportIdentHour as integer)-12) * 3600 + cast(mb2.SportIdentMinute as integer) * 60 + cast(mb2.SportIdentSecond as integer) 
                ELSE cast(mb2.SportIdentHour as integer) * 3600 + cast(mb2.SportIdentMinute as integer) * 60 + cast(mb2.SportIdentSecond as integer) 
            END TwelveHourTimer,
            null as SubSecond,
            False as Fetched,
            mb2.id as MessageBoxId, 
            ms2.NoOfSendTries, 
            CASE 
                WHEN mb2.id is null THEN 'Not added' 
                WHEN mb2.id is not null and ms2.id is null THEN 'No subscr.'
                WHEN mb2.id is not null and ms2.id is not null and ms2.SendFailedDate is not null THEN 'Failed' 
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is null THEN 'Added' 
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is not null and ms2.AckReceivedDate is not null THEN 'Acked'
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is not null and ms2.AckReceivedDate is null and SubscriberData.TypeName IN ('SIRAP', 'ROC', 'SERIAL', 'SRR') THEN 'Sent' 
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is not null and ms2.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms2.NoOfSendTries >= SubscriptionData.MaxTries and ms2.SentDate < '{fifteenSecondsAgo}' THEN 'Not acked' 
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is not null and ms2.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms2.ProgressStatus = 'ACTIVE' THEN 'Sent'   
                WHEN mb2.id is not null and ms2.id is not null and ms2.SentDate is not null and ms2.AckReceivedDate is null and SubscriberData.TypeName = 'LORA' and ms2.ProgressStatus = 'ARCHIVED' THEN 'Not acked'
                ELSE 'Unknown' 
            END Status, 
            'Punch' as Type, 
            0 as AckRSSIValue, 
            0 as AckLinkQuality, 
            SubscriberData.TypeName, 
            SubscriptionData.MaxTries 
            FROM 
                    (SELECT id, SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, MessageTypeName FROM MessageBoxData
                    UNION
                    SELECT OrigId as id, SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, MessageTypeName FROM MessageBoxArchiveData) mb2
	            JOIN
                    (SELECT id, NoOfSendTries, SentDate, AckReceivedDate, MessageBoxId, 0 as AckRSSIValue, 0 as AckLinkQuality, SubscriptionId, SendFailedDate, 'ACTIVE' as ProgressStatus
                        FROM MessageSubscriptionData d
                        WHERE NOT EXISTS (
                            SELECT 1 FROM MessageSubscriptionArchiveData a
                            WHERE a.OrigId = d.id
                        )
		            UNION
		            SELECT OrigId as id, NoOfSendTries, SentDate, AckReceivedDate, MessageBoxId, AckRSSIValue, AckLinkQuality, SubscriptionId, SendFailedDate, 'ARCHIVED' as ProgressStatus FROM MessageSubscriptionArchiveData) ms2
                ON mb2.id = ms2.MessageBoxId
                JOIN SubscriptionData ON SubscriptionData.Id = ms2.SubscriptionId
                JOIN SubscriberData ON SubscriberData.Id = SubscriptionData.SubscriberId
                LEFT JOIN (SELECT * FROM TestPunchData WHERE BatchGuid = '{testBatchGuid}') as tp ON tp.MessageBoxId = mb2.id
	        WHERE tp.id is null {f' and mb2.id >= {msgBoxId}' if msgBoxId is not None else ''} AND SubscriberData.TypeName IN ('LORA', 'SIRAP')
        )
        ORDER BY (cast(TwelveHourTimer as integer) + cast(TwentyFourHour as integer) * 43200), MessageBoxId;      
               """

        testPunchesView = cls.db.get_table_objects_by_SQL(TestPunchView, sql)
        return testPunchesView

    @classmethod
    def get_test_punches_not_fetched(cls, testBatchGuid: str, msgBoxId: int | None) -> list[TestPunchView]:
        cls.init()
        allPunches = cls.get_test_punches(testBatchGuid, msgBoxId)
        notFetchedPunches: list[TestPunchView] = list(filter(lambda p: not p.Fetched, allPunches))

        statuses_to_mark_fetched = {'Not sent', 'Acked', 'Not acked'}

        punches_by_id = defaultdict(list)

        for punch in notFetchedPunches:
            if punch.Type == 'TestPunch':
                punches_by_id[punch.TestPunchId].append(punch)

        for test_punch_id, punches in punches_by_id.items():
            if all(p.Status in statuses_to_mark_fetched for p in punches):
                cls.db.execute_SQL(
                    "UPDATE TestPunchData SET Fetched = 1 WHERE id = %s" % test_punch_id
                )

        return notFetchedPunches

    # ROC punches
    @classmethod
    def get_roc_punches(cls, lastId: int) -> list[dict]:
        cls.init()
        sql = """
        SELECT PunchSequenceNumber1 as Seq, SIStationNumber,
               SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, CreatedDate
        FROM MessageBoxData
        WHERE PunchSequenceNumber1 IS NOT NULL AND PunchSequenceNumber1 > ?
        UNION
        SELECT PunchSequenceNumber2 as Seq, SIStationNumber2 as SIStationNumber,
               SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, CreatedDate
        FROM MessageBoxData
        WHERE PunchSequenceNumber2 IS NOT NULL AND PunchSequenceNumber2 > ?
        UNION
        SELECT PunchSequenceNumber1 as Seq, SIStationNumber,
               SICardNumber, SportIdentHour, SportIdentMinute, SportIdentSecond, CreatedDate
        FROM MessageBoxArchiveData
        WHERE PunchSequenceNumber1 IS NOT NULL AND PunchSequenceNumber1 > ?
        UNION
        SELECT PunchSequenceNumber2 as Seq, SIStationNumber2 as SIStationNumber,
               SICardNumber2, SportIdentHour2, SportIdentMinute2, SportIdentSecond2, CreatedDate
        FROM MessageBoxArchiveData
        WHERE PunchSequenceNumber2 IS NOT NULL AND PunchSequenceNumber2 > ?
        ORDER BY Seq ASC
        """
        conn = cls.db.openConnection()
        try:
            cursor = conn.cursor()
            try:
                cursor.execute(sql, (lastId, lastId, lastId, lastId))
                return cursor.fetchall()
            finally:
                cursor.close()
        finally:
            cls.db.closeConnection(conn)

    @classmethod
    def poll_for_roc_punches(cls, lastId: int, timeout: float = 30.0) -> list:
        cls.init()
        deadline = _time.monotonic() + timeout
        while _time.monotonic() < deadline:
            currentMax = cls.db.get_scalar_by_SQL("SELECT Value FROM Sequences WHERE Name = 'Punch'")
            if currentMax is not None and currentMax > lastId:
                return cls.get_roc_punches(lastId)
            _time.sleep(0.3)
        return cls.get_roc_punches(lastId)

# MessageStatsData
    @classmethod
    def add_message_stat(cls, adapterInstanceName, messageSubTypeName, status, noOfMessages,
                         messageID=None, siCardNumber=None, stationNumber=None,
                         punchTime=None, punchNumber=None):
        cls.init()
        stat = MessageStatsData()
        stat.AdapterInstanceName = adapterInstanceName
        stat.MessageSubTypeName = messageSubTypeName
        stat.Status = status
        stat.NoOfMessages = noOfMessages
        stat.MessageID = messageID
        stat.SICardNumber = siCardNumber
        stat.StationNumber = stationNumber
        stat.PunchTime = punchTime
        stat.PunchNumber = punchNumber
        stat.CreatedDate = datetime.now()
        cls.db.save_table_object(stat, False)

    @classmethod
    def add_punch_stats(cls, adapterInstanceName, messageSubTypeName, status, messageID, punches):
        # punches: list of (cardNo, stationNumber, punchTimeTenths) tuples.
        for punchNumber, (cardNo, station, punchTime) in enumerate(punches, start=1):
            cls.add_message_stat(adapterInstanceName, messageSubTypeName, status, 1,
                                 messageID=messageID, siCardNumber=cardNo,
                                 stationNumber=station, punchTime=punchTime,
                                 punchNumber=punchNumber)

    @classmethod
    def get_message_stat_to_upload(cls):
        cls.init()
        fiveSecondsAgo = datetime.now() - timedelta(seconds=5)
        sql = ("SELECT * FROM MessageStatsData WHERE Uploaded = 0 AND "
               "(FetchedForUpload is null OR FetchedForUpload < ?) LIMIT 1")
        messageStats = cls.db.get_table_objects_by_SQL(MessageStatsData, sql, (fiveSecondsAgo,))
        if len(messageStats) > 0:
            sql = "UPDATE MessageStatsData SET FetchedForUpload = ? WHERE Id = ?"
            cls.db.execute_SQL(sql, (datetime.now(), messageStats[0].id))
            return messageStats[0]
        return None

    @classmethod
    def set_message_stat_uploaded(cls, messageStatId):
        cls.init()
        sql = "UPDATE MessageStatsData SET Uploaded = 1 WHERE Id = " + str(messageStatId)
        cls.db.execute_SQL(sql)

    # ReceivedLoraMessageData
    @classmethod
    def add_received_lora_message(cls, messageSubTypeName: str) -> None:
        cls.init()
        row = ReceivedLoraMessageData()
        row.MessageSubTypeName = messageSubTypeName
        cls.db.save_table_object(row, False)

    @classmethod
    def prune_received_lora_messages(cls, retainDays: int = 7) -> None:
        cls.init()
        cutoff = datetime.now() - timedelta(days=retainDays)
        sql = "DELETE FROM ReceivedLoraMessageData WHERE CreatedDate < ?"
        cls.db.execute_SQL(sql, (cutoff,))

    # Channels
    @classmethod
    def get_channel(cls, channel: str, loraRange: str, loraModem: str, meshEnabled: bool = False) -> ChannelData:
        cls.init()
        sql = ("SELECT * FROM ChannelData WHERE Channel = '" + str(channel) +
               "' and LoraRange = '" + loraRange + "' and LoraModem = '" + loraModem +
               f"' and MeshEnabled = {meshEnabled}")
        rows = cls.db.get_table_objects_by_SQL(ChannelData, sql)
        if len(rows) >= 1:
            return rows[0]
        return None

    @classmethod
    def save_channel(cls, channel) -> None:
        cls.init()
        cls.db.save_table_object(channel, False)

    @classmethod
    def delete_channels(cls) -> None:
        cls.init()
        cls.db.execute_SQL("DELETE FROM ChannelData")

    @classmethod
    def get_channels_exists(cls) -> bool:
        cls.init()
        cnt = cls.db.get_scalar_by_SQL("SELECT count(*) FROM ChannelData")
        return cnt > 0

    @classmethod
    def add_default_channels(cls):
        cls.init()
        # Seed-only table (get_channel is the only query), so rebuild it when the columns change
        column_count = cls.db.get_scalar_by_SQL("SELECT count(*) FROM pragma_table_info('ChannelData')")
        if column_count != len(ChannelData.columns) + 1:  # + the id primary key
            cls.db.drop_table(ChannelData())
            cls.db.ensure_table_created(ChannelData())
        if not cls.get_channels_exists():
            channels = [ChannelData('1', 73, 'UL', 439712500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 73, 'UL', 439762500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 73, 'UL', 439812500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 73, 'UL', 439862500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 73, 'UL', 439912500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 73, 'UL', 439962500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 134, 'XL', 439712500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 134, 'XL', 439762500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 134, 'XL', 439812500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 134, 'XL', 439862500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 134, 'XL', 439912500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 134, 'XL', 439962500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 244, 'L', 439712500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 244, 'L', 439762500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 244, 'L', 439812500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 244, 'L', 439862500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 244, 'L', 439912500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 244, 'L', 439962500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 439, 'ML', 439712500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 439, 'ML', 439762500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 439, 'ML', 439812500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 439, 'ML', 439862500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 439, 'ML', 439912500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 439, 'ML', 439962500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 781, 'MF', 439712500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 781, 'MF', 439762500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 781, 'MF', 439812500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 781, 'MF', 439862500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 781, 'MF', 439912500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 781, 'MF', 439962500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 1367, 'F', 439712500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('2', 1367, 'F', 439762500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('3', 1367, 'F', 439812500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('4', 1367, 'F', 439862500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('5', 1367, 'F', 439912500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('6', 1367, 'F', 439962500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('1', 2344, 'XF', 439712500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('2', 2344, 'XF', 439762500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('3', 2344, 'XF', 439812500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('4', 2344, 'XF', 439862500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('5', 2344, 'XF', 439912500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('6', 2344, 'XF', 439962500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('1', 3906, 'UF', 439712500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('2', 3906, 'UF', 439762500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('3', 3906, 'UF', 439812500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('4', 3906, 'UF', 439862500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('5', 3906, 'UF', 439912500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('6', 3906, 'UF', 439962500, 5, 5, True, True, 12, 'DRF1268DS'),

                        ChannelData('HAM1', 73, 'UL', 433737500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 73, 'UL', 433787500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 73, 'UL', 433837500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 73, 'UL', 433887500, 12, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 73, 'UL', 433937500, 12, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 134, 'XL', 433737500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 134, 'XL', 433787500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 134, 'XL', 433837500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 134, 'XL', 433887500, 11, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 134, 'XL', 433937500, 11, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 244, 'L', 433737500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 244, 'L', 433787500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 244, 'L', 433837500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 244, 'L', 433887500, 10, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 244, 'L', 433937500, 10, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 439, 'ML', 433737500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 439, 'ML', 433787500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 439, 'ML', 433837500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 439, 'ML', 433887500, 9, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 439, 'ML', 433937500, 9, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 781, 'MF', 433737500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 781, 'MF', 433787500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 781, 'MF', 433837500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 781, 'MF', 433887500, 8, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 781, 'MF', 433937500, 8, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 1367, 'F', 433737500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM2', 1367, 'F', 433787500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM3', 1367, 'F', 433837500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM4', 1367, 'F', 433887500, 7, 5, True, True, 8, 'DRF1268DS'),
                        ChannelData('HAM5', 1367, 'F', 433937500, 7, 5, True, True, 8, 'DRF1268DS'),

                        ChannelData('HAM1', 2344, 'XF', 433737500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM2', 2344, 'XF', 433787500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM3', 2344, 'XF', 433837500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM4', 2344, 'XF', 433887500, 6, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM5', 2344, 'XF', 433937500, 6, 5, True, True, 12, 'DRF1268DS'),

                        ChannelData('HAM1', 3906, 'UF', 433737500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM2', 3906, 'UF', 433787500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM3', 3906, 'UF', 433837500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM4', 3906, 'UF', 433887500, 5, 5, True, True, 12, 'DRF1268DS'),
                        ChannelData('HAM5', 3906, 'UF', 433937500, 5, 5, True, True, 12, 'DRF1268DS'),
                        # DRF1268DS Compatible 31khz bw modes
                        ChannelData('1', 73, 'UL', 439712500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('2', 73, 'UL', 439762500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('3', 73, 'UL', 439812500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('4', 73, 'UL', 439862500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('5', 73, 'UL', 439912500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('6', 73, 'UL', 439962500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('1', 134, 'XL', 439712500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('2', 134, 'XL', 439762500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('3', 134, 'XL', 439812500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('4', 134, 'XL', 439862500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('5', 134, 'XL', 439912500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('6', 134, 'XL', 439962500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('1', 244, 'L', 439712500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('2', 244, 'L', 439762500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('3', 244, 'L', 439812500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('4', 244, 'L', 439862500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('5', 244, 'L', 439912500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('6', 244, 'L', 439962500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('1', 439, 'ML', 439712500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('2', 439, 'ML', 439762500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('3', 439, 'ML', 439812500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('4', 439, 'ML', 439862500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('5', 439, 'ML', 439912500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('6', 439, 'ML', 439962500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('1', 781, 'MF', 439712500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('2', 781, 'MF', 439762500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('3', 781, 'MF', 439812500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('4', 781, 'MF', 439862500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('5', 781, 'MF', 439912500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('6', 781, 'MF', 439962500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('1', 1367, 'F', 439712500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('2', 1367, 'F', 439762500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('3', 1367, 'F', 439812500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('4', 1367, 'F', 439862500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('5', 1367, 'F', 439912500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('6', 1367, 'F', 439962500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('1', 2344, 'XF', 439712500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('2', 2344, 'XF', 439762500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('3', 2344, 'XF', 439812500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('4', 2344, 'XF', 439862500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('5', 2344, 'XF', 439912500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('6', 2344, 'XF', 439962500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('1', 3906, 'UF', 439712500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('2', 3906, 'UF', 439762500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('3', 3906, 'UF', 439812500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('4', 3906, 'UF', 439862500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('5', 3906, 'UF', 439912500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('6', 3906, 'UF', 439962500, 5, 7, False, False, 12, 'RAK3172'),

                        ChannelData('HAM1', 73, 'UL', 433737500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 73, 'UL', 433787500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 73, 'UL', 433837500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 73, 'UL', 433887500, 12, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 73, 'UL', 433937500, 12, 7, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 134, 'XL', 433737500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 134, 'XL', 433787500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 134, 'XL', 433837500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 134, 'XL', 433887500, 11, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 134, 'XL', 433937500, 11, 7, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 244, 'L', 433737500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 244, 'L', 433787500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 244, 'L', 433837500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 244, 'L', 433887500, 10, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 244, 'L', 433937500, 10, 7, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 439, 'ML', 433737500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 439, 'ML', 433787500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 439, 'ML', 433837500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 439, 'ML', 433887500, 9, 7, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 439, 'ML', 433937500, 9, 7, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 781, 'MF', 433737500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM2', 781, 'MF', 433787500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM3', 781, 'MF', 433837500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM4', 781, 'MF', 433887500, 8, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM5', 781, 'MF', 433937500, 8, 7, False, False, 8, 'RAK3172'),

                        ChannelData('HAM1', 1367, 'F', 433737500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM2', 1367, 'F', 433787500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM3', 1367, 'F', 433837500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM4', 1367, 'F', 433887500, 7, 7, False, False, 8, 'RAK3172'),
                        ChannelData('HAM5', 1367, 'F', 433937500, 7, 7, False, False, 8, 'RAK3172'),

                        ChannelData('HAM1', 2344, 'XF', 433737500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM2', 2344, 'XF', 433787500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM3', 2344, 'XF', 433837500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM4', 2344, 'XF', 433887500, 6, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM5', 2344, 'XF', 433937500, 6, 7, False, False, 12, 'RAK3172'),

                        ChannelData('HAM1', 3906, 'UF', 433737500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM2', 3906, 'UF', 433787500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM3', 3906, 'UF', 433837500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM4', 3906, 'UF', 433887500, 5, 7, False, False, 12, 'RAK3172'),
                        ChannelData('HAM5', 3906, 'UF', 433937500, 5, 7, False, False, 12, 'RAK3172'),

                        # RfBW = 4 => 10.4 kHz (A/B channels overlap with 31 kHz channels of same number)
                        ChannelData('1A', 81, 'UL', 439700000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('1B', 81, 'UL', 439725000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2A', 81, 'UL', 439750000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2B', 81, 'UL', 439775000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3A', 81, 'UL', 439800000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3B', 81, 'UL', 439825000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4A', 81, 'UL', 439850000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4B', 81, 'UL', 439875000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5A', 81, 'UL', 439900000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5B', 81, 'UL', 439925000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6A', 81, 'UL', 439950000, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6B', 81, 'UL', 439975000, 10, 4, False, True, 8, 'RAK3172'),

                        ChannelData('1A', 146, 'XL', 439700000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('1B', 146, 'XL', 439725000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2A', 146, 'XL', 439750000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2B', 146, 'XL', 439775000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3A', 146, 'XL', 439800000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3B', 146, 'XL', 439825000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4A', 146, 'XL', 439850000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4B', 146, 'XL', 439875000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5A', 146, 'XL', 439900000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5B', 146, 'XL', 439925000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6A', 146, 'XL', 439950000, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6B', 146, 'XL', 439975000, 9, 4, False, True, 8, 'RAK3172'),

                        ChannelData('1A', 260, 'L', 439700000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('1B', 260, 'L', 439725000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2A', 260, 'L', 439750000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('2B', 260, 'L', 439775000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3A', 260, 'L', 439800000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('3B', 260, 'L', 439825000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4A', 260, 'L', 439850000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('4B', 260, 'L', 439875000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5A', 260, 'L', 439900000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('5B', 260, 'L', 439925000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6A', 260, 'L', 439950000, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('6B', 260, 'L', 439975000, 8, 4, False, True, 8, 'RAK3172'),

                        ChannelData('1A', 455, 'ML', 439700000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('1B', 455, 'ML', 439725000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('2A', 455, 'ML', 439750000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('2B', 455, 'ML', 439775000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('3A', 455, 'ML', 439800000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('3B', 455, 'ML', 439825000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('4A', 455, 'ML', 439850000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('4B', 455, 'ML', 439875000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('5A', 455, 'ML', 439900000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('5B', 455, 'ML', 439925000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('6A', 455, 'ML', 439950000, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('6B', 455, 'ML', 439975000, 7, 4, False, False, 8, 'RAK3172'),

                        ChannelData('1A', 781, 'MF', 439700000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('1B', 781, 'MF', 439725000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('2A', 781, 'MF', 439750000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('2B', 781, 'MF', 439775000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('3A', 781, 'MF', 439800000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('3B', 781, 'MF', 439825000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('4A', 781, 'MF', 439850000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('4B', 781, 'MF', 439875000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('5A', 781, 'MF', 439900000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('5B', 781, 'MF', 439925000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('6A', 781, 'MF', 439950000, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('6B', 781, 'MF', 439975000, 6, 4, False, False, 12, 'RAK3172'),

                        ChannelData('1A', 1367, 'F', 439700000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('1B', 1367, 'F', 439725000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('2A', 1367, 'F', 439750000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('2B', 1367, 'F', 439775000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('3A', 1367, 'F', 439800000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('3B', 1367, 'F', 439825000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('4A', 1367, 'F', 439850000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('4B', 1367, 'F', 439875000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('5A', 1367, 'F', 439900000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('5B', 1367, 'F', 439925000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('6A', 1367, 'F', 439950000, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('6B', 1367, 'F', 439975000, 5, 4, False, False, 12, 'RAK3172'),

                        ChannelData('HAM1', 73, 'UL', 433737500, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 73, 'UL', 433787500, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 73, 'UL', 433837500, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 73, 'UL', 433887500, 10, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 73, 'UL', 433937500, 10, 4, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 134, 'XL', 433737500, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 134, 'XL', 433787500, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 134, 'XL', 433837500, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 134, 'XL', 433887500, 9, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 134, 'XL', 433937500, 9, 4, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 244, 'L', 433737500, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM2', 244, 'L', 433787500, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM3', 244, 'L', 433837500, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM4', 244, 'L', 433887500, 8, 4, False, True, 8, 'RAK3172'),
                        ChannelData('HAM5', 244, 'L', 433937500, 8, 4, False, True, 8, 'RAK3172'),

                        ChannelData('HAM1', 439, 'ML', 433737500, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('HAM2', 439, 'ML', 433787500, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('HAM3', 439, 'ML', 433837500, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('HAM4', 439, 'ML', 433887500, 7, 4, False, False, 8, 'RAK3172'),
                        ChannelData('HAM5', 439, 'ML', 433937500, 7, 4, False, False, 8, 'RAK3172'),

                        ChannelData('HAM1', 781, 'MF', 433737500, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM2', 781, 'MF', 433787500, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM3', 781, 'MF', 433837500, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM4', 781, 'MF', 433887500, 6, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM5', 781, 'MF', 433937500, 6, 4, False, False, 12, 'RAK3172'),

                        ChannelData('HAM1', 1367, 'F', 433737500, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM2', 1367, 'F', 433787500, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM3', 1367, 'F', 433837500, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM4', 1367, 'F', 433887500, 5, 4, False, False, 12, 'RAK3172'),
                        ChannelData('HAM5', 1367, 'F', 433937500, 5, 4, False, False, 12, 'RAK3172'),

                        ]

            # Mesh runs with CRC on, so those modes read their own copies of the mesh range channels
            channels += [ChannelData(c.Channel, c.DataRate, c.LoraRange, c.Frequency, c.SpreadingFactor,
                                     c.RfBw, True, c.LowDatarateOptimize, c.PreambleLength, c.LoraModem, True)
                         for c in channels
                         if c.LoraModem == 'RAK3172' and c.LoraRange in ('MF', 'F', 'XF', 'UF')]

            for channel in channels:
                DatabaseHelper.WiRocLogger.debug("DatabaseHelper::add_default_channels() Add channel {channel.Channel}")
                cls.save_channel(channel)
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::add_default_channels() Channels added")
        else:
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::add_default_channels() Channels already exists")

    @classmethod
    def get_timeonair(cls, spreadingFactor: int, rfBw: int, codeRate: int, lowDatarateOptimize: bool, header: bool, CRCOn: bool, DRF1268DSCompatMode: bool, preambleLength: int, loraModule: str, meshEnabled: bool) -> TimeOnAirData | None:
        cls.init()
        sql = (f"SELECT * FROM TimeOnAirData WHERE SpreadingFactor = {spreadingFactor} and RfBw = {rfBw} and CodeRate = {codeRate} and LowDatarateOptimize = {lowDatarateOptimize} "
               f"and header = {header} and CRCOn = {CRCOn} and DRF1268DSCompatMode = {DRF1268DSCompatMode} and PreambleLength = {preambleLength} and LoraModem = '" + loraModule + f"' and MeshEnabled = {meshEnabled}")
        print(sql)
        rows = cls.db.get_table_objects_by_SQL(TimeOnAirData, sql)
        if len(rows) >= 1:
            return rows[0]
        return None

    @classmethod
    def save_timeonair(cls, timeonair) -> None:
        cls.init()
        cls.db.save_table_object(timeonair, False)

    @classmethod
    def get_timeonair_exists(cls) -> bool:
        cls.init()
        cnt = cls.db.get_scalar_by_SQL("SELECT count(*) FROM TimeOnAirData")
        return cnt > 0

    @classmethod
    def add_timeonair(cls):
        cls.init()
        column_count = cls.db.get_scalar_by_SQL("SELECT count(*) FROM pragma_table_info('TimeOnAirData')")
        seed_setting = cls.get_setting_by_key("TimeOnAirSeedVersion")
        seed_version = "16"  # bump when the generated TOA values change
        if column_count != len(TimeOnAirData.columns) or seed_setting is None or seed_setting.Value != seed_version:
            # Generated reference data, so rebuild the table when its shape or values change
            cls.db.drop_table(TimeOnAirData())
            cls.db.ensure_table_created(TimeOnAirData())
        if not cls.get_timeonair_exists():
            # RfBW = 5 => 31,25 kHz on DRF1268DS, CodeRate 1 = 4/5
            timeOnAirDatas = [
                        # DRF
                        TimeOnAirData(12, 5, 1, True, True, True, 8, True, "DRF1268DS", 4620, 6586, 3965, 5276, 4620, 5276, 6586),
                        TimeOnAirData(11, 5, 1, True, True, True, 8, True, "DRF1268DS", 2638, 3293, 1982, 2638, 2310, 2638, 3621),
                        TimeOnAirData(10, 5, 1, True, True, True, 8, True, "DRF1268DS", 1319, 1810, 1155, 1483, 1319, 1483, 1974),
                        TimeOnAirData(9, 5, 1, True, True, True, 8, True, "DRF1268DS", 741, 987, 578, 823, 659, 741, 1069),
                        TimeOnAirData(8, 5, 1, True, True, True, 8, True, "DRF1268DS", 412, 575, 330, 453, 371, 412, 575),
                        TimeOnAirData(7, 5, 1, True, True, True, 8, True, "DRF1268DS", 226, 329, 165, 247, 206, 247, 329),
                        TimeOnAirData(6, 5, 1, True, True, True, 12, True, "DRF1268DS", 146, 197, 105, 156, 125, 146, 207),
                        TimeOnAirData(5, 5, 1, True, True, True, 12, True, "DRF1268DS", 88, 124, 63, 93, 78, 88, 129),
                        
                        # CodeRate 2 = 4/6
                        TimeOnAirData(12, 5, 2, True, True, True, 8, True, "DRF1268DS", 5014, 7373, 4227, 5800, 5014, 5800, 7373),
                        TimeOnAirData(11, 5, 2, True, True, True, 8, True, "DRF1268DS", 2900, 3686, 2114, 2900, 2507, 2900, 4080),
                        TimeOnAirData(10, 5, 2, True, True, True, 8, True, "DRF1268DS", 1450, 2040, 1253, 1647, 1450, 1647, 2236),
                        TimeOnAirData(9, 5, 2, True, True, True, 8, True, "DRF1268DS", 823, 1118, 627, 922, 725, 823, 1217),
                        TimeOnAirData(8, 5, 2, True, True, True, 8, True, "DRF1268DS", 461, 657, 362, 510, 412, 461, 657),
                        TimeOnAirData(7, 5, 2, True, True, True, 8, True, "DRF1268DS", 255, 378, 181, 280, 230, 280, 378),
                        TimeOnAirData(6, 5, 2, True, True, True, 12, True, "DRF1268DS", 164, 226, 115, 177, 140, 164, 238),
                        TimeOnAirData(5, 5, 2, True, True, True, 12, True, 'DRF1268DS', 101, 144, 70, 107, 88, 101, 150),

                        # CodeRate 3 = 4/7
                        TimeOnAirData(12, 5, 3, True, True, True, 8, True, "DRF1268DS", 5407, 8159, 4489, 6324, 5407, 6324, 8159),
                        TimeOnAirData(11, 5, 3, True, True, True, 8, True, "DRF1268DS", 3162, 4080, 2245, 3162, 2703, 3162, 4538),
                        TimeOnAirData(10, 5, 3, True, True, True, 8, True, "DRF1268DS", 1581, 2269, 1352, 1810, 1581, 1810, 2499),
                        TimeOnAirData(9, 5, 3, True, True, True, 8, True, "DRF1268DS", 905, 1249, 676, 1020, 791, 905, 1364),
                        TimeOnAirData(8, 5, 3, True, True, True, 8, True, "DRF1268DS", 510, 739, 395, 567, 453, 510, 739),
                        TimeOnAirData(7, 5, 3, True, True, True, 8, True, "DRF1268DS", 284, 427, 198, 312, 255, 312, 427),
                        TimeOnAirData(6, 5, 3, True, True, True, 12, True, 'DRF1268DS', 183, 254, 125, 197, 154, 183, 269),
                        TimeOnAirData(5, 5, 3, True, True, True, 12, True, "DRF1268DS", 113, 163, 77, 120, 99, 113, 170),

                        # CodeRate 4 = 4/8
                        TimeOnAirData(12, 5, 4, True, True, True, 8, True, "DRF1268DS", 5800, 8946, 4751, 6849, 5800, 6849, 8946),
                        TimeOnAirData(11, 5, 4, True, True, True, 8, True, "DRF1268DS", 3424, 4473, 2376, 3424, 2900, 3424, 4997),
                        TimeOnAirData(10, 5, 4, True, True, True, 8, True, "DRF1268DS", 1712, 2499, 1450, 1974, 1712, 1974, 2761),
                        TimeOnAirData(9, 5, 4, True, True, True, 8, True, "DRF1268DS", 987, 1380, 725, 1118, 856, 987, 1511),
                        TimeOnAirData(8, 5, 4, True, True, True, 8, True, "DRF1268DS", 559, 821, 428, 625, 494, 559, 821),
                        TimeOnAirData(7, 5, 4, True, True, True, 8, True, "DRF1268DS", 312, 476, 214, 345, 280, 345, 476),
                        TimeOnAirData(6, 5, 4, True, True, True, 12, True, "DRF1268DS", 201, 283, 136, 218, 168, 201, 300),
                        TimeOnAirData(5, 5, 4, True, True, True, 12, True, 'DRF1268DS', 125, 183, 84, 133, 109, 125, 191),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 0 = 4/4
                        TimeOnAirData(12, 7, 0, True, True, False, 8, False, "RAK3172", 4227, 5276, 3178, 4227, 3703, 4227, 5276),
                        TimeOnAirData(11, 7, 0, True, True, False, 8, False, "RAK3172", 2114, 2900, 1851, 2376, 1851, 2114, 2900),
                        TimeOnAirData(10, 7, 0, True, True, False, 8, False, "RAK3172", 1188, 1450, 926, 1188, 1057, 1188, 1581),
                        TimeOnAirData(9, 7, 0, True, True, False, 8, False, "RAK3172", 594, 791, 463, 659, 528, 594, 856),
                        TimeOnAirData(8, 7, 0, True, True, False, 8, False, "RAK3172", 330, 461, 264, 362, 297, 330, 461),
                        TimeOnAirData(7, 7, 0, True, True, False, 8, False, "RAK3172", 181, 247, 132, 198, 165, 181, 263),
                        TimeOnAirData(6, 7, 0, True, True, False, 12, False, "RAK3172", 111, 160, 87, 119, 103, 119, 168),
                        TimeOnAirData(5, 7, 0, True, True, False, 12, False, "RAK3172", 68, 97, 47, 72, 60, 68, 101),
                        TimeOnAirData(8, 7, 0, False, True, False, 8, False, 'RAK3172', 297, 395, 231, 297, 264, 297, 395),
                        TimeOnAirData(7, 7, 0, False, True, False, 8, False, 'RAK3172', 148, 214, 116, 165, 148, 165, 214),
                        TimeOnAirData(6, 7, 0, False, True, False, 12, False, "RAK3172", 95, 127, 78, 103, 87, 95, 127),
                        TimeOnAirData(5, 7, 0, False, True, False, 12, False, 'RAK3172', 51, 68, 39, 56, 47, 51, 72),
                        
                        # RAK3172 Non Compat mode
                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 1 = 4/5
                        TimeOnAirData(12, 7, 1, True, True, False, 8, False, "RAK3172", 4620, 5931, 3310, 4620, 3965, 4620, 5931),
                        TimeOnAirData(11, 7, 1, True, True, False, 8, False, "RAK3172", 2310, 3293, 1982, 2638, 1982, 2310, 3293),
                        TimeOnAirData(10, 7, 1, True, True, False, 8, False, "RAK3172", 1319, 1647, 991, 1319, 1155, 1319, 1810),
                        TimeOnAirData(9, 7, 1, True, True, False, 8, False, "RAK3172", 659, 905, 496, 741, 578, 659, 987),
                        TimeOnAirData(8, 7, 1, True, True, False, 8, False, "RAK3172", 371, 535, 289, 412, 330, 371, 535),
                        TimeOnAirData(7, 7, 1, True, True, False, 8, False, "RAK3172", 206, 288, 144, 226, 185, 206, 308),
                        TimeOnAirData(6, 7, 1, True, True, False, 12, False, 'RAK3172', 125, 187, 95, 136, 115, 136, 197),
                        TimeOnAirData(5, 7, 1, True, True, False, 12, False, 'RAK3172', 78, 114, 52, 83, 68, 78, 119),

                        TimeOnAirData(8, 7, 1, False, True, False, 8, False, 'RAK3172', 330, 453, 248, 330, 289, 330, 453),
                        TimeOnAirData(7, 7, 1, False, True, False, 8, False, 'RAK3172', 165, 247, 124, 185, 165, 185, 247),
                        TimeOnAirData(6, 7, 1, False, True, False, 12, False, 'RAK3172', 105, 146, 84, 115, 95, 105, 146),
                        TimeOnAirData(5, 7, 1, False, True, False, 12, False, "RAK3172", 58, 78, 42, 63, 52, 58, 83),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 2 = 4/6
                        TimeOnAirData(12, 7, 2, True, True, False, 8, False, "RAK3172", 5014, 6586, 3441, 5014, 4227, 5014, 6586),
                        TimeOnAirData(11, 7, 2, True, True, False, 8, False, "RAK3172", 2507, 3686, 2114, 2900, 2114, 2507, 3686),
                        TimeOnAirData(10, 7, 2, True, True, False, 8, False, "RAK3172", 1450, 1843, 1057, 1450, 1253, 1450, 2040),
                        TimeOnAirData(9, 7, 2, True, True, False, 8, False, "RAK3172", 725, 1020, 528, 823, 627, 725, 1118),
                        TimeOnAirData(8, 7, 2, True, True, False, 8, False, "RAK3172", 412, 608, 313, 461, 362, 412, 608),
                        TimeOnAirData(7, 7, 2, True, True, False, 8, False, "RAK3172", 230, 329, 157, 255, 206, 230, 353),
                        TimeOnAirData(6, 7, 2, True, True, False, 12, False, 'RAK3172', 140, 214, 103, 152, 127, 152, 226),
                        TimeOnAirData(5, 7, 2, True, True, False, 12, False, "RAK3172", 88, 131, 58, 94, 76, 88, 137),
                        
                        TimeOnAirData(8, 7, 2, False, True, False, 8, False, 'RAK3172', 362, 510, 264, 362, 313, 362, 510),
                        TimeOnAirData(7, 7, 2, False, True, False, 8, False, "RAK3172", 181, 280, 132, 206, 181, 206, 280),
                        TimeOnAirData(6, 7, 2, False, True, False, 12, False, "RAK3172", 115, 164, 91, 127, 103, 115, 164),
                        TimeOnAirData(5, 7, 2, False, True, False, 12, False, "RAK3172", 64, 88, 45, 70, 58, 64, 94),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 3 = 4/7
                        TimeOnAirData(12, 7, 3, True, True, False, 8, False, "RAK3172", 5407, 7242, 3572, 5407, 4489, 5407, 7242),
                        TimeOnAirData(11, 7, 3, True, True, False, 8, False, "RAK3172", 2703, 4080, 2245, 3162, 2245, 2703, 4080),
                        TimeOnAirData(10, 7, 3, True, True, False, 8, False, "RAK3172", 1581, 2040, 1122, 1581, 1352, 1581, 2269),
                        TimeOnAirData(9, 7, 3, True, True, False, 8, False, "RAK3172", 791, 1135, 561, 905, 676, 791, 1249),
                        TimeOnAirData(8, 7, 3, True, True, False, 8, False, "RAK3172", 453, 682, 338, 510, 395, 453, 682),
                        TimeOnAirData(7, 7, 3, True, True, False, 8, False, "RAK3172", 255, 370, 169, 284, 226, 255, 398),
                        TimeOnAirData(6, 7, 3, True, True, False, 12, False, "RAK3172", 154, 240, 111, 168, 140, 168, 254),
                        TimeOnAirData(5, 7, 3, True, True, False, 12, False, 'RAK3172', 99, 149, 63, 106, 84, 99, 156),

                        TimeOnAirData(8, 7, 3, False, True, False, 8, False, "RAK3172", 395, 567, 281, 395, 338, 395, 567),
                        TimeOnAirData(7, 7, 3, False, True, False, 8, False, 'RAK3172', 198, 312, 140, 226, 198, 226, 312),
                        TimeOnAirData(6, 7, 3, False, True, False, 12, False, "RAK3172", 125, 183, 97, 140, 111, 125, 183),
                        TimeOnAirData(5, 7, 3, False, True, False, 12, False, 'RAK3172', 70, 99, 48, 77, 63, 70, 106),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 4 = 4/8
                        TimeOnAirData(12, 7, 4, True, True, False, 8, False, "RAK3172", 5800, 7897, 3703, 5800, 4751, 5800, 7897),
                        TimeOnAirData(11, 7, 4, True, True, False, 8, False, "RAK3172", 2900, 4473, 2376, 3424, 2376, 2900, 4473),
                        TimeOnAirData(10, 7, 4, True, True, False, 8, False, "RAK3172", 1712, 2236, 1188, 1712, 1450, 1712, 2499),
                        TimeOnAirData(9, 7, 4, True, True, False, 8, False, "RAK3172", 856, 1249, 594, 987, 725, 856, 1380),
                        TimeOnAirData(8, 7, 4, True, True, False, 8, False, "RAK3172", 494, 756, 362, 559, 428, 494, 756),
                        TimeOnAirData(7, 7, 4, True, True, False, 8, False, "RAK3172", 280, 411, 181, 312, 247, 280, 443),
                        TimeOnAirData(6, 7, 4, True, True, False, 12, False, "RAK3172", 168, 267, 119, 185, 152, 185, 283),
                        TimeOnAirData(5, 7, 4, True, True, False, 12, False, "RAK3172", 109, 166, 68, 117, 92, 109, 174),

                        TimeOnAirData(8, 7, 4, False, True, False, 8, False, "RAK3172", 428, 625, 297, 428, 362, 428, 625),
                        TimeOnAirData(7, 7, 4, False, True, False, 8, False, 'RAK3172', 214, 345, 148, 247, 214, 247, 345),
                        TimeOnAirData(6, 7, 4, False, True, False, 12, False, "RAK3172", 136, 201, 103, 152, 119, 136, 201),
                        TimeOnAirData(5, 7, 4, False, True, False, 12, False, 'RAK3172', 76, 109, 51, 84, 68, 76, 117),

                        # RAK3172 Compat mode
                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 1 = 4/5
                        TimeOnAirData(12, 7, 1, True, True, False, 8, True, "RAK3172", 4620, 5931, 3965, 4620, 3965, 4620, 6586),
                        TimeOnAirData(11, 7, 1, True, True, False, 8, True, "RAK3172", 2310, 3293, 1982, 2638, 2310, 2638, 3293),
                        TimeOnAirData(10, 7, 1, True, True, False, 8, True, "RAK3172", 1319, 1810, 991, 1319, 1155, 1319, 1810),
                        TimeOnAirData(9, 7, 1, True, True, False, 8, True, "RAK3172", 659, 987, 496, 741, 659, 741, 987),
                        TimeOnAirData(8, 7, 1, True, True, False, 8, True, "RAK3172", 371, 535, 289, 412, 330, 412, 575),
                        TimeOnAirData(7, 7, 1, True, True, False, 8, True, "RAK3172", 206, 308, 165, 226, 185, 226, 329),
                        TimeOnAirData(6, 7, 1, True, True, False, 12, True, 'RAK3172', 136, 187, 95, 146, 115, 136, 197),
                        TimeOnAirData(5, 7, 1, True, True, False, 12, True, 'RAK3172', 78, 119, 58, 88, 68, 83, 124),

                        TimeOnAirData(6, 7, 1, False, True, False, 12, True, 'RAK3172', 105, 146, 84, 115, 95, 115, 156),
                        TimeOnAirData(5, 7, 1, False, True, False, 12, True, "RAK3172", 58, 83, 47, 63, 52, 63, 88),
                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 2 = 4/6
                        TimeOnAirData(12, 7, 2, True, True, False, 8, True, "RAK3172", 5014, 6586, 4227, 5014, 4227, 5014, 7373),
                        TimeOnAirData(11, 7, 2, True, True, False, 8, True, "RAK3172", 2507, 3686, 2114, 2900, 2507, 2900, 3686),
                        TimeOnAirData(10, 7, 2, True, True, False, 8, True, "RAK3172", 1450, 2040, 1057, 1450, 1253, 1450, 2040),
                        TimeOnAirData(9, 7, 2, True, True, False, 8, True, "RAK3172", 725, 1118, 528, 823, 725, 823, 1118),
                        TimeOnAirData(8, 7, 2, True, True, False, 8, True, "RAK3172", 412, 608, 313, 461, 362, 461, 657),
                        TimeOnAirData(7, 7, 2, True, True, False, 8, True, "RAK3172", 230, 353, 181, 255, 206, 255, 378),
                        TimeOnAirData(6, 7, 2, True, True, False, 12, True, 'RAK3172', 152, 214, 103, 164, 127, 152, 226),
                        TimeOnAirData(5, 7, 2, True, True, False, 12, True, "RAK3172", 88, 137, 64, 101, 76, 94, 144),

                        TimeOnAirData(6, 7, 2, False, True, False, 12, True, 'RAK3172', 115, 164, 91, 127, 103, 127, 177),
                        TimeOnAirData(5, 7, 2, False, True, False, 12, True, "RAK3172", 64, 94, 51, 70, 58, 70, 101),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 3 = 4/7
                        TimeOnAirData(12, 7, 3, True, True, False, 8, True, "RAK3172", 5407, 7242, 4489, 5407, 4489, 5407, 8159),
                        TimeOnAirData(11, 7, 3, True, True, False, 8, True, "RAK3172", 2703, 4080, 2245, 3162, 2703, 3162, 4080),
                        TimeOnAirData(10, 7, 3, True, True, False, 8, True, "RAK3172", 1581, 2269, 1122, 1581, 1352, 1581, 2269),
                        TimeOnAirData(9, 7, 3, True, True, False, 8, True, "RAK3172", 791, 1249, 561, 905, 791, 905, 1249),
                        TimeOnAirData(8, 7, 3, True, True, False, 8, True, "RAK3172", 453, 682, 338, 510, 395, 510, 739),
                        TimeOnAirData(7, 7, 3, True, True, False, 8, True, "RAK3172", 255, 398, 198, 284, 226, 284, 427),
                        TimeOnAirData(6, 7, 3, True, True, False, 12, True, "RAK3172", 168, 240, 111, 183, 140, 168, 254),
                        TimeOnAirData(5, 7, 3, True, True, False, 12, True, 'RAK3172', 99, 156, 70, 113, 84, 106, 163),

                        TimeOnAirData(6, 7, 3, False, True, False, 12, True, 'RAK3172', 125, 183, 97, 140, 111, 140, 197),
                        TimeOnAirData(5, 7, 3, False, True, False, 12, True, 'RAK3172', 70, 106, 56, 77, 63, 77, 113),

                        # RfBW = 7 => 31,25 kHz on RAK3172, CodeRate 4 = 4/8
                        TimeOnAirData(12, 7, 4, True, True, False, 8, True, "RAK3172", 5800, 7897, 4751, 5800, 4751, 5800, 8946),
                        TimeOnAirData(11, 7, 4, True, True, False, 8, True, "RAK3172", 2900, 4473, 2376, 3424, 2900, 3424, 4473),
                        TimeOnAirData(10, 7, 4, True, True, False, 8, True, "RAK3172", 1712, 2499, 1188, 1712, 1450, 1712, 2499),
                        TimeOnAirData(9, 7, 4, True, True, False, 8, True, "RAK3172", 856, 1380, 594, 987, 856, 987, 1380),
                        TimeOnAirData(8, 7, 4, True, True, False, 8, True, "RAK3172", 494, 756, 362, 559, 428, 559, 821),
                        TimeOnAirData(7, 7, 4, True, True, False, 8, True, "RAK3172", 280, 443, 214, 312, 247, 312, 476),
                        TimeOnAirData(6, 7, 4, True, True, False, 12, True, "RAK3172", 185, 267, 119, 201, 152, 185, 283),
                        TimeOnAirData(5, 7, 4, True, True, False, 12, True, 'RAK3172', 109, 174, 76, 125, 92, 117, 183),

                        TimeOnAirData(6, 7, 4, False, True, False, 12, True, 'RAK3172', 136, 201, 103, 152, 119, 152, 218),
                        TimeOnAirData(5, 7, 4, False, True, False, 12, True, 'RAK3172', 76, 117, 60, 84, 68, 84, 125),

                        # Non compat mode
                        # RfBW = 4 => 10.4 kHz on RAK3172, CodeRate 0=4/4
                        # recommended to no use LDO for spreadingfactor 5,6,7 so maybe change that...
                        TimeOnAirData(10, 4, 0, True, True, False, 8, False, "RAK3172", 3569, 4357, 2782, 3569, 3175, 3569, 4751),
                        TimeOnAirData(9, 4, 0, True, True, False, 8, False, "RAK3172", 1785, 2375, 1391, 1982, 1588, 1785, 2572),
                        TimeOnAirData(8, 4, 0, True, True, False, 8, False, "RAK3172", 991, 1385, 794, 1089, 892, 991, 1385),
                        TimeOnAirData(7, 4, 0, False, True, False, 8, False, "RAK3172", 446, 643, 348, 495, 446, 495, 643),
                        TimeOnAirData(6, 4, 0, False, True, False, 12, False, "RAK3172", 285, 383, 235, 309, 260, 285, 383),
                        TimeOnAirData(5, 4, 0, False, True, False, 12, False, 'RAK3172', 155, 204, 118, 167, 142, 155, 216),

                        # CodeRate 1=4/5
                        TimeOnAirData(10, 4, 1, True, True, False, 8, False, "RAK3172", 3963, 4948, 2978, 3963, 3471, 3963, 5440),
                        TimeOnAirData(9, 4, 1, True, True, False, 8, False, "RAK3172", 1982, 2720, 1489, 2228, 1735, 1982, 2966),
                        TimeOnAirData(8, 4, 1, True, True, False, 8, False, "RAK3172", 1114, 1606, 868, 1237, 991, 1114, 1606),
                        TimeOnAirData(7, 4, 1, False, True, False, 8, False, "RAK3172", 495, 742, 372, 557, 495, 557, 742),
                        TimeOnAirData(6, 4, 1, False, True, False, 12, False, 'RAK3172', 315, 438, 254, 346, 285, 315, 438),
                        TimeOnAirData(5, 4, 1, False, True, False, 12, False, 'RAK3172', 173, 235, 127, 188, 158, 173, 250),

                        # CodeRate 2=4/6
                        TimeOnAirData(10, 4, 2, True, True, False, 8, False, "RAK3172", 4357, 5538, 3175, 4357, 3766, 4357, 6129),
                        TimeOnAirData(9, 4, 2, True, True, False, 8, False, "RAK3172", 2178, 3065, 1588, 2474, 1883, 2178, 3360),
                        TimeOnAirData(8, 4, 2, True, True, False, 8, False, "RAK3172", 1237, 1828, 942, 1385, 1089, 1237, 1828),
                        TimeOnAirData(7, 4, 2, False, True, False, 8, False, "RAK3172", 545, 840, 397, 618, 545, 618, 840),
                        TimeOnAirData(6, 4, 2, False, True, False, 12, False, 'RAK3172', 346, 494, 272, 383, 309, 346, 494),
                        TimeOnAirData(5, 4, 2, False, True, False, 12, False, 'RAK3172', 192, 265, 136, 210, 173, 192, 284),

                        # CodeRate 3=4/7
                        TimeOnAirData(10, 4, 3, True, True, False, 8, False, "RAK3172", 4751, 6129, 3372, 4751, 4062, 4751, 6818),
                        TimeOnAirData(9, 4, 3, True, True, False, 8, False, "RAK3172", 2375, 3409, 1686, 2720, 2031, 2375, 3754),
                        TimeOnAirData(8, 4, 3, True, True, False, 8, False, "RAK3172", 1360, 2049, 1015, 1532, 1188, 1360, 2049),
                        TimeOnAirData(7, 4, 3, False, True, False, 8, False, "RAK3172", 594, 938, 422, 680, 594, 680, 938),
                        TimeOnAirData(6, 4, 3, False, True, False, 12, False, 'RAK3172', 377, 549, 291, 420, 334, 377, 549),
                        TimeOnAirData(5, 4, 3, False, True, False, 12, False, "RAK3172", 210, 296, 145, 232, 188, 210, 318),

                        # CodeRate 4=4/8
                        TimeOnAirData(10, 4, 4, True, True, False, 8, False, "RAK3172", 5145, 6720, 3569, 5145, 4357, 5145, 7508),
                        TimeOnAirData(9, 4, 4, True, True, False, 8, False, "RAK3172", 2572, 3754, 1785, 2966, 2178, 2572, 4148),
                        TimeOnAirData(8, 4, 4, True, True, False, 8, False, "RAK3172", 1483, 2271, 1089, 1680, 1286, 1483, 2271),
                        TimeOnAirData(7, 4, 4, False, True, False, 8, False, "RAK3172", 643, 1037, 446, 742, 643, 742, 1037),
                        TimeOnAirData(6, 4, 4, False, True, False, 12, False, 'RAK3172', 408, 605, 309, 457, 358, 408, 605),
                        TimeOnAirData(5, 4, 4, False, True, False, 12, False, "RAK3172", 228, 327, 155, 253, 204, 228, 352),

                        # Fixed length, no header mode, CodeRate 0
                        TimeOnAirData(11, 4, 0, True, False, False, 8, False, "RAK3172", 6351, None, 4775, None, 5563, 6351, 7926),
                        TimeOnAirData(10, 4, 0, True, False, False, 8, False, "RAK3172", 3175, None, 2388, None, 2782, 3175, 4357),
                        TimeOnAirData(9, 4, 0, True, False, False, 8, False, "RAK3172", 1588, None, 1194, None, 1588, 1785, 2375),
                        TimeOnAirData(8, 4, 0, True, False, False, 8, False, "RAK3172", 892, None, 695, None, 794, 892, 1286),
                        TimeOnAirData(7, 4, 0, False, False, False, 8, False, "RAK3172", 446, None, 348, None, 397, 446, 594),
                        TimeOnAirData(6, 4, 0, False, False, False, 12, False, 'RAK3172', 260, 358, 211, 285, 235, 260, 358),
                        TimeOnAirData(5, 4, 0, False, False, False, 12, False, "RAK3172", 142, 192, 105, 155, 130, 142, 204),

                        # TOA values are computed, not measured, with SX126x datasheet 6.1.4
                        # (matches the Semtech LoRa calculator). For payload L bytes:
                        #   num = 8L - 4SF + (28 for SF7+, 20 for SF5/6) + 16*CRC - 20*(1 - header)
                        #   n   = 8 + ceil(max(num, 0) / (4*(SF - 2*LDRO))) * (CR + 4)
                        #   TOA = round((n + preamble + overhead) * 2^SF / BW * 1000) ms
                        # overhead is 4.25 symbols for SF7+, 6.25 for SF5/6. CRC and header are
                        # the row's flags. RfBw 5 and 7 = 31.25 kHz, RfBw 4 = 10.4 kHz.
                        # L per column: punch 14, double punch 25, ack 7, status 16, ham 11,
                        # single subsecond 15, double subsecond 27 (LoraRadioMessageRS.MessageLengths).
                        # DRF1268DS rows and RAK3172 compat-mode rows use L + 1 (the DRF1268DS
                        # module adds a frame byte; compat mode mimics its framing). Mesh rows use
                        # L + 3 (3-byte header, mesh range channels only) and have CRC on, matching
                        # the mesh ChannelData rows.
                        # Bump seed_version when these values or MessageLengths change.
                        TimeOnAirData(8, 7, 0, False, True, True, 8, False, 'RAK3172', 330, 428, 264, 362, 297, 330, 428, True),
                        TimeOnAirData(8, 7, 1, False, True, True, 8, False, 'RAK3172', 371, 494, 289, 412, 330, 371, 494, True),
                        TimeOnAirData(8, 7, 2, False, True, True, 8, False, 'RAK3172', 412, 559, 313, 461, 362, 412, 559, True),
                        TimeOnAirData(8, 7, 3, False, True, True, 8, False, 'RAK3172', 453, 625, 338, 510, 395, 453, 625, True),
                        TimeOnAirData(8, 7, 4, False, True, True, 8, False, 'RAK3172', 494, 690, 362, 559, 428, 494, 690, True),
                        TimeOnAirData(7, 7, 0, False, True, True, 8, False, 'RAK3172', 181, 230, 148, 181, 165, 181, 247, True),
                        TimeOnAirData(7, 7, 1, False, True, True, 8, False, 'RAK3172', 206, 267, 165, 206, 185, 206, 288, True),
                        TimeOnAirData(7, 7, 2, False, True, True, 8, False, 'RAK3172', 230, 304, 181, 230, 206, 230, 329, True),
                        TimeOnAirData(7, 7, 3, False, True, True, 8, False, 'RAK3172', 255, 341, 198, 255, 226, 255, 370, True),
                        TimeOnAirData(7, 7, 4, False, True, True, 8, False, 'RAK3172', 280, 378, 214, 280, 247, 280, 411, True),
                        TimeOnAirData(6, 7, 0, False, True, True, 12, False, 'RAK3172', 111, 136, 87, 111, 103, 111, 144, True),
                        TimeOnAirData(6, 7, 1, False, True, True, 12, False, 'RAK3172', 125, 156, 95, 125, 115, 125, 166, True),
                        TimeOnAirData(6, 7, 2, False, True, True, 12, False, 'RAK3172', 140, 177, 103, 140, 127, 140, 189, True),
                        TimeOnAirData(6, 7, 3, False, True, True, 12, False, 'RAK3172', 154, 197, 111, 154, 140, 154, 211, True),
                        TimeOnAirData(6, 7, 4, False, True, True, 12, False, 'RAK3172', 168, 218, 119, 168, 152, 168, 234, True),
                        TimeOnAirData(5, 7, 0, False, True, True, 12, False, 'RAK3172', 60, 76, 47, 64, 56, 60, 80, True),
                        TimeOnAirData(5, 7, 1, False, True, True, 12, False, 'RAK3172', 68, 88, 52, 73, 63, 68, 93, True),
                        TimeOnAirData(5, 7, 2, False, True, True, 12, False, 'RAK3172', 76, 101, 58, 82, 70, 76, 107, True),
                        TimeOnAirData(5, 7, 3, False, True, True, 12, False, 'RAK3172', 84, 113, 63, 91, 77, 84, 120, True),
                        TimeOnAirData(5, 7, 4, False, True, True, 12, False, 'RAK3172', 92, 125, 68, 101, 84, 92, 133, True),
                        TimeOnAirData(6, 4, 0, False, True, True, 12, False, 'RAK3172', 334, 408, 260, 334, 309, 334, 432, True),
                        TimeOnAirData(6, 4, 1, False, True, True, 12, False, 'RAK3172', 377, 469, 285, 377, 346, 377, 500, True),
                        TimeOnAirData(6, 4, 2, False, True, True, 12, False, 'RAK3172', 420, 531, 309, 420, 383, 420, 568, True),
                        TimeOnAirData(6, 4, 3, False, True, True, 12, False, 'RAK3172', 463, 592, 334, 463, 420, 463, 635, True),
                        TimeOnAirData(6, 4, 4, False, True, True, 12, False, 'RAK3172', 506, 654, 358, 506, 457, 506, 703, True),
                        TimeOnAirData(5, 4, 0, False, True, True, 12, False, 'RAK3172', 179, 228, 142, 192, 167, 179, 241, True),
                        TimeOnAirData(5, 4, 1, False, True, True, 12, False, 'RAK3172', 204, 265, 158, 219, 188, 204, 281, True),
                        TimeOnAirData(5, 4, 2, False, True, True, 12, False, 'RAK3172', 228, 302, 173, 247, 210, 228, 321, True),
                        TimeOnAirData(5, 4, 3, False, True, True, 12, False, 'RAK3172', 253, 339, 188, 275, 232, 253, 361, True),
                        TimeOnAirData(5, 4, 4, False, True, True, 12, False, 'RAK3172', 278, 376, 204, 302, 253, 278, 401, True),

                # BW 10kHz: (fixed lenght... 44.76bps 166.8dB) 81 bps 164.3dB, 146.48 bps 161.8 dB, 260.42 bps 159.3dB, 455.74bps 156.8dB, 781.27bps 154.3dB, 1302.1bps 151.8dB
                        # BW 31kHz:                                    73 bps 164.6dB, 134.27 bps 162.1 dB, 244.14 bps 159.6dB, 439.45bps 157.1dB, 781.25bps 154.6dB, 1367.1bps 152.1dB
                    ]

            for timeOnAirData in timeOnAirDatas:
                cls.save_timeonair(timeOnAirData)
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::add_timeonair() TimeOnAirData added")
        else:
            DatabaseHelper.WiRocLogger.debug("DatabaseHelper::add_timeonair() TimeOnAirData already exists")
        seed_setting_data = SettingData()
        seed_setting_data.Key, seed_setting_data.Value = "TimeOnAirSeedVersion", seed_version
        cls.save_setting(seed_setting_data)

    # BluetoothSerialPortData
    @classmethod
    def get_bluetooth_serial_ports(cls):
        cls.init()
        rows = cls.db.get_table_objects(BluetoothSerialPortData)
        return rows

    @classmethod
    def get_bluetooth_serial_port(cls, deviceBluetoothAddress):
        cls.init()
        sql = ("SELECT * FROM BluetoothSerialPortData WHERE DeviceBTAddress = '" + deviceBluetoothAddress + "'")
        rows = cls.db.get_table_objects_by_SQL(BluetoothSerialPortData, sql)
        return rows

    @classmethod
    def save_bluetooth_serial_port(cls, bluetoothSerialPortData):
        cls.init()
        rowid = cls.db.save_table_object(bluetoothSerialPortData)
        return rowid

    @classmethod
    def delete_bluetooth_serial_port(cls, deviceBluetoothAddress):
        cls.init()
        db = cls.db
        db.execute_SQL("DELETE FROM BluetoothSerialPortData WHERE DeviceBTAddress = '" + deviceBluetoothAddress + "'")
        return None
