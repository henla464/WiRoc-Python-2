import json
import traceback
from loraradio.LoraRadioDRF1268DS_RS import LoraRadioDRF1268DS_RS
from loraradio.LoraRadioRAK3172 import LoraRadioRAK3172
from loraradio.ReturnStatus import ReturnStatus
from settings.settings import SettingsClass
from datamodel.db_helper import DatabaseHelper
from datamodel.MessageHelper import MessageHelper
import time
import logging
from loraradio.LoraRadioMessageRS import LoraRadioMessageRS
from loraradio.LoraRadioMessageCreator import LoraRadioMessageCreator
from utils.utils import Utils
from chipGPIO.hardwareAbstraction import HardwareAbstraction
from BackgroundTasks import BackgroundTasks


class ReceiveLoraAdapter(object):
    Instances = []
    WiRocLogger = logging.getLogger('WiRoc.Input')

    @staticmethod
    def CreateInstances(hardwareAbstraction: HardwareAbstraction) -> bool:
        # check the number of lora radios and return an instance for each

        serialPorts: list[str] = []
        # when lora radio is disabled we shouldn't poll lora radio, it still returns data, but sending ryp doesn't work
        enabled: bool = SettingsClass.GetLoraEnabled()
        if enabled:
            serialPorts = ['/dev/ttyS1']

        newInstancesFoundOrRemoved = False
        highestInstanceNumber = 0
        newInstances = []
        for serialDev in serialPorts:
            alreadyCreated = False
            for instance in ReceiveLoraAdapter.Instances:
                if instance.GetSerialDevicePath() == serialDev:
                    alreadyCreated = True
                    newInstances.append(instance)
                    if instance.GetInstanceNumber() > highestInstanceNumber:
                        highestInstanceNumber = instance.GetInstanceNumber()

            if not alreadyCreated:
                newInstancesFoundOrRemoved = True
                highestInstanceNumber = highestInstanceNumber + 1
                newInstances.append(
                    ReceiveLoraAdapter(highestInstanceNumber, serialDev, hardwareAbstraction))

        if len(newInstances) != len(ReceiveLoraAdapter.Instances):
            newInstancesFoundOrRemoved = True

        if newInstancesFoundOrRemoved:
            ReceiveLoraAdapter.Instances = newInstances
            return True
        else:
            return False

    @staticmethod
    def GetTypeName() -> str:
        return "LORA"

    def __init__(self, instanceNumber: int, portName: str, hardwareAbstraction: HardwareAbstraction):
        self.instanceNumber = instanceNumber
        self.portName = portName
        if hardwareAbstraction.Instance.wirocHWVersionNumber <= 7:
            self.loraRadio: LoraRadioDRF1268DS_RS = LoraRadioDRF1268DS_RS.GetInstance(portName, hardwareAbstraction)
        else:
            self.loraRadio: LoraRadioRAK3172 = LoraRadioRAK3172.GetInstance(portName, hardwareAbstraction)
        self.hardwareAbstraction = hardwareAbstraction
        self.lastMeshStatePollTime = 0.0
        self.lastMeshSnapshotTime = 0.0
        self.lastStoredTopology = None
        self.lastMeshTriggerCheckTime = 0.0

    def GetInstanceNumber(self) -> int:
        return self.instanceNumber

    def GetInstanceName(self) -> str:
        return "reclora" + str(self.instanceNumber)

    def GetSerialDevicePath(self) -> str:
        return self.portName

    def GetIsEnabled(self) -> bool:
        return self.loraRadio.GetIsEnabled()

    def GetIsInitialized(self) -> bool:
        enabled: bool = SettingsClass.GetLoraEnabled()
        channel = SettingsClass.GetChannel()
        loraRange = SettingsClass.GetLoraRange()
        loraPower = SettingsClass.GetLoraPower()
        codeRate = SettingsClass.GetCodeRate()
        rxGain = SettingsClass.GetRxGainEnabled()
        drf1268dsCompatModeEnabled = SettingsClass.GetDRF1268DSCompatModeEnabled()
        sendAck = SettingsClass.IsReceiverRole()  # only used by the RAK3172 driver
        meshEnabled = SettingsClass.GetMeshEnabled()
        return self.loraRadio.GetIsInitialized(channel, loraRange, loraPower, codeRate, rxGain, drf1268dsCompatModeEnabled, sendAck, enabled,
                                                meshEnabled, SettingsClass.GetMeshRoot() if meshEnabled else False,
                                                SettingsClass.GetMeshDeviceID(), SettingsClass.GetMeshStandbyRoot() if meshEnabled else False)

    def ShouldBeInitialized(self) -> bool:
        enabled: bool = SettingsClass.GetLoraEnabled()
        channel: str = SettingsClass.GetChannel()
        loraRange: str = SettingsClass.GetLoraRange()
        loraPower: int = SettingsClass.GetLoraPower()
        codeRate: int = SettingsClass.GetCodeRate()
        rxGain: bool = SettingsClass.GetRxGainEnabled()
        drf1268dsCompatModeEnabled = SettingsClass.GetDRF1268DSCompatModeEnabled()
        sendAck = SettingsClass.IsReceiverRole()  # only used by the RAK3172 driver
        meshEnabled = SettingsClass.GetMeshEnabled()
        return not self.loraRadio.GetIsInitialized(channel, loraRange, loraPower, codeRate, rxGain, drf1268dsCompatModeEnabled, sendAck, enabled,
                                                    meshEnabled, SettingsClass.GetMeshRoot() if meshEnabled else False,
                                                    SettingsClass.GetMeshDeviceID(), SettingsClass.GetMeshStandbyRoot() if meshEnabled else False)

    def Init(self) -> bool:
        enabled: bool = SettingsClass.GetLoraEnabled()
        channel: str = SettingsClass.GetChannel()
        loraRange: str = SettingsClass.GetLoraRange()
        loraPower: int = SettingsClass.GetLoraPower()
        codeRate: int = SettingsClass.GetCodeRate()
        rxGain: bool = SettingsClass.GetRxGainEnabled()
        drf1268dsCompatModeEnabled = SettingsClass.GetDRF1268DSCompatModeEnabled()
        sendAck = SettingsClass.IsReceiverRole()  # only used by the RAK3172 driver
        meshEnabled = SettingsClass.GetMeshEnabled()
        meshRoot = SettingsClass.GetMeshRoot() if meshEnabled else False
        meshStandbyRoot = SettingsClass.GetMeshStandbyRoot() if meshEnabled else False
        meshDeviceID = SettingsClass.GetMeshDeviceID()
        if self.loraRadio.GetIsInitialized(channel, loraRange, loraPower, codeRate, rxGain, drf1268dsCompatModeEnabled, sendAck, enabled,
                                           meshEnabled, meshRoot, meshDeviceID, meshStandbyRoot):
            return True
        return self.loraRadio.Init(channel, loraRange, loraPower, codeRate, rxGain, drf1268dsCompatModeEnabled, sendAck, enabled,
                                   meshEnabled, meshRoot, meshDeviceID, meshStandbyRoot)

    def UpdateInfrequently(self):
        return True

    def TrySendData(self, messageData):
        # In mesh a root's app ack has to be a downlink to the node that sent the message
        destAddr = self.loraRadio.GetLastReceivedSrcAddr() if SettingsClass.GetMeshEnabled() else 0
        startTrySendTime = time.monotonic()
        dataSentStatus: ReturnStatus = ReturnStatus.NOREPLY
        if self.loraRadio.IsReadyToSend():
            dataSentStatus = self.loraRadio.SendData(messageData, destAddr)
            ReceiveLoraAdapter.WiRocLogger.debug(
                "ReceiveLoraAdapter::TrySendData() MessageData: " + Utils.GetDataInHex(messageData, logging.DEBUG))
        # DRF1268DS modules can get stuck and not recieve messages. I think it gets stuck in TX mode.
        # This has happened when sending ack and getting "busy" response. There should not have been any channel activity
        # when it happened so probably some other condition caused the busy response. Maybe we send ack to early, it seemed a
        # delay solve it also. Just resending gets it unstuck.
        while dataSentStatus not in (ReturnStatus.SENT, ReturnStatus.NOT_JOINED):
            time.sleep(0.01)
            if self.loraRadio.IsReadyToSend():
                dataSentStatus = self.loraRadio.SendData(messageData, destAddr)
            if time.monotonic() - startTrySendTime > (SettingsClass.GetRetryDelay(1) / 2000000):
                # Wait half of a first retrydelay (GetRetryDelay returns in microseconds)
                ReceiveLoraAdapter.WiRocLogger.error("ReceiveLoraAdapter::TrySendData() Wasn't able to send ack (busy response)")
                return False
        if dataSentStatus == ReturnStatus.NOT_JOINED:
            # no mesh address right now, an app ack cannot be delivered at all
            ReceiveLoraAdapter.WiRocLogger.error("ReceiveLoraAdapter::TrySendData() Wasn't able to send ack (no network joined)")
            return False
        return True

    def UpdateMeshPromotedState(self, receivedMessage: bool):
        # A standby root is silent until the firmware promotes it, then it has to send the app acks
        if not SettingsClass.GetMeshStandbyRoot():
            SettingsClass.SetMeshPromoted(False)
            return
        now = time.monotonic()
        if receivedMessage or now - self.lastMeshStatePollTime < 2.0:
            return
        self.lastMeshStatePollTime = now
        state = self.loraRadio.GetMeshState()
        if state is None:
            return
        promoted = state["isroot"] == 1
        if promoted != SettingsClass.GetMeshPromoted():
            SettingsClass.SetMeshPromoted(promoted)
            ReceiveLoraAdapter.WiRocLogger.info(
                "ReceiveLoraAdapter::UpdateMeshPromotedState() Mesh standby root promoted: " + str(promoted))

    def UpdateMeshSnapshot(self, receivedMessage: bool):
        # Stored in the DB for the background process (a different process without serial access) that
        # uploads it to the public server.
        if not SettingsClass.GetMeshEnabled():
            return
        now = time.monotonic()
        # LORA_IRQ means a host message or a new topology map is available; GetData() drains the
        # message first, so an asserted IRQ with no message means poll now instead of waiting 60 s.
        # The 2 s floor keeps a stuck IRQ from hammering the serial link.
        pollInterval = 2.0 if self.hardwareAbstraction.GetLORAIRQValue() else 60.0
        if receivedMessage or now - self.lastMeshSnapshotTime < pollInterval:
            return
        self.lastMeshSnapshotTime = now
        ReceiveLoraAdapter.WiRocLogger.debug(
            "ReceiveLoraAdapter::UpdateMeshSnapshot() polling mesh state, mode: " + str(SettingsClass.GetLoraMode()))
        state = self.loraRadio.GetMeshState()
        if state is None:
            ReceiveLoraAdapter.WiRocLogger.debug("ReceiveLoraAdapter::UpdateMeshSnapshot() mesh state was None")
            return
        SettingsClass.SetMeshHopCount(state["hops"])
        SettingsClass.SetMeshJoinState(state["state"])
        SettingsClass.SetMeshNeighbours(state["neighbours"])
        SettingsClass.SetMeshParentCost(state["cost"])
        SettingsClass.SetMeshOwnAddr(state["ownaddr"])
        ReceiveLoraAdapter.WiRocLogger.debug("ReceiveLoraAdapter::UpdateMeshSnapshot() polling mesh topology")
        topology = self.loraRadio.GetMeshTopology()
        ReceiveLoraAdapter.WiRocLogger.debug(
            "ReceiveLoraAdapter::UpdateMeshSnapshot() mesh topology: " + str(topology))
        snapshot = {"BTAddress": SettingsClass.GetBTAddress(), "snapshotTime": int(time.time()),
                    "isRoot": state["isroot"] == 1, "meshState": state,
                    "topology": topology}
        SettingsClass.SetSetting('MeshSnapshot', json.dumps(snapshot))
        if topology != self.lastStoredTopology:
            self.lastStoredTopology = topology
            # Have the upload process send it now instead of on its next 40 s tick
            BackgroundTasks.RequestInfrequentHTTPTick()
        ReceiveLoraAdapter.WiRocLogger.debug(
            "ReceiveLoraAdapter::UpdateMeshSnapshot() stored snapshot, isRoot: " + str(state["isroot"] == 1))

    # Settings written by the API process (no serial access there) to ask this process (which
    # owns the serial port) to fire a one-shot mesh trigger command. 0 = none, 1 = local only,
    # 2 = meshwide. Cleared here right after being picked up, win or lose - these are
    # fire-and-forget on the firmware side too, so there is nothing to retry toward.
    MeshTriggerSettingKeys = {
        'MeshBeaconRequested': 'SendMeshBeacon',
        'MeshClaimRequested': 'SendMeshClaim',
        'MeshTopoSendRequested': 'SendMeshTopoSend',
    }

    def CheckMeshTriggerRequests(self):
        if not SettingsClass.IsLoraMeshSupported():
            return
        now = time.monotonic()
        if now - self.lastMeshTriggerCheckTime < 0.5:
            return
        self.lastMeshTriggerCheckTime = now
        for settingKey, methodName in ReceiveLoraAdapter.MeshTriggerSettingKeys.items():
            sett = DatabaseHelper.get_setting_by_key(settingKey)
            if sett is None or sett.Value not in ('1', '2'):
                continue
            meshWide = sett.Value == '2'
            sett.Value = '0'
            DatabaseHelper.save_setting(sett)
            accepted = getattr(self.loraRadio, methodName)(meshWide=meshWide)
            ReceiveLoraAdapter.WiRocLogger.info(
                f"ReceiveLoraAdapter::CheckMeshTriggerRequests() {settingKey} meshWide={meshWide} accepted={accepted}")

    # messageData is a bytearray
    def GetData(self):
        loraMessage = None
        try:
            loraMessage = self.loraRadio.GetRadioData()
        except Exception as ex:
            ReceiveLoraAdapter.WiRocLogger.error(
                "ReceiveLoraAdapter::GetData() Error reading from lora " + traceback.format_exc())
            time.sleep(0.5)
        self.UpdateMeshPromotedState(loraMessage is not None)
        self.UpdateMeshSnapshot(loraMessage is not None)
        self.CheckMeshTriggerRequests()

        if loraMessage is not None:
            receivedData = loraMessage.GetByteArray()
            repeaterRequested = loraMessage.GetRepeater()
            # For testing purposes we can set SimulatedMessageDropPercentageRepeaterNotRequested and/or
            # SimulatedMessageDropPercentageRepeaterRequested to randomly drop a percentage of messages
            if repeaterRequested:
                simulatedMessageDropPercentageRepReq = SettingsClass.GetSimulatedMessageDropPercentageRepeaterRequested()
                if simulatedMessageDropPercentageRepReq > 0 and Utils.GetShouldDropMessage(simulatedMessageDropPercentageRepReq):
                    ReceiveLoraAdapter.WiRocLogger.info("ReceiveLoraAdapter::GetData() simulating dropping message (repeater requested)")
                    return None
            else:
                simulatedMessageDropPercentageRepNotReq = SettingsClass.GetSimulatedMessageDropPercentageRepeaterNotRequested()
                if simulatedMessageDropPercentageRepNotReq > 0 and Utils.GetShouldDropMessage(simulatedMessageDropPercentageRepNotReq):
                    ReceiveLoraAdapter.WiRocLogger.info(
                        "ReceiveLoraAdapter::GetData() simulating dropping message (repeater not requested)")
                    return None
            messageType = loraMessage.GetMessageType()
            messageID = loraMessage.GetHash()
            messageIDToReturn = messageID
            if messageType == LoraRadioMessageRS.MessageTypeLoraAck:
                if repeaterRequested:
                    SettingsClass.SetHasReceivedMessageFromRepeater()
                if SettingsClass.IsSenderRole():
                    messageIDToReturn = loraMessage.GetMessageIDThatIsAcked()
                    self.loraRadio.SetAckReceivedMatchingLastSentMessage(SettingsClass.GetMessageIDOfLastLoraMessageSent() == messageIDToReturn)
            elif messageType == LoraRadioMessageRS.MessageTypeStatus2 or \
                    messageType == LoraRadioMessageRS.MessageTypeSIPunchReDCoS or messageType == LoraRadioMessageRS.MessageTypeSIPunchDoubleReDCoS or \
                    messageType == LoraRadioMessageRS.MessageTypeSIPunchSubSecond or messageType == LoraRadioMessageRS.MessageTypeSIPunchDoubleSubSecond:
                if loraMessage.GetBatteryLow():
                    SettingsClass.SetBatteryIsLowReceived(True)

                if messageType == LoraRadioMessageRS.MessageTypeStatus2:
                    relayPathNo = loraMessage.GetRelayPathNo()
                    SettingsClass.UpdateRelayPathNumber(relayPathNo+1)
                    DatabaseHelper.add_message_stat(self.GetInstanceName(), "Status", "Received", 1)

                ackRequested = loraMessage.GetAckRequested()
                ackAlreadySent = loraMessage.GetAckAlreadySent()
                loraListenOnly = SettingsClass.GetLoraListenOnly()
                # Mesh has no app level repeaters, the root always acks directly so the ack can be sent downlink
                effectiveRepeaterRequested = repeaterRequested and not SettingsClass.GetMeshEnabled()
                ReceiveLoraAdapter.WiRocLogger.debug("ReceiveLoraAdapter::GetData() Lora message received: ackRequested: " +str(ackRequested)+ " ackAlreadySent: " +str(ackAlreadySent)+ " loraListenOnly: " +str(loraListenOnly)+ " WiRocMode: " + SettingsClass.GetLoraMode())
                if ackAlreadySent:
                    ReceiveLoraAdapter.WiRocLogger.debug("ReceiveLoraAdapter::GetData() Lora message received, ack already sent by lora module. WiRocMode: " + SettingsClass.GetLoraMode())
                elif ackRequested and \
                        ((SettingsClass.IsReceiverRole() and not effectiveRepeaterRequested and not loraListenOnly
                          and not SettingsClass.IsMeshPassive())
                         or (SettingsClass.GetLoraMode() == "REPEATER" and effectiveRepeaterRequested)):
                    ReceiveLoraAdapter.WiRocLogger.debug(
                        "ReceiveLoraAdapter::GetData() Lora message received, send ack. WiRocMode: " + SettingsClass.GetLoraMode() + " Repeater requested: " + str(
                            repeaterRequested))
                    ackMsg = LoraRadioMessageCreator.GetAckMessage(messageID)
                    if SettingsClass.IsReceiverRole():
                        ackMsg.SetAckRequested(True)  # indicate this is receiver acking
                    if SettingsClass.GetLoraMode() == "REPEATER":
                        ackMsg.SetRepeater(True)  # indicate this is repeater acking
                    try:
                        self.TrySendData(ackMsg.GetByteArray())
                    except Exception as ex2:
                        ReceiveLoraAdapter.WiRocLogger.error(
                            "ReceiveLoraAdapter::GetData() Error sending ack: " + str(ex2))

                if messageType in (LoraRadioMessageRS.MessageTypeSIPunchReDCoS, LoraRadioMessageRS.MessageTypeSIPunchDoubleReDCoS,
                                   LoraRadioMessageRS.MessageTypeSIPunchSubSecond, LoraRadioMessageRS.MessageTypeSIPunchDoubleSubSecond):
                    try:
                        messageIDHex = messageID.hex() if messageID is not None else None
                        DatabaseHelper.add_punch_stats(self.GetInstanceName(), loraMessage.GetMessageSubType(),
                                                       "Received", messageIDHex,
                                                       MessageHelper.GetPunchList(loraMessage))
                    except Exception as ex:
                        ReceiveLoraAdapter.WiRocLogger.error("ReceiveLoraAdapter::GetData() Error saving statistics: " + str(ex))
            return {"MessageType": loraMessage.GetMessageCategory(), "MessageSource": "Lora", "MessageSubTypeName": loraMessage.GetMessageSubType(),
                    "Data": receivedData, "MessageID": messageIDToReturn, "LoraRadioMessage": loraMessage, "ChecksumOK": True}
        return None

    def AddedToMessageBox(self, mbid):
        return None
