__author__ = 'henla464'

from datetime import datetime
from struct import *

from werkzeug.sansio.multipart import Preamble

from constants import *
from utils.utils import Utils
import logging
from typing import Protocol


class SettingData(object):
    columns = [("Key", str), ("Value", str)]

    def __init__(self):
        self.id: int | None = None
        self.Key: str | None  = None
        self.Value: str | None = None


class ErrorCodeData(object):
    columns = [("Code", str), ("Message", str)]
    ERR_LORA_CONF = "ERR_LORA_CONF"
    ERR_SI_USB_CONF = "ERR_SI_USB_CONF"
    ERR_LORA_MODULE_COM = "ERR_LORA_MODULE_COM"

    def __init__(self):
        self.id: int | None = None
        self.Code: str | None = None
        self.Message: str | None = None


class ChannelData(object):
    columns = [("Channel", str), ("DataRate", int),  ("LoraRange", str),
               ("Frequency", int), ("SpreadingFactor", int), ("RfBw", int),
               ("CRCOn", bool), ("LowDatarateOptimize", bool), ("PreambleLength", int),
               ("LoraModem", str), ("MeshEnabled", bool)]

    def __init__(self, Channel: str | None = None, DataRate: int | None = None, LoraRange: str | None = None,
                 Frequency: int | None = None, SpreadingFactor: int | None = None, RfBw: int | None = None,
                 CRCOn: bool | None = None, LowDatarateOptimize: bool | None = None, PreambleLength: int | None = None,
                 LoraModem: str | None = None, MeshEnabled: bool = False):
        self.id: int | None = None
        self.Channel: str | None = Channel
        self.DataRate: int | None = DataRate
        self.LoraRange: str | None = LoraRange
        self.Frequency: int | None = Frequency
        self.SpreadingFactor: int | None = SpreadingFactor
        self.RfBw: int | None = RfBw
        self.CRCOn: bool | None = CRCOn
        self.LowDatarateOptimize: bool | None = LowDatarateOptimize
        self.PreambleLength: int | None = PreambleLength
        self.LoraModem: str | None = LoraModem
        self.MeshEnabled: bool = MeshEnabled


class TimeOnAirData(object):
    columns = [("SpreadingFactor", int), ("RfBw", int),
               ("CodeRate", int), ("LowDatarateOptimize", bool),
               ("Header", bool), ("CRCOn", bool), ("PreambleLength", int),
               ("DRF1268DSCompatMode", bool), ("LoraModem", bool),
               ("PunchTOA", int), ("DoublePunchTOA", int), ("AckTOA", int),
               ("StatusTOA", int), ("HAMCallSignTOA", int),
               ("SingleSubSecondTOA", int), ("DoubleSubSecondTOA", int),
               ("MeshEnabled", bool)]

    def __init__(self, SpreadingFactor: int | None = None, RfBw: int | None = None,
                 CodeRate: int | None = None, LowDatarateOptimize: bool | None = None,
                 Header: bool | None = None, CRCOn: bool | None = None, PreambleLength: int | None = None,
                 DRF1268DSCompatMode: bool | None = None, LoraModem: str | None = None,
                 PunchTOA: int | None = None, DoublePunchTOA: int | None = None, AckTOA: int | None = None,
                 StatusTOA: int | None = None, HAMCallSignTOA: int | None = None,
                 SingleSubSecondTOA: int | None = None, DoubleSubSecondTOA: int | None = None,
                 MeshEnabled: bool = False):
        self.id: int | None = None
        self.SpreadingFactor: int | None = SpreadingFactor
        self.RfBw: int | None = RfBw
        self.CodeRate: int | None = CodeRate
        self.LowDatarateOptimize: bool | None = LowDatarateOptimize
        self.Header: bool | None = Header
        self.CRCOn: bool | None = CRCOn
        self.PreambleLength: int | None = PreambleLength
        self.DRF1268DSCompatMode: bool | None = DRF1268DSCompatMode
        self.LoraModem: str | None = LoraModem
        self.PunchTOA: int | None = PunchTOA
        self.DoublePunchTOA: int | None = DoublePunchTOA
        self.AckTOA: int | None = AckTOA
        self.StatusTOA: int | None = StatusTOA
        self.HAMCallSignTOA: int | None = HAMCallSignTOA
        self.SingleSubSecondTOA: int | None = SingleSubSecondTOA
        self.DoubleSubSecondTOA: int | None = DoubleSubSecondTOA
        self.MeshEnabled: bool = MeshEnabled


class MessageBoxData(object):
    # MessageTypeName: LORA, SI, REPEATER, SRR, SITEST
    # MessageSubTypeName: LoraRadioMessage, SIMessage, SIMessageDouble, Status, Ack
    columns = [("MessageData", bytearray), ("PowerCycleCreated", int),
               ("MessageTypeName", str), 
               ("InstanceName", str),
               ("MessageSubTypeName", str), 
               ("MessageSource", str), 
               ("MemoryAddress", int),
               ("SICardNumber", str),
               ("SIStationSerialNumber", str), ("SportIdentHour", str),
               ("SportIdentMinute", str), ("SportIdentSecond", str),
               ("SIStationNumber", str),

               ("SICardNumber2", str),
               ("SportIdentHour2", str),
               ("SportIdentMinute2", str),
               ("SportIdentSecond2", str),
               ("SIStationNumber2", str),
               ("LowBattery", str), ("RSSIValue", int),
               ("LinkQuality", int), ("Channel", int),
               ("ChecksumOK", bool), ("CreatedDate", datetime),
               ("PunchSequenceNumber1", int), ("PunchSequenceNumber2", int)]

    def __init__(self):
        self.id = None
        self.MessageData: bytearray | None = None
        self.PowerCycleCreated = None
        self.MessageTypeName = None
        self.InstanceName = None
        self.MessageSubTypeName = None
        self.MessageSource = None
        self.MemoryAddress = None
        self.SICardNumber = None
        self.SIStationSerialNumber = None
        self.SportIdentHour = None
        self.SportIdentMinute = None
        self.SportIdentSecond = None
        self.SIStationNumber = None

        self.SICardNumber2 = None
        self.SportIdentHour2 = None
        self.SportIdentMinute2 = None
        self.SportIdentSecond2 = None
        self.SIStationNumber2 = None

        self.LowBattery = None
        self.RSSIValue = None
        self.LinkQuality = None
        self.Channel = None
        self.ChecksumOK = None
        self.CreatedDate = None
        self.PunchSequenceNumber1 = None
        self.PunchSequenceNumber2 = None


class MessageBoxArchiveData(object):
    columns = [("OrigId", int), ("MessageData", bytes), ("PowerCycleCreated", int),
               ("MessageTypeName", str), ("InstanceName", str),
               ("MessageSubTypeName", str), 
               ("MessageSource", str), 
               ("MemoryAddress", int),
               ("SICardNumber", str),
               ("SIStationSerialNumber", str), ("SportIdentHour", str),
               ("SportIdentMinute", str), ("SportIdentSecond", str),
               ("SIStationNumber", str),
               ("SICardNumber2", str),
               ("SportIdentHour2", str),
               ("SportIdentMinute2", str),
               ("SportIdentSecond2", str),
               ("SIStationNumber2", str),
               ("LowBattery", str), ("RSSIValue", int),
               ("LinkQuality", int), ("Channel", int),
               ("ChecksumOK", bool), ("CreatedDate", datetime),
               ("ResubmittedLora", bool), ("ResubmittedSirap", bool), ("ResubmittedRoc", bool),
               ("PunchSequenceNumber1", int), ("PunchSequenceNumber2", int)]

    def __init__(self):
        self.id = None
        self.OrigId = None
        self.MessageData: bytearray | None = None
        self.PowerCycleCreated = None
        self.MessageTypeName = None
        self.InstanceName = None
        self.MessageSubTypeName = None
        self.MessageSource = None
        self.MemoryAddress = None
        self.SICardNumber = None
        self.SIStationSerialNumber = None
        self.SportIdentHour = None
        self.SportIdentMinute = None
        self.SportIdentSecond = None
        self.SIStationNumber = None

        self.SICardNumber2 = None
        self.SportIdentHour2 = None
        self.SportIdentMinute2 = None
        self.SportIdentSecond2 = None
        self.SIStationNumber2 = None

        self.LowBattery = None
        self.RSSIValue = None
        self.LinkQuality = None
        self.Channel = None
        self.ChecksumOK = None
        self.CreatedDate = None
        self.ResubmittedLora: bool = False
        self.ResubmittedSirap: bool = False
        self.ResubmittedRoc: bool = False
        self.PunchSequenceNumber1 = None
        self.PunchSequenceNumber2 = None


class RepeaterMessageBoxData(object):
    columns = [("MessageData", bytes), ("MessageTypeName", str), ("PowerCycleCreated", int),
               ("InstanceName", str), ("MessageSubTypeName", str), ("ChecksumOK", bool),
               ("MessageSource", str), ("SICardNumber", int), ("SportIdentHour", int),
               ("SportIdentMinute", int), ("SportIdentSecond", int), ("MessageID", bytes),
               ("AckRequested", bool), ("SIStationNumber", int),
               ("SICardNumber2", int), ("SportIdentHour2", int),
               ("SportIdentMinute2", int), ("SportIdentSecond2", int), ("SIStationNumber2", int),
               ("RepeaterRequested", bool), ("NoOfTimesSeen", int), ("NoOfTimesAckSeen", int),
               ("Acked", bool), ("AckedTime", datetime), ("MessageBoxId", int), ("RSSIValue", int), 
               ("AckRSSIValue", int), ("AckLinkQuality", int),
               ("LastSeenTime", datetime), ("CreatedDate", datetime)]

    def __init__(self):
        self.id = None
        self.MessageData: bytearray | None = None
        self.MessageTypeName = None
        self.PowerCycleCreated = None
        self.InstanceName = None
        self.MessageSubTypeName = None
        self.ChecksumOK = None
        self.MessageSource = None
        self.SICardNumber = None
        self.SportIdentHour = None
        self.SportIdentMinute = None
        self.SportIdentSecond = None
        self.MessageID = None
        self.AckRequested = None
        self.SIStationNumber = None

        self.SICardNumber2 = None
        self.SportIdentHour2 = None
        self.SportIdentMinute2 = None
        self.SportIdentSecond2 = None
        self.SIStationNumber2 = None

        self.RepeaterRequested = None
        self.NoOfTimesSeen = None
        self.NoOfTimesAckSeen = None
        self.Acked = False
        self.AckedTime = None
        self.MessageBoxId = None
        self.RSSIValue = None
        self.AckRSSIValue = None
        self.AckLinkQuality = None
        self.AddedToMessageBoxTime = None
        self.LastSeenTime = None
        self.CreatedDate = None


class RepeaterMessageBoxArchiveData(object):
    columns = [("OrigId", int), ("MessageData", bytes), ("MessageTypeName", str), ("PowerCycleCreated", int),
               ("InstanceName", str), ("MessageSubTypeName", str), ("ChecksumOK", bool),
               ("MessageSource", str), ("SICardNumber", int), ("SportIdentHour", int),
               ("SportIdentMinute", int), ("SportIdentSecond", int), ("MessageID", bytes),
               ("AckRequested", bool), ("SIStationNumber", int),
               ("SICardNumber2", int), ("SportIdentHour2", int),
               ("SportIdentMinute2", int), ("SportIdentSecond2", int), ("SIStationNumber2", int),
               ("RepeaterRequested", bool), ("NoOfTimesSeen", int), ("NoOfTimesAckSeen", int),
               ("Acked", bool), ("AckedTime", datetime), ("MessageBoxId", int), ("RSSIValue", int), 
               ("AckRSSIValue", int), ("AckLinkQuality", int), 
               ("AddedToMessageBoxTime", datetime), ("LastSeenTime", datetime), ("OrigCreatedDate", datetime),
               ("CreatedDate", datetime)]

    def __init__(self):
        self.id = None
        self.OrigId = None
        self.MessageData: bytearray | None = None
        self.MessageTypeName = None
        self.PowerCycleCreated = None
        self.InstanceName = None
        self.MessageSubTypeName = None
        self.ChecksumOK = None
        self.MessageSource = None
        self.SICardNumber = None
        self.SportIdentHour = None
        self.SportIdentMinute = None
        self.SportIdentSecond = None
        self.MessageID = None
        self.AckRequested = None
        self.SIStationNumber = None

        self.SICardNumber2 = None
        self.SportIdentHour2 = None
        self.SportIdentMinute2 = None
        self.SportIdentSecond2 = None
        self.SIStationNumber2 = None

        self.RepeaterRequested = None
        self.NoOfTimesSeen = None
        self.NoOfTimesAckSeen = None
        self.Acked = False
        self.AckedTime = None
        self.MessageBoxId = None
        self.RSSIValue = None
        self.AckRSSIValue = None
        self.AckLinkQuality = None
        self.AddedToMessageBoxTime = None
        self.LastSeenTime = None
        self.OrigCreatedDate = None
        self.CreatedDate = None


class SubscriberData(object):
    columns = [("TypeName", str), ("InstanceName", str)]

    def __init__(self, TypeName=None, InstanceName=None):
        self.id = None
        self.TypeName = TypeName
        self.InstanceName = InstanceName


class MessageTypeData(object):
    columns = [("Name", str), ("MessageSubTypeName", str)]

    def __init__(self, Name=None, MessageSubTypeName=None):
        self.id = None
        self.Name = Name
        self.MessageSubTypeName = MessageSubTypeName


class TransformData(object):
    columns = [("Name", str), ("InputMessageTypeId", int), ("OutputMessageTypeId", int), ("Enabled", bool)]

    def __init__(self, Name=None, InputMessageTypeId=None, OutputMessageTypeId=None, Enabled=True):
        self.id = None
        self.Name = Name
        self.InputMessageTypeId = InputMessageTypeId
        self.OutputMessageTypeId = OutputMessageTypeId
        self.Enabled = Enabled


class SubscriptionData(object):
    columns = [("DeleteAfterSent", bool), ("Enabled", bool),
               ("SubscriberId", int), ("TransformId", int),
               ("BatchSize", int), ("MaxTries", int)]

    def __init__(self, DeleteAfterSent=None, Enabled=None,
                 SubscriberId=None, TransformId=None, BatchSize=1,
                 MaxTries=None):
        self.id = None
        self.DeleteAfterSent = DeleteAfterSent
        self.Enabled = Enabled
        self.SubscriberId = SubscriberId
        self.TransformId = TransformId
        self.BatchSize = BatchSize
        self.MaxTries = MaxTries


class SubscriptionViewData(object):
    columns = [("DeleteAfterSent", bool), ("Enabled", bool),
               ("SubscriberId", int), ("TransformId", int),
               ("TransformName", str), ("SubscriberTypeName", str)]

    def __init__(self):
        self.id = None
        self.DeleteAfterSent = None
        self.Enabled = None
        self.SubscriberId = None
        self.TransformId = None
        self.TransformName = None
        self.SubscriberTypeName = None


class MessageSubscriptionData(object):
    columns = [("MessageID", bytes), ("AckReceivedFromReceiver", bool),
               ("SentDate", datetime), ("SendFailedDate", datetime),
               ("FindAdapterTryDate", datetime), ("FindAdapterTries", int),
               ("NoOfSendTries", int), ("AckReceivedDate", datetime),
               ("Delay", int),
               ("RetryDelay", int),
               ("FindAdapterRetryDelay", int),
               ("MessageBoxId", int),
               ("SubscriptionId", int), ("FetchedForSending", datetime)]

    def __init__(self, MessageID=None, AckReceivedFromReceiver: bool = False, SentDate=None, SendFailedDate=None,
                 FindAdapterTryDate=None, FindAdapterTries=0, AckReceivedDate=None,
                 NoOfSendTries=0,
                 Delay=0,
                 RetryDelay=0,
                 FindAdapterRetryDelay=0,
                 MessageBoxId=None, SubscriptionId=None, FetchedForSending=None):
        self.id = None
        self.MessageID = MessageID
        self.AckReceivedFromReceiver = AckReceivedFromReceiver
        self.SentDate = SentDate
        self.SendFailedDate = SendFailedDate
        self.NoOfSendTries = NoOfSendTries
        self.FindAdapterTryDate = FindAdapterTryDate
        self.FindAdapterTries = FindAdapterTries
        self.AckReceivedDate = AckReceivedDate
        self.Delay = Delay
        self.RetryDelay = RetryDelay
        self.FindAdapterRetryDelay = FindAdapterRetryDelay
        self.MessageBoxId = MessageBoxId
        self.SubscriptionId = SubscriptionId
        self.FetchedForSending = FetchedForSending


class MessageSubscriptionArchiveData(object):
    columns = [("OrigId", int), ("MessageID", bytes), ("AckReceivedFromReceiver", bool),
               ("SentDate", datetime), ("SendFailedDate", datetime),
               ("FindAdapterTryDate", datetime), ("FindAdapterTries", int),
               ("NoOfSendTries", int), ("AckReceivedDate", datetime),
               ("Delay", int),
               ("RetryDelay", int),
               ("FindAdapterRetryDelay", int),
               ("MessageBoxId", int),
               ("SubscriptionId", int),
               ("AckRSSIValue", int),
               ("AckLinkQuality", int),
               ("SubscriberTypeName", str),
               ("TransformName", str),]

    def __init__(self):
        self.id = None
        self.MessageID = None
        self.AckReceivedFromReceiver: bool | None = None
        self.SentDate = None
        self.SendFailedDate = None
        self.NoOfSendTries = 0
        self.FindAdapterTryDate = None
        self.FindAdapterTries = 0
        self.AckReceivedDate = None
        self.Delay = 0
        self.RetryDelay = 0
        self.FindAdapterRetryDelay = 0
        self.MessageBoxId = None
        self.SubscriptionId = None
        self.AckRSSIValue = 0
        self.AckLinkQuality = 0
        self.SubscriberTypeName = None
        self.TransformName = None


class MessageSubscriptionView(object):
    columns = [("MessageID", bytes),  ("AckReceivedFromReceiver", bool),
               ("SentDate", datetime), ("SendFailedDate", datetime),
               ("FindAdapterTryDate", datetime), ("FindAdapterTries", int),
               ("NoOfSendTries", int), ("AckReceivedDate", datetime),
               ("Delay", int),
               ("RetryDelay", int),
               ("FindAdapterRetryDelay", int),
               ("MessageBoxId", int), ("SubscriptionId", int), ("BatchSize", int),
               ("FetchedForSending", datetime),
               ("DeleteAfterSent", bool), ("Enabled", bool), ("SubscriberId", int),
               ("SubscriberTypeName", str), ("SubscriberInstanceName", str),
               ("TransformName", str), ("MessageData", bytearray),
               ("CreatedDate", datetime), ("MaxTries", int)
               ]

    def __init__(self):
        self.id = None
        self.MessageID = None
        self.AckReceivedFromReceiver = None
        self.SentDate = None
        self.SendFailedDate = None
        self.FindAdapterTryDate = None
        self.FindAdapterTries = None
        self.NoOfSendTries = None
        self.AckReceivedDate = None
        self.Delay = 0
        self.RetryDelay = 0
        self.FindAdapterRetryDelay = 0
        self.MessageBoxId = None
        self.SubscriptionId = None
        self.BatchSize = None
        self.FetchedForSending = None
        self.DeleteAfterSent = None
        self.Enabled = None
        self.SubscriberId = None
        self.SubscriberTypeName = None
        self.SubscriberInstanceName = None
        self.TransformName = None
        self.MessageData: bytearray | None = None
        self.CreatedDate = None
        self.MaxTries = None


class SubscriberView(object):
    columns = [("TypeName", str), ("InstanceName", str), ("Enabled", bool), ("MessageInName", str),
               ("MessageOutName", str), ("TransformEnabled", bool), ("TransformName", str)]

    def __init__(self):
        self.id = None
        self.TypeName = None
        self.InstanceName = None
        self.Enabled = False
        self.MessageInName = None
        self.MessageOutName = None
        self.TransformEnabled = False
        self.TransformName = False


class InputAdapterInstances(object):
    columns = [("TypeName", str), ("InstanceName", str), ("ToBeDeleted", bool)]

    def __init__(self):
        self.id = None
        self.TypeName = None
        self.InstanceName = None
        self.ToBeDeleted = False


class BlenoPunchData(object):
    columns = [("StationNumber", int), ("SICardNumber", int), ("TwentyFourHour", int), ("TwelveHourTimer", int), ("SubSecond", int)]

    def __init__(self):
        self.id = None
        self.StationNumber = None
        self.SICardNumber = None
        self.TwentyFourHour = None
        self.TwelveHourTimer = None
        self.SubSecond = None


class TestPunchData(object):
    columns = [("BatchGuid", str), ("MessageBoxId", int), ("TwentyFourHour", int), ("TwelveHourTimer", int),
               ("SubSecond", int), ("SICardNumber", int), ("AddedToMessageBox", bool), ("Fetched", bool)]

    def __init__(self):
        self.id = None
        self.BatchGuid = None
        self.MessageBoxId = None
        self.TwentyFourHour = 1
        self.TwelveHourTimer = 0
        self.SubSecond = 0
        self.SICardNumber = 0
        self.AddedToMessageBox = 0
        self.Fetched = 0


class TestPunchView(object):
    columns = [("BatchGuid", str), ("MessageBoxId", int), ("TwentyFourHour", int), ("TwelveHourTimer", int),
               ("SubSecond", int), ("SICardNumber", str), ("Fetched", bool), ("NoOfSendTries", int), ("Status", str),
               ("AckRSSIValue", int), ("AckLinkQuality", int), ("MaxTries", int), ("TestPunchId", int|None)]

    def __init__(self):
        self.id = None
        self.BatchGuid = None
        self.MessageBoxId = None
        self.TwentyFourHour = 1
        self.TwelveHourTimer = 0
        self.SubSecond = 0
        self.SICardNumber = ''
        self.Fetched = 0
        self.NoOfSendTries = 0
        self.MaxTries = 0
        self.TestPunchId = None
        self.Status = None
        self.Type: str | None = None
        self.AckRSSIValue = 0
        self.AckLinkQuality = 0
        self.TypeName: str | None = None


class MessageStatsData(object):
    columns = [("AdapterInstanceName", str), ("MessageSubTypeName", str), ("Status", str),
               ("NoOfMessages", int), ("MessageID", str), ("SICardNumber", int),
               ("StationNumber", int), ("PunchTime", int), ("PunchNumber", int),
               ("Uploaded", bool), ("FetchedForUpload", datetime),
               ("CreatedDate", datetime)]

    def __init__(self):
        self.id = None
        self.AdapterInstanceName = None
        self.MessageSubTypeName = None
        self.Status = None
        self.NoOfMessages = None
        self.MessageID = None
        self.SICardNumber = None
        self.StationNumber = None
        self.PunchTime = None
        self.PunchNumber = None
        self.Uploaded = False
        self.FetchedForUpload = None
        self.CreatedDate = None


class ReceivedLoraMessageData(object):
    columns = [("MessageSubTypeName", str), ("CreatedDate", datetime)]

    def __init__(self, MessageSubTypeName=None):
        self.id = None
        self.MessageSubTypeName = MessageSubTypeName
        self.CreatedDate = None


class BluetoothSerialPortData(object):
    columns = [("DeviceBTAddress", str),  ("Name", str), ("Status", str)]

    def __init__(self):
        self.id = None
        self.DeviceBTAddress = None
        self.Name = "N/A"
        self.Status = "NotConnected"


#class ReDCosDecodeData(object):
#    columns = [("OrigMessageData", bytearray),  ("SinglePunchOrDoublePunch", str), ("TimeAdded", datetime)]

#    def __init__(self):
#        self.id = None
#        self.OrigMessageData = None
#        self.SingleOrDoublePunch = "SinglePunch"
#        self.TimeAdded = None


#class ReDCosMessageAlternativesData(object):
#    columns = [("MessageData", bytearray),  ("ReDCosDecodeID", int)]

#    def __init__(self):
#        self.id = None
#        self.MessageData: bytearray | None = None
#        self.ReDCosDecodeID = None
#        self.TimeAdded = None


#class ReDCosErasureCombinationsData(object):
#    columns = [("ErasureCombination", str),  ("ReDCosDecodeID", int)]

#    def __init__(self):
#        self.id = None
#        self.ErasureCombination = None
#        self.ReDCosDecodeID = None


class SIMessage(object):
    # 0x02 is used for STX
    # 0x03 is used for ETX
    Status = 0x04  # own/custom message type
    SIPunch = 0xD3

    def __init__(self):
        self.MessageData = bytearray()

    def AddHeader(self, msgType: int) -> None:
        if len(self.MessageData) == 0:
            self.MessageData.append(0x02)
            self.MessageData.append(msgType)
            self.MessageData.append(255)  # set max length temporarily

    @staticmethod
    def GetHeaderSize() -> int:
        return 3

    @staticmethod
    def GetFooterSize() -> int:
        return 3

    def GetMessageType(self):
        if len(self.MessageData) >= 2:
            return self.MessageData[1]
        return None

    def GetIsChecksumOK(self):
        if self.IsFilled():
            crcInMessage1 = self.MessageData[-3]
            crcInMessage2 = self.MessageData[-2]
            partToCalculateCRSOn = self.MessageData[1:-3]
            calculatedCrc = Utils.CalculateCRC(partToCalculateCRSOn)
            isOK = (crcInMessage1 == calculatedCrc[0] and crcInMessage2 == calculatedCrc[1])
            return isOK
        return False

    def UpdateChecksum(self):
        if self.IsFilled():
            partToCalculateCRSOn = self.MessageData[1:-3]
            crc = Utils.CalculateCRC(partToCalculateCRSOn)
            self.MessageData[-3] = crc[0]
            self.MessageData[-2] = crc[1]
            return True
        return False

    def UpdateLength(self):
        self.MessageData[2] = len(self.MessageData) - self.GetHeaderSize() - self.GetFooterSize()

    def IsFilled(self):
        if len(self.MessageData) >= 3:
            if len(self.MessageData) == self.MessageData[2] + self.GetHeaderSize() + self.GetFooterSize():
                return True
        return False

    def GetByteArray(self):
        return self.MessageData

    def AddByte(self, newByte):
        if self.IsFilled():
            logging.error("Error, trying to fill SIMessageData with bytes, but it is already full")
        else:
            self.MessageData.append(newByte)

    def AddPayload(self, payloadArray):
        self.MessageData.extend(payloadArray)

    def AddFooter(self):
        self.MessageData.append(0x00)  # crc1
        self.MessageData.append(0x00)  # crc2
        self.MessageData.append(0x03)  # ETX
        self.UpdateLength()
        self.UpdateChecksum()

    def GetStationNumber(self):
        return Utils.DecodeStationNumber(self.MessageData[3:5])

    def GetSICardNumber(self):
        return Utils.DecodeCardNr(self.MessageData[5:9])

    def GetTwentyFourHour(self):
        return self.MessageData[9] & 0x01

    def GetTwelveHourTimer(self):
        return self.MessageData[10:12]

    def GetSubSecondAsTenthOfSeconds(self):
        return int(self.MessageData[12] // 25.6)

    def GetSubSecondAsMilliSeconds(self):
        return int(self.MessageData[12] * 1000 / 256)

    def GetTimeAsTenthOfSeconds(self):
        time = ((self.GetTwelveHourTimer()[0] << 8) + self.GetTwelveHourTimer()[1]) * 10 + self.GetSubSecondAsTenthOfSeconds()
        if self.GetTwentyFourHour() == 1:
            time += 36000 * 12
        return time

    def GetTimeAsHundredthsOfSeconds(self):
        time = ((self.GetTwelveHourTimer()[0] << 8) + self.GetTwelveHourTimer()[1]) * 100 + self.GetSubSecondAsMilliSeconds() // 10
        if self.GetTwentyFourHour() == 1:
            time += 360000 * 12
        return time

    def GetHour(self):
        return int(self.GetTimeAsTenthOfSeconds() // 36000)

    def GetMinute(self):
        tenthOfSecs = self.GetTimeAsTenthOfSeconds()
        numberOfMinutesInTenthOfSecs = (tenthOfSecs - self.GetHour()*36000)
        return numberOfMinutesInTenthOfSecs // 600

    def GetSeconds(self):
        tenthOfSecs = self.GetTimeAsTenthOfSeconds()
        numberOfSecondsInTenthOfSecs = (tenthOfSecs - self.GetHour() * 36000 - self.GetMinute()*600)
        return numberOfSecondsInTenthOfSecs // 10

    def GetBackupMemoryAddressAsInt(self):
        addr = self.MessageData[13] << 16 | self.MessageData[14] << 8 | self.MessageData[15]
        return addr


class SRRMessage(object):
    SRRBoardPunch: int = 0xB6
    AirPlusPunch: int = 0xB1
    AirPlusPunchOneOfMultiple: int = 0xB7

    MessageTypeLengths = {SRRBoardPunch: 34, AirPlusPunch: 29, AirPlusPunchOneOfMultiple: 31}

    def __init__(self):
        self.MessageData: bytearray = bytearray()

    def AddHeader(self, msgType: int, sourceAddress: bytearray, destinationAddress: bytearray, messageSequenceNumber: int, punchSequenceNumber: int) -> None:
        if len(self.MessageData) == 0:
            length: int = SRRMessage.MessageTypeLengths[SRRMessage.AirPlusPunchOneOfMultiple]
            self.MessageData.append(length)
            self.MessageData.extend(destinationAddress)
            self.MessageData.extend(sourceAddress)
            self.MessageData.append(0x3F)  # possibly PORT
            self.MessageData.append(0x03)  # possibly DEVICE INFO
            self.MessageData.append(messageSequenceNumber)
            self.MessageData.append(punchSequenceNumber)
            self.MessageData.append(0x62)
            self.MessageData.append(0x6A)
            self.MessageData.append(msgType)

    @staticmethod
    def GetHeaderSize() -> int:
        return 0x10

    def GetMessageType(self) -> int | None:
        if len(self.MessageData) >= 0x10:
            return self.MessageData[0x0F]
        return None

    def GetIsChecksumOK(self) -> bool:
        if self.IsFilled():
            crcOkAndLinkQuality = self.MessageData[-2]
            isOK = (crcOkAndLinkQuality & 0x80) > 0
            return isOK
        return False

    def GetLinkQuality(self) -> int:
        if self.IsFilled():
            return self.MessageData[-2] & 0x7F
        return 0

    def GetRSSI(self) -> int:
        if self.IsFilled():
            return self.MessageData[-3]
        return 0

    def GetChannel(self) -> int:
        # REDCHANNEL 146
        # BLUECHANNEL 186
        if self.IsFilled():
            return self.MessageData[-1]
        return 0

    def IsFilled(self) -> bool:
        if len(self.MessageData) >= 1:
            lengthByteAndCRCAndRSSIAndChannel: int = 4
            if len(self.MessageData) == self.MessageData[0] + lengthByteAndCRCAndRSSIAndChannel:
                return True
        return False

    def GetByteArray(self) -> bytearray:
        return self.MessageData

    def AddByte(self, newByte: int) -> None:
        if self.IsFilled():
            logging.error("Error, trying to fill SRRMessage with bytes, but it is already full")
        else:
            self.MessageData.append(newByte)

    def AddPayload(self, payloadArray) -> None:
        self.MessageData.extend(payloadArray)

    def GetStationNumber(self) -> int:
        raise NotImplementedError()

    def GetSICardNumber(self) -> int:
        raise NotImplementedError()

    def GetTwentyFourHour(self) -> int:
        raise NotImplementedError()

    def GetTwelveHourTimer(self) -> bytearray:
        raise NotImplementedError()

    def GetSubSecondAsTenthOfSeconds(self) -> int:
        raise NotImplementedError()

    def GetTimeAsTenthOfSeconds(self) -> int:
        time = ((self.GetTwelveHourTimer()[0] << 8) + self.GetTwelveHourTimer()[1]) * 10 + self.GetSubSecondAsTenthOfSeconds()
        if self.GetTwentyFourHour() == 1:
            time += 36000 * 12
        return time

    def GetBackupMemoryAddressAsInt(self) -> int:
        raise NotImplementedError()

    def GetHour(self) -> int:
        return int(self.GetTimeAsTenthOfSeconds() // 36000)

    def GetMinute(self) -> int:
        tenthOfSecs = self.GetTimeAsTenthOfSeconds()
        numberOfMinutesInTenthOfSecs = (tenthOfSecs - self.GetHour()*36000)
        return numberOfMinutesInTenthOfSecs // 600

    def GetSeconds(self) -> int:
        tenthOfSecs = self.GetTimeAsTenthOfSeconds()
        numberOfSecondsInTenthOfSecs = (tenthOfSecs - self.GetHour() * 36000 - self.GetMinute()*600)
        return numberOfSecondsInTenthOfSecs // 10

    def GetSIMessage(self) -> SIMessage:
        raise NotImplementedError

    @staticmethod
    def GetSIMsg(srrPayloadData: bytearray) -> SIMessage:
        siMsg: SIMessage | None = None
        headerSize: int = SRRMessage.GetHeaderSize()

        if srrPayloadData[0] >= headerSize:
            srrMessage = SRRMessage()
            srrMessage.AddPayload(srrPayloadData[0:headerSize])
            messageType: int = srrMessage.GetMessageType()
            if messageType == SRRMessage.SRRBoardPunch:
                srrBoardPunch = SRRBoardPunch()
                srrBoardPunch.AddPayload(srrPayloadData)
                siMsg = srrBoardPunch.GetSIMessage()
            elif messageType == SRRMessage.AirPlusPunch:
                airPlusPunch = AirPlusPunch()
                airPlusPunch.AddPayload(srrPayloadData)
                siMsg = airPlusPunch.GetSIMessage()
            elif messageType == SRRMessage.AirPlusPunchOneOfMultiple:
                airPlusPunchOneOfMultiple = AirPlusPunchOneOfMultiple()
                airPlusPunchOneOfMultiple.AddPayload(srrPayloadData)
                siMsg = airPlusPunchOneOfMultiple.GetSIMessage()

        return siMsg


class SRRBoardPunch(SRRMessage):

    def GetStationNumber(self) -> int:
        return Utils.DecodeStationNumber(self.MessageData[18:20])

    def GetSICardNumber(self) -> int:
        return Utils.DecodeCardNr(self.MessageData[20:24])

    def GetTwentyFourHour(self) -> int:
        return self.MessageData[24] & 0x01

    def GetTwelveHourTimer(self) -> bytearray:
        return self.MessageData[25:27]

    def GetSubSecondAsTenthOfSeconds(self) -> int:
        return int(self.MessageData[27] // 25.6)

    def GetBackupMemoryAddressAsInt(self) -> int:
        addr = self.MessageData[13] << 16 | self.MessageData[14] << 8 | self.MessageData[15]
        return addr

    def GetSIMessage(self) -> SIMessage:
        siMsg = SIMessage()
        siMsg.AddHeader(SIMessage.SIPunch)
        siMsg.AddPayload(self.MessageData[18:31])
        siMsg.AddFooter()
        return siMsg


class AirPlusPunch(SRRMessage):
    def GetStationNumber(self) -> int:
        return ((self.MessageData[21] & 0xC0) >> 6) + self.MessageData[22]

    def GetSICardNumber(self) -> int:
        siCardNoBytes: bytearray = self.MessageData[16:20]
        siCardNoBytes[0] = 0x00  # Byte 0 card series, which is not part of the cardno
        return Utils.DecodeCardNr(siCardNoBytes)

    def GetTwentyFourHour(self) -> int:
        return self.MessageData[21] & 0x01

    def GetTwelveHourTimer(self) -> bytearray:
        return self.MessageData[23:25]

    def GetSubSecondAsTenthOfSeconds(self) -> int:
        return int(self.MessageData[25] // 25.6)

    def GetBackupMemoryAddressAsInt(self) -> int:
        return 0

    def GetSIMessage(self) -> SIMessage:
        siMsg = SIMessage()
        siMsg.AddHeader(SIMessage.SIPunch)
        stationNumber: int = self.GetStationNumber()
        siMsg.AddByte((stationNumber & 0xFF00) >> 8)
        siMsg.AddByte((stationNumber & 0x00FF))
        siMsg.AddPayload(self.MessageData[16:20])   # SI card no
        siMsg.AddByte(self.MessageData[21] & 0x3F)  # Weekday, AM/PM
        siMsg.AddPayload(self.MessageData[23:26])  # TH, TL, TSS
        siMsg.AddByte(0)                            # mem2
        siMsg.AddByte(0)                            # mem1
        siMsg.AddByte(0)                            # mem0
        siMsg.AddFooter()
        return siMsg


class AirPlusPunchOneOfMultiple(AirPlusPunch):
    def GetPunchNumberOnSIAC(self) -> int:
        return self.MessageData[26]

    def GetNoOfPunchesOnSIAC(self) -> int:
        return self.MessageData[27]


class MessageSubscriptionBatchItem(object):
    def __init__(self):
        self.id = None
        self.NoOfSendTries = None
        self.MessageData = None


class MessageSubscriptionBatch(object):
    def __init__(self):
        self.AckReceivedFromReceiver = None
        self.DeleteAfterSent = None
        self.SubscriberTypeName = None
        self.SubscriberInstanceName = None
        self.TransformName = None
        self.FindAdapterTries = None
        self.MessageSubscriptionBatchItems = []


class Sequences(object):
    columns = [("Name", str), ("Value", int)]

    def __init__(self):
        self.id = None
        self.Name = None
        self.Value = None
