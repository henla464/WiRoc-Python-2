__author__ = 'henla464'

from chipGPIO.hardwareAbstraction import HardwareAbstraction
from datamodel.db_helper import DatabaseHelper
from datamodel.datamodel import SettingData
from datetime import datetime, timedelta
import time
import math
import random
import os
import json
import yaml
import logging
from cachetools import cached, TTLCache
from cachetools.keys import hashkey
from functools import partial
from threading import RLock

from loraradio.LoraMessageTypes import LoraMessageTypes

cache = TTLCache(maxsize=100, ttl=300)  # 300 seconds
cacheForEver = TTLCache(maxsize=100, ttl=30000)  # 30000 seconds (500 min)
cacheUntilChangedByProcess = TTLCache(maxsize=100, ttl=30000)  # 30000 seconds (500 min)
rlock = RLock()

# Local-API path templates (exactly as in their @app.route decorator) that a remotely-relayed
# command must never be allowed to call, no matter what the catalog or caller says. Add/remove
# entries here to change what's blocked for both the reported catalog and dispatch - shared by
# webroutes/api.py (getAvailableCommands) and BackgroundTasks.py (DispatchCommandBackground).
BLOCKED_COMMAND_PATHS = {
    '/api/dropalltables/',  # deletes the entire local database
    '/api/deletepunches/',  # deletes all stored punches
}

# Where the main app's RotatingFileHandler writes (set up in start.py) and how many rotated
# backups it keeps - fixed, not DB-backed. Shared so start.py's logging setup and
# webroutes/api.py's log-reading endpoint can never drift apart on path/backup count.
WIROC_LOG_PATH = '/home/chip/WiRoc-Python-2/WiRoc.log'
WIROC_LOG_BACKUP_COUNT = 5

# Mesh limits from the RAK3172 mesh firmware (mesh.h): uplink/downlink hop limit and the
# per-hop forwarding delay (MESH_TX_FAST_MS + MESH_TX_FAST_JITTER_MS)
MESH_RETRY_MAX_HOPS = 4
MESH_HOP_FORWARD_MS = 40


class SettingsClass(object):
    WiRocLogger = logging.getLogger('WiRoc.Settings')

    timeOfLastMessageAdded = time.monotonic()
    timeOfLastMessageSentToLora = time.monotonic()
    timeOfLastPunchMessageSentToLora = time.monotonic()
    receiveSIAdapterActive = None
    sendSerialAdapterActive = None
    forceReconfigure = False
    connectedComputerIsWiRocDevice = False
    timeConnectedComputerIsWiRocDeviceChanged = None
    siStationNumber = 0
    timeSIStationNumberChanged = None
    hasReceivedMessageFromRepeater = False
    batteryIsLowReceived = False
    deviceId = None
    messageIDOfLastLoraMessageSent: bytearray = None
    SRRMessageAvailable = False
    NewErrorCode = False
    webServerUp = False
    meshPromoted = False  # set from ATC+MESHSTATE, true once a standby root has been promoted
    meshHopCount = 0  # own hop distance to the root, from ATC+MESHSTATE, 0 = unknown
    meshJoinState = 0  # 0 = off/unassigned, 1 = joining, 2 = joined (ATC+MESHSTATE state field)
    meshNeighbours = 0  # number of mesh neighbours, from ATC+MESHSTATE
    meshParentCost = 0  # link cost to the mesh parent, from ATC+MESHSTATE
    meshOwnAddr = 0  # own mesh address (4-bit), from ATC+MESHSTATE, 0 = unassigned
    _lastCachedSettingsVersion = 0

    #####
    # Static/class settings
    #####
    @staticmethod
    def SetHasReceivedMessageFromRepeater():
        SettingsClass.hasReceivedMessageFromRepeater = True

    @staticmethod
    def GetHasReceivedMessageFromRepeater():
        return SettingsClass.hasReceivedMessageFromRepeater

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetStatusAcknowledgementRequested'), lock=rlock)
    def GetStatusAcknowledgementRequested():
        sett = DatabaseHelper.get_setting_by_key('StatusAcknowledgementRequested')
        if sett is None:
            SettingsClass.SetSetting("StatusAcknowledgementRequested", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    def GetMaxTries():
        return 5

    @staticmethod
    def SetTimeOfLastMessageSentToLora():
        SettingsClass.timeOfLastMessageSentToLora = time.monotonic()

    @staticmethod
    def GetTimeOfLastMessageSentToLora():
        return SettingsClass.timeOfLastMessageSentToLora

    @staticmethod
    def SetTimeOfLastPunchMessageSentToLora():
        SettingsClass.timeOfLastPunchMessageSentToLora = time.monotonic()

    @staticmethod
    def GetTimeOfLastPunchMessageSentToLora():
        return SettingsClass.timeOfLastPunchMessageSentToLora


    @staticmethod
    def SetMessageIDOfLastLoraMessageSent(messageID: bytearray):
        SettingsClass.messageIDOfLastLoraMessageSent = messageID

    @staticmethod
    def GetMessageIDOfLastLoraMessageSent() -> bytearray:
        return SettingsClass.messageIDOfLastLoraMessageSent

    @staticmethod
    def SetTimeOfLastMessageAdded():
        SettingsClass.timeOfLastMessageAdded = time.monotonic()

    @staticmethod
    def GetTimeOfLastMessageAdded():
        return SettingsClass.timeOfLastMessageAdded

    @staticmethod
    def SetForceReconfigure(val):
        SettingsClass.forceReconfigure = val

    @staticmethod
    def GetForceReconfigure():
        return SettingsClass.forceReconfigure

    currentTime = time.monotonic()

    @staticmethod
    def GetReconfigureInterval():
        return 10

    @staticmethod
    def SetConnectedComputerIsWiRocDevice():
        SettingsClass.connectedComputerIsWiRocDevice = True
        SettingsClass.timeConnectedComputerIsWiRocDeviceChanged = time.monotonic()

    @staticmethod
    def GetConnectedComputerIsWiRocDevice():
        return SettingsClass.connectedComputerIsWiRocDevice

    @staticmethod
    def Tick():
        if SettingsClass.timeConnectedComputerIsWiRocDeviceChanged is not None and \
                        time.monotonic() > SettingsClass.timeConnectedComputerIsWiRocDeviceChanged + 60:
            SettingsClass.timeConnectedComputerIsWiRocDeviceChanged = None
            SettingsClass.connectedComputerIsWiRocDevice = False

        SettingsClass.InvalidateCachesIfSettingsUpdated()

    @staticmethod
    def InvalidateCachesIfSettingsUpdated():
        """Clear all caches if settings have been updated by webservices.
        Uses a monotonically increasing version counter so that multiple processes
        can independently detect changes without consuming a shared flag."""
        sett = DatabaseHelper.get_setting_by_key('SettingUpdatedVersion')
        if sett is None:
            return
        version = int(sett.Value)
        if version > SettingsClass._lastCachedSettingsVersion:
            SettingsClass.WiRocLogger.info(
                f"SettingsClass::InvalidateCachesIfSettingsUpdated() version {SettingsClass._lastCachedSettingsVersion} -> {version}, clearing caches")
            SettingsClass._lastCachedSettingsVersion = version
            cache.clear()
            cacheForEver.clear()
            cacheUntilChangedByProcess.clear()

    @staticmethod
    def SetSIStationNumber(stationNumber):
        # Is refreshed from receiveSIadapter, if several stations connected then set the
        # highest station number. Set a the lower station number if a higher hasn't been
        # set for a long time.
        if stationNumber >= SettingsClass.siStationNumber or \
                (
                    time.monotonic() > SettingsClass.timeSIStationNumberChanged + 600):
            SettingsClass.timeSIStationNumberChanged = time.monotonic()
            SettingsClass.siStationNumber = stationNumber

    @staticmethod
    def GetSIStationNumber():
        return SettingsClass.siStationNumber

    @staticmethod
    def SetBatteryIsLowReceived(batteryIsLowReceived: bool):
        SettingsClass.batteryIsLowReceived = batteryIsLowReceived

    @staticmethod
    def GetBatteryIsLowReceived() -> bool:
        return SettingsClass.batteryIsLowReceived

    @staticmethod
    def SetNewErrorCode():
        SettingsClass.NewErrorCode = True

    @staticmethod
    def ClearNewErrorCode():
        SettingsClass.NewErrorCode = False

    @staticmethod
    def GetNewErrorCode():
        return SettingsClass.NewErrorCode

    @staticmethod
    def SetWebServerUp(webServerUp: bool) -> None:
        SettingsClass.webServerUp = webServerUp

    @staticmethod
    def GetWebServerUp() -> bool:
        return SettingsClass.webServerUp

    relayPathNo = 0

    @staticmethod
    def UpdateRelayPathNumber(sequenceNo):
        if sequenceNo > SettingsClass.relayPathNo:
            SettingsClass.relayPathNo = sequenceNo

    @staticmethod
    def GetRelayPathNumber():
        return SettingsClass.relayPathNo


    #####
    # Set DB values
    #####
    @staticmethod
    def SetSettingUpdatedByWebService():
        sett = DatabaseHelper.get_setting_by_key('SettingUpdatedVersion')
        if sett is None:
            version = 1
        else:
            version = int(sett.Value) + 1
        SettingsClass.SetSetting("SettingUpdatedVersion", str(version))
        # The process that made the change must see it immediately too; only the main app
        # calls Tick(), so a web-process getter would otherwise stay stale up to the cache TTL.
        SettingsClass._lastCachedSettingsVersion = version
        cache.clear()
        cacheForEver.clear()
        cacheUntilChangedByProcess.clear()

    @staticmethod
    def IncrementPowerCycle():
        sett = DatabaseHelper.get_setting_by_key('PowerCycle')
        if sett is None:
            sett = SettingData()
            sett.Key = 'PowerCycle'
            sett.Value = '0'
        pc = int(sett.Value) + 1
        sett.Value = str(pc)
        DatabaseHelper.save_setting(sett)

    @staticmethod
    def SetReceiveSIAdapterActive(val):
        if val == SettingsClass.receiveSIAdapterActive:
            return None

        if val:
            sett = SettingsClass.SetSetting('ReceiveSIAdapterActive', "1")
        else:
            sett = SettingsClass.SetSetting('ReceiveSIAdapterActive', "0")
        SettingsClass.receiveSIAdapterActive = (sett.Value == "1")
        cacheUntilChangedByProcess.clear()
        cache.clear()
        # GetWiRocMode uses this value so needs to be invalidated
        return None

    @staticmethod
    def SetSetting(key, value):
        sd = DatabaseHelper.get_setting_by_key(key)
        if sd is None:
            sd = SettingData()
            sd.Key = key
        sd.Value = value
        sd = DatabaseHelper.save_setting(sd)
        return sd

    @staticmethod
    def SetSendSerialAdapterActive(val):
        if val == SettingsClass.sendSerialAdapterActive:
            return None

        sett = SettingsClass.SetSetting('SendSerialAdapterActive', val)
        SettingsClass.sendSerialAdapterActive = (sett.Value == "1")
        cacheUntilChangedByProcess.clear()
        cache.clear()  # GetWiRocMode uses this value so needs to be invalidated
        return None

    @staticmethod
    def SetReDCoSCombinationThresholdPerSecondTotalRetryTime(val):
        sett = SettingsClass.SetSetting('ReDCoSCombinationThresholdPerSecondTotalRetryTime', val)
        cacheUntilChangedByProcess.clear()
        cache.clear()

    @staticmethod
    def SetSRRMessageAvailable(val):
        SettingsClass.SRRMessageAvailable = val

    @staticmethod
    def GetSRRMessageAvailable():
        return SettingsClass.SRRMessageAvailable

    #####
    # Changed both locally and via web services
    #####

    #####
    # DB settings changed via web services only
    #####
    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetReDCoSCombinationThreshold'), lock=rlock)
    def GetReDCoSCombinationThreshold():
        sett = DatabaseHelper.get_setting_by_key('ReDCoSCombinationThresholdPerSecondTotalRetryTime')
        thresholdPerSecondTotalRetryTime = 100
        if sett is None:
            SettingsClass.SetSetting("ReDCoSCombinationThresholdPerSecondTotalRetryTime", "100")
        else:
            thresholdPerSecondTotalRetryTime = int(sett.Value)

        totalRetryTime = SettingsClass.GetTotalRetryDelaySeconds()
        print("combinationthreshold per second: " + str(thresholdPerSecondTotalRetryTime))
        print("combinationthreshold total retry time: " + str(totalRetryTime))
        print("combinationthreshold threshold: " + str(totalRetryTime * thresholdPerSecondTotalRetryTime))
        return totalRetryTime * thresholdPerSecondTotalRetryTime

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetShouldAlwaysRequestRepeater'), lock=rlock)
    def GetShouldAlwaysRequestRepeater():
        sett = DatabaseHelper.get_setting_by_key('ShouldAlwaysRequestRepeater')
        if sett is None:
            SettingsClass.SetSetting("ShouldAlwaysRequestRepeater", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSimulatedMessageDropPercentageRepeaterNotRequested'), lock=rlock)
    def GetSimulatedMessageDropPercentageRepeaterNotRequested():
        sett = DatabaseHelper.get_setting_by_key('SimulatedMessageDropPercentageRepeaterNotRequested')
        if sett is None:
            SettingsClass.SetSetting("SimulatedMessageDropPercentageRepeaterNotRequested", "0")
            return 0
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSimulatedMessageDropPercentageRepeaterRequested'), lock=rlock)
    def GetSimulatedMessageDropPercentageRepeaterRequested():
        sett = DatabaseHelper.get_setting_by_key('SimulatedMessageDropPercentageRepeaterRequested')
        if sett is None:
            SettingsClass.SetSetting("SimulatedMessageDropPercentageRepeaterRequested", "0")
            return 0
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetNoOfSecondsToWaitToGiveOtherWiRocChanceToSendAfterReceiveingAck'), lock=rlock)
    def GetNoOfSecondsToWaitToGiveOtherWiRocChanceToSendAfterReceiveingAck() -> float:
        sett = DatabaseHelper.get_setting_by_key('NoOfSecondsToWaitToGiveOtherWiRocChanceToSendAfterReceiveingAck')
        if sett is None:
            # Default 0.5 is a tradeoff, lower value speeds up single unit sending but higher makes it play nicer with
            # two senders
            SettingsClass.SetSetting("NoOfSecondsToWaitToGiveOtherWiRocChanceToSendAfterReceiveingAck", "0.5")
            return 0.5
        return float(sett.Value)


    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraEnabled'), lock=rlock)
    def GetLoraEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('LoraEnabled')
        if sett is None:
            SettingsClass.SetSetting("LoraEnabled", '1')
            return True
        loraEnabled = sett.Value == "1"
        if not loraEnabled:
            SettingsClass.WiRocLogger.debug("SettingsClass::GetLoraEnabled() loraEnabled not enabled!!!!!!")
        return loraEnabled

    # Also see the code for wirocmode in the api. This is duplicated there.
    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraMode'), lock=rlock)
    def GetLoraMode() -> str:
        sett = DatabaseHelper.get_setting_by_key('LoraMode')
        if sett is None:
            SettingsClass.SetSetting("LoraMode", 'RECEIVER')
            return 'RECEIVER'
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetChannel'), lock=rlock)
    def GetChannel() -> str:
        sett = DatabaseHelper.get_setting_by_key('Channel')
        if sett is None:
            SettingsClass.SetSetting("Channel", "1")
            return "1"
        if sett.Value.startswith("HAM") and not SettingsClass.GetHAMEnabled():
            # illegal combination, reset Channel to 1
            SettingsClass.SetSetting("Channel", "1")
            return "1"
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraRange'), lock=rlock)
    def GetLoraRange() -> str:
        sett = DatabaseHelper.get_setting_by_key('LoraRange')
        if sett is None:
            SettingsClass.SetSetting("LoraRange", 'L')
            return 'L'
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraPower'), lock=rlock)
    def GetLoraPower() -> int:
        sett = DatabaseHelper.get_setting_by_key('LoraPower')
        if sett is None:
            SettingsClass.SetSetting("LoraPower", str(0x16))
            return 0x16
        return int(sett.Value)

    @staticmethod
    def SetLoraPower(loraPower):
        SettingsClass.SetSetting("LoraPower", str(loraPower))
        cache.clear()

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetCodeRate'), lock=rlock)
    def GetCodeRate() -> int:
        sett = DatabaseHelper.get_setting_by_key('CodeRate')
        if sett is None:
            SettingsClass.SetSetting("CodeRate", "1")
            return 1
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRxGainEnabled'), lock=rlock)
    def GetRxGainEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('RxGainEnabled')
        if sett is None:
            SettingsClass.SetSetting("RxGainEnabled", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetDRF1268DSCompatModeEnabled'), lock=rlock)
    def GetDRF1268DSCompatModeEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('DRF1268DSCompatModeEnabled')
        if sett is None:
            SettingsClass.SetSetting("DRF1268DSCompatModeEnabled", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    def GetMeshFirmwareSupported() -> bool | None:
        # Written by the radio driver from the ATC+FEATURES query, None until the radio has initialized once
        sett = DatabaseHelper.get_setting_by_key('RAK3172MeshFirmware')
        if sett is None or sett.Value not in ('0', '1'):
            return None
        return sett.Value == '1'

    @staticmethod
    def IsLoraMeshSupported() -> bool:
        if HardwareAbstraction.Instance is None:
            HardwareAbstraction.Instance = HardwareAbstraction()
        return HardwareAbstraction.Instance.GetLoraModule() == "RAK3172" and \
            SettingsClass.GetMeshFirmwareSupported() is not False

    @staticmethod
    def IsMeshCompatibleLoraRange(loraRange: str) -> bool:
        # Mesh only runs on the faster data rates (any channel in these ranges)
        return loraRange in ('MF', 'F', 'XF', 'UF')

    MESH_LORA_MODES = ('MESHROOT', 'MESHNODE', 'MESHSTANDBYROOT')

    @staticmethod
    def IsMeshLoraMode() -> bool:
        return SettingsClass.GetLoraMode() in SettingsClass.MESH_LORA_MODES

    @staticmethod
    def IsLoraConfigurationSupported(loraRange: str = None, channel: str = None, codeRate: int = None,
                                     loraMode: str = None, compat: bool = None) -> bool:
        # None keeps the current setting. The parameters mirror what the driver sends, so a
        # configuration is supported exactly when the airtime table has a row for it.
        if HardwareAbstraction.Instance is None:
            HardwareAbstraction.Instance = HardwareAbstraction()
        loraModule = HardwareAbstraction.Instance.GetLoraModule()
        loraRange = loraRange or SettingsClass.GetLoraRange()
        channel = channel or SettingsClass.GetChannel()
        codeRate = SettingsClass.GetCodeRate() if codeRate is None else codeRate
        loraMode = loraMode or SettingsClass.GetLoraMode()
        mesh = loraMode in SettingsClass.MESH_LORA_MODES
        channelData = DatabaseHelper.get_channel(channel, loraRange, loraModule, mesh)
        if channelData is None:
            return False
        drfCompat = (SettingsClass.GetDRF1268DSCompatModeEnabled() if compat is None else compat) and not mesh
        return DatabaseHelper.get_timeonair(
            channelData.SpreadingFactor, channelData.RfBw, codeRate,
            channelData.LowDatarateOptimize or drfCompat, True, channelData.CRCOn,
            drfCompat, channelData.PreambleLength, loraModule, mesh) is not None

    @staticmethod
    def IsReceiverRole() -> bool:
        # The mesh roots are the end point of the mesh and receive like a normal receiver
        return SettingsClass.GetLoraMode() in ('RECEIVER', 'MESHROOT', 'MESHSTANDBYROOT')

    @staticmethod
    def IsSenderRole() -> bool:
        # In a mesh all nodes except the root send towards the root
        return SettingsClass.GetLoraMode() in ('SENDER', 'REPEATER', 'MESHNODE')

    @staticmethod
    def IsMeshPassive() -> bool:
        # A standby root can't send anything (AT_BUSY_ERROR) until the firmware promotes it
        return SettingsClass.GetMeshStandbyRoot() and not SettingsClass.meshPromoted

    @staticmethod
    def SetMeshPromoted(promoted: bool):
        SettingsClass.meshPromoted = promoted

    @staticmethod
    def GetMeshPromoted() -> bool:
        return SettingsClass.meshPromoted

    @staticmethod
    def SetMeshHopCount(hops: int):
        SettingsClass.meshHopCount = hops

    @staticmethod
    def GetMeshHopCount() -> int:
        return SettingsClass.meshHopCount

    @staticmethod
    def SetMeshJoinState(state: int):
        SettingsClass.meshJoinState = state

    @staticmethod
    def GetMeshJoinState() -> int:
        return SettingsClass.meshJoinState

    @staticmethod
    def SetMeshNeighbours(count: int):
        SettingsClass.meshNeighbours = count

    @staticmethod
    def GetMeshNeighbours() -> int:
        return SettingsClass.meshNeighbours

    @staticmethod
    def SetMeshParentCost(cost: int):
        SettingsClass.meshParentCost = cost

    @staticmethod
    def GetMeshParentCost() -> int:
        return SettingsClass.meshParentCost

    @staticmethod
    def SetMeshOwnAddr(addr: int):
        SettingsClass.meshOwnAddr = addr

    @staticmethod
    def GetMeshOwnAddr() -> int:
        return SettingsClass.meshOwnAddr

    @staticmethod
    def GetMeshEnabled() -> bool:
        return SettingsClass.IsMeshLoraMode()

    @staticmethod
    def GetMeshRoot() -> bool:
        return SettingsClass.GetLoraMode() == 'MESHROOT'

    @staticmethod
    def GetMeshStandbyRoot() -> bool:
        return SettingsClass.GetLoraMode() == 'MESHSTANDBYROOT'

    @staticmethod
    def GetMeshDeviceID() -> str | None:
        # The mesh node id is only ever the radio's own BT address. A synthesized id becomes a
        # ghost node that never matches a device record and lingers in the mesh allocation
        # tables; a stored fallback id from older code is ignored for the same reason. Without a
        # real address there is no id, and LoraRadioRAK3172.Init refuses to configure the module.
        # Not cached: the BT address may only appear after the startup script wrote settings.yaml.
        btAddress = SettingsClass.GetBTAddress()
        if btAddress == "NoBTAddress":
            return None
        meshDeviceID = btAddress.replace(':', '').upper()
        if len(meshDeviceID) != 12 or not all(c in '0123456789ABCDEF' for c in meshDeviceID):
            return None
        sett = DatabaseHelper.get_setting_by_key('MeshDeviceID')
        if sett is None or sett.Value != meshDeviceID:
            SettingsClass.SetSetting("MeshDeviceID", meshDeviceID)
        return meshDeviceID

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetAcknowledgementRequested'), lock=rlock)
    def GetAcknowledgementRequested():
        sett = DatabaseHelper.get_setting_by_key('AcknowledgementRequested')
        if sett is None:
            SettingsClass.SetSetting("AcknowledgementRequested", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendSubSecond'), lock=rlock)
    def GetSendSubSecond():
        # When enabled, punches are sent over lora using the sub second message types
        # (0x0B / 0x0C) which carry the SI sub second. Both ends must support them.
        sett = DatabaseHelper.get_setting_by_key('SendSubSecond')
        if sett is None:
            SettingsClass.SetSetting("SendSubSecond", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraListenOnly'), lock=rlock)
    def GetLoraListenOnly():
        sett = DatabaseHelper.get_setting_by_key('LoraListenOnly')
        if sett is None:
            SettingsClass.SetSetting("LoraListenOnly", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendToSirapEnabled'), lock=rlock)
    def GetSendToSirapEnabled():
        sett = DatabaseHelper.get_setting_by_key('SendToSirapEnabled')
        if sett is None:
            SettingsClass.SetSetting("SendToSirapEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendToSirapIP'), lock=rlock)
    def GetSendToSirapIP():
        sett = DatabaseHelper.get_setting_by_key('SendToSirapIP')
        if sett is None:
            return None
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendToSirapIPPort'), lock=rlock)
    def GetSendToSirapIPPort():
        sett = DatabaseHelper.get_setting_by_key('SendToSirapIPPort')
        if sett is None:
            SettingsClass.SetSetting("SendToSirapIPPort", "10000")
            return 10000
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRREnabled'), lock=rlock)
    def GetSRREnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRREnabled')
        if sett is None:
            SettingsClass.SetSetting("SRREnabled", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRMode'), lock=rlock)
    def GetSRRMode() -> str:
        sett = DatabaseHelper.get_setting_by_key('SRRMode')
        if sett is None:
            SettingsClass.SetSetting("SRRMode", "RECEIVE")
            return "RECEIVE"
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRRedChannelEnabled'), lock=rlock)
    def GetSRRRedChannelEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRRRedChannel')
        if sett is None:
            SettingsClass.SetSetting("SRRRedChannel", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRBlueChannelEnabled'), lock=rlock)
    def GetSRRBlueChannelEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRRBlueChannel')
        if sett is None:
            SettingsClass.SetSetting("SRRBlueChannel", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRRedChannelListenOnly'), lock=rlock)
    def GetSRRRedChannelListenOnly() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRRRedChannelListenOnly')
        if sett is None:
            SettingsClass.SetSetting("SRRRedChannelListenOnly", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRBlueChannelListenOnly'), lock=rlock)
    def GetSRRBlueChannelListenOnly() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRRBlueChannelListenOnly')
        if sett is None:
            SettingsClass.SetSetting("SRRBlueChannelListenOnly", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRTestModeEnabled'), lock=rlock)
    def GetSRRTestModeEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SRRTestModeEnabled')
        if sett is None:
            SettingsClass.SetSetting("SRRTestModeEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRTestMode'), lock=rlock)
    def GetSRRTestMode() -> int:
        sett = DatabaseHelper.get_setting_by_key('SRRTestMode')
        if sett is None:
            SettingsClass.SetSetting("SRRTestMode", "1")
            return 1
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRTestMode3Delay'), lock=rlock)
    def GetSRRTestMode3Delay() -> int:
        sett = DatabaseHelper.get_setting_by_key('SRRTestMode3Delay')
        if sett is None:
            SettingsClass.SetSetting("SRRTestMode3Delay", "50")
            return 50
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRTestMode3PunchCount'), lock=rlock)
    def GetSRRTestMode3PunchCount() -> int:
        sett = DatabaseHelper.get_setting_by_key('SRRTestMode3PunchCount')
        if sett is None:
            SettingsClass.SetSetting("SRRTestMode3PunchCount", "0")
            return 0
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSRRTestMode3InitialDelay'), lock=rlock)
    def GetSRRTestMode3InitialDelay() -> int:
        sett = DatabaseHelper.get_setting_by_key('SRRTestMode3InitialDelay')
        if sett is None:
            SettingsClass.SetSetting("SRRTestMode3InitialDelay", "0")
            return 0
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWebServerUrl'), lock=rlock)
    def GetWebServerUrl():
        sett = DatabaseHelper.get_setting_by_key('WebServerUrl')
        if sett is None:
            url = "https://monitor.wiroc.se"
            SettingsClass.SetSetting("WebServerUrl", url)
            return url
        return sett.Value


    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoggingServerHost'), lock=rlock)
    def GetLoggingServerHost():
        sett = DatabaseHelper.get_setting_by_key('LoggingServerHost')
        if sett is None:
            SettingsClass.SetSetting("LoggingServerHost", "")
            return ""
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoggingServerPort'), lock=rlock)
    def GetLoggingServerPort():
        sett = DatabaseHelper.get_setting_by_key('LoggingServerPort')
        if sett is None:
            SettingsClass.SetSetting("LoggingServerPort", "3000")
            return "3000"
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLogToServer'), lock=rlock)
    def GetLogToServer():
        sett = DatabaseHelper.get_setting_by_key('LogToServer')
        if sett is None:
            SettingsClass.SetSetting("LogToServer", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendToBlenoEnabled'), lock=rlock)
    def GetSendToBlenoEnabled():
        sett = DatabaseHelper.get_setting_by_key('SendToBlenoEnabled')
        if sett is None:
            SettingsClass.SetSetting("SendToBlenoEnabled", "0")
            return False
        return sett.Value == "1"

    channelData = None
    timeOnAirData = None
    microSecondsToSendAMessage = None
    microSecondsToSendAnAckMessage = None

    @staticmethod
    def GetRetryDelayFloorUS() -> float:
        # The ack round trip has fixed costs that don't shrink with the airtime, so on the fast
        # datarates the exponential backoff alone would retry while the ack is still in flight.
        doublePunchUS = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeSIPunchDoubleReDCoS) * 1000
        roundTripUS = 350000  # IRQ poll + ATC+REC and AUX waits on both sides
        if SettingsClass.IsMeshLoraMode():
            # Mirrors the firmware's mesh_link_ack_timeout_for() (mesh.cpp): per-hop link ack
            # wait is max(MESH_LINK_ACK_MIN_MS, 2x airtime + MESH_LINK_ACK_MARGIN_MS), currently
            # 400ms / 100ms. The frame goes to the root and the ack back the same way. Own
            # distance comes from ATC+MESHSTATE.
            hops = SettingsClass.GetMeshHopCount()
            if hops < 1:
                # not joined yet or a root, assume the longest path
                hops = MESH_RETRY_MAX_HOPS
            hopAckUS = max(400000, 2 * doublePunchUS + 100000)
            # Firmware allows at most one retransmit per hop (MESH_LINK_RETRIES=1); budget for
            # that happening on some hops along the path: one retry at 2 hops, two at 4, scaling
            # with the path length rather than assuming every hop succeeds first try.
            numLinkRetries = hops // 2
            return 2 * hops * (doublePunchUS + MESH_HOP_FORWARD_MS * 1000) + roundTripUS + hopAckUS * (1 + numLinkRetries)
        ackUS = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeLoraAck) * 1000
        return doublePunchUS + ackUS + roundTripUS

    @staticmethod
    def GetRetryDelayBaseUS(retryNumber: int) -> float:
        delayFloorUS = SettingsClass.GetRetryDelayFloorUS()
        if SettingsClass.IsMeshLoraMode():
            # the mesh floor is a full multi hop ack round trip, back off from that
            return delayFloorUS * math.pow(1.3, retryNumber - 1)
        return max(SettingsClass.microSecondsToSendAMessage * 2.5 * math.pow(1.3, retryNumber), delayFloorUS)

    @staticmethod
    def GetRetryDelay(retryNumber: int) -> float:
        loraRange = SettingsClass.GetLoraRange()
        channel = SettingsClass.GetChannel()
        if HardwareAbstraction.Instance is None:
            HardwareAbstraction.Instance = HardwareAbstraction()
        loraModule =HardwareAbstraction.Instance.GetLoraModule()
        SettingsClass.channelData = DatabaseHelper.get_channel(channel, loraRange, loraModule, SettingsClass.IsMeshLoraMode())
        SettingsClass.microSecondsToSendAMessage = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeSIPunchDoubleReDCoS) * 1000

        # the jitter is added on top of the backoff so retries stay spread out
        return SettingsClass.GetRetryDelayBaseUS(retryNumber) + random.uniform(0, 2)*SettingsClass.microSecondsToSendAMessage

    @staticmethod
    def GetTotalRetryDelaySeconds():
        loraRange = SettingsClass.GetLoraRange()
        channel = SettingsClass.GetChannel()
        if HardwareAbstraction.Instance is None:
            HardwareAbstraction.Instance = HardwareAbstraction()
        loraModule = HardwareAbstraction.Instance.GetLoraModule()
        SettingsClass.channelData = DatabaseHelper.get_channel(channel, loraRange, loraModule, SettingsClass.IsMeshLoraMode())
        SettingsClass.microSecondsToSendAMessage  = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeSIPunchDoubleReDCoS) * 1000

        microSecondsDelay = 0
        for retryNumber in range(1, 5):
            # same terms as GetRetryDelay, with the jitter replaced by its mean (+1x airtime)
            microSecondsDelay += SettingsClass.GetRetryDelayBaseUS(retryNumber) + SettingsClass.microSecondsToSendAMessage
        return int(microSecondsDelay / 1000000)


    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLoraMessageTimeSendingTimeMSByMessageType'), lock=rlock)
    def GetLoraMessageTimeSendingTimeMSByMessageType(messageType: int) -> int:
        loraRange: str = SettingsClass.GetLoraRange()
        channel: str = SettingsClass.GetChannel()
        if HardwareAbstraction.Instance is None:
            HardwareAbstraction.Instance = HardwareAbstraction()
        loraModule: str = HardwareAbstraction.Instance.GetLoraModule()
        SettingsClass.channelData = DatabaseHelper.get_channel(channel, loraRange, loraModule, SettingsClass.IsMeshLoraMode())
        codeRate = SettingsClass.GetCodeRate()
        header = True
        # The RAK driver forces compat off while mesh is enabled (mesh frames carry no netid
        # prefix), so the estimate has to ignore the setting in mesh mode too.
        DRF1268DSCompatMode = SettingsClass.GetDRF1268DSCompatModeEnabled() and not SettingsClass.IsMeshLoraMode()
        # Compat mode has to keep LDRO on, same as the RAK driver sends it, so the estimate matches
        lowDatarateOptimize = SettingsClass.channelData.LowDatarateOptimize or DRF1268DSCompatMode
        SettingsClass.timeOnAirData = DatabaseHelper.get_timeonair(SettingsClass.channelData.SpreadingFactor, SettingsClass.channelData.RfBw,
                                                                   codeRate, lowDatarateOptimize, header,
                                                                   SettingsClass.channelData.CRCOn, DRF1268DSCompatMode,
                                                                   SettingsClass.channelData.PreambleLength,
                                                                   loraModule,
                                                                   SettingsClass.IsMeshLoraMode())
        if SettingsClass.timeOnAirData is None:
            return None
        MessageTypeLoraAck: int = 5
        MessageTypeSIPunchReDCoS: int = 7
        MessageTypeSIPunchDoubleReDCoS: int = 8
        MessageTypeHAMCallSign: int = 9
        MessageTypeStatus2: int = 10
        MessageTypeSIPunchSubSecond: int = 11
        MessageTypeSIPunchDoubleSubSecond: int = 12
        # The sub second messages are one byte longer than the ReDCoS messages (two for the
        # double), so they have their own figures in the table.
        if MessageTypeSIPunchReDCoS == messageType:
            return SettingsClass.timeOnAirData.PunchTOA
        elif MessageTypeSIPunchSubSecond == messageType:
            return SettingsClass.timeOnAirData.SingleSubSecondTOA
        elif MessageTypeSIPunchDoubleReDCoS == messageType:
            return SettingsClass.timeOnAirData.DoublePunchTOA
        elif MessageTypeSIPunchDoubleSubSecond == messageType:
            return SettingsClass.timeOnAirData.DoubleSubSecondTOA
        elif MessageTypeLoraAck == messageType:
            return SettingsClass.timeOnAirData.AckTOA
        elif MessageTypeHAMCallSign == messageType:
            return SettingsClass.timeOnAirData.HAMCallSignTOA
        elif MessageTypeStatus2 == messageType:
            return SettingsClass.timeOnAirData.StatusTOA
        return None

    @staticmethod
    def GetTotalLoraAirTime(startTime: datetime, endTime: datetime) -> int:
        """Calculate total LoRa airtime in milliseconds for all LoRa messages in the time window."""
        # Received messages
        receivedSinglePunchCount: int = DatabaseHelper.get_no_of_received_lora_single_punch_messages(startTime, endTime)
        receivedDoublePunchCount: int = DatabaseHelper.get_no_of_received_lora_double_punch_messages(startTime, endTime)
        receivedStatusCount: int = DatabaseHelper.get_no_of_received_lora_status_messages(startTime, endTime)

        # Sent messages (including retries)
        sentSinglePunchCount: int = DatabaseHelper.get_no_of_sent_lora_single_punch_messages(startTime, endTime)
        sentDoublePunchCount: int = DatabaseHelper.get_no_of_sent_lora_double_punch_messages(startTime, endTime)
        sentStatusCount: int = DatabaseHelper.get_no_of_sent_lora_status_messages(startTime, endTime)

        punchTOA: int | None = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeSIPunchReDCoS)
        doublePunchTOA: int | None = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeSIPunchDoubleReDCoS)
        ackTOA: int | None = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeLoraAck)
        statusTOA: int | None = SettingsClass.GetLoraMessageTimeSendingTimeMSByMessageType(LoraMessageTypes.MessageTypeStatus2)

        if punchTOA is None or doublePunchTOA is None or ackTOA is None or statusTOA is None:
            SettingsClass.WiRocLogger.error(f"SettingsClass::GetTotalLoraAirTime() TOA is mising: {punchTOA} , {doublePunchTOA}, {ackTOA}, {statusTOA}")
            punchTOA = punchTOA or 0
            doublePunchTOA = doublePunchTOA or 0
            ackTOA = ackTOA or 0
            statusTOA = statusTOA or 0

        # Received: each punch received consumes airtime for the punch + the ack we send back
        receivedSingleAirTime: int = receivedSinglePunchCount * (punchTOA + ackTOA)
        receivedDoubleAirTime: int = receivedDoublePunchCount * (doublePunchTOA + ackTOA)
        receivedStatusAirTime: int = receivedStatusCount * statusTOA

        # Sent: each sent message (including retries) consumes airtime for the punch + the ack we receive
        sentSingleAirTime: int = sentSinglePunchCount * (punchTOA + ackTOA)
        sentDoubleAirTime: int = sentDoublePunchCount * (doublePunchTOA + ackTOA)
        sentStatusAirTime: int = sentStatusCount * statusTOA

        return receivedSingleAirTime + receivedDoubleAirTime + receivedStatusAirTime + sentSingleAirTime + sentDoubleAirTime + sentStatusAirTime

    @staticmethod
    def GetLoraAirTimePercentage() -> float:
        """Calculate the percentage of airtime used for the current datarate over its observation window.

        Returns a float where 100.0 means 100% of the allowed airtime is used."""
        # Observation window in minutes per LoraRange.
        _observationWindowMinutes: dict[str, float] = {
            'UF': 0.5,
            'XF': 1,
            'F':  2,
            'MF': 3,
            'ML': 4,
            'L':  5,
            'XL': 6,
            'UL': 7,
        }

        loraRange: str = SettingsClass.GetLoraRange()
        timeWindowMinutes: float | None = _observationWindowMinutes.get(loraRange)
        if timeWindowMinutes is None:
            return 0.0
        timeWindowS: float = timeWindowMinutes * 60

        endTime: datetime = datetime.now()
        startTime: datetime = endTime - timedelta(seconds=timeWindowS)

        totalAirtimeMs: int = SettingsClass.GetTotalLoraAirTime(startTime, endTime)
        windowDurationMs: float = timeWindowS * 1000.0

        if windowDurationMs == 0:
            return 0.0

        return (totalAirtimeMs / windowDurationMs) * 100.0

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetResubmitLookbackSeconds'), lock=rlock)
    def GetResubmitLookbackSeconds() -> int:
        sett = DatabaseHelper.get_setting_by_key('ResubmitLookbackSeconds')
        if sett is None:
            SettingsClass.SetSetting('ResubmitLookbackSeconds', '1800')
            return 1800
        try:
            return int(sett.Value)
        except ValueError:
            return 1800

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetStatusMessageInterval'), lock=rlock)
    def GetStatusMessageInterval() -> int:
        sett = DatabaseHelper.get_setting_by_key('StatusMessageBaseInterval')
        if sett is None:
            SettingsClass.SetSetting('StatusMessageBaseInterval', 300)
            statusMessageBaseInterval = 300
        else:
            try:
                statusMessageBaseInterval = int(sett.Value)
            except ValueError:
                statusMessageBaseInterval = 300

        return statusMessageBaseInterval
        # + (7 * SettingsClass.GetRelayPathNumber()) + random.randint(0, 9)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetHAMCallSignMessageInterval'), lock=rlock)
    def GetHAMCallSignMessageInterval() -> int:
        sett = DatabaseHelper.get_setting_by_key('HAMCallSignMessageInterval')
        if sett is None:
            SettingsClass.SetSetting('HAMCallSignMessageInterval', 180)
            HAMCallsignMessageInterval = 180
        else:
            try:
                HAMCallsignMessageInterval = int(sett.Value)
            except ValueError:
                HAMCallsignMessageInterval = 180

        return HAMCallsignMessageInterval

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetResubmitMessageInterval'), lock=rlock)
    def GetResubmitMessageInterval() -> int:
        sett = DatabaseHelper.get_setting_by_key('ResubmitMessageInterval')
        if sett is None or sett.Value is None:
            SettingsClass.SetSetting('ResubmitMessageInterval', 300)
            statusMessageBaseInterval = 300
        else:
            try:
                statusMessageBaseInterval = int(sett.Value)
            except ValueError:
                statusMessageBaseInterval = 300

        return statusMessageBaseInterval + (7 * SettingsClass.GetRelayPathNumber()) + random.randint(0, 9)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetHAMCallSign'), lock=rlock)
    def GetHAMCallSign() -> str:
        sett = DatabaseHelper.get_setting_by_key('HAMCallSign')
        if sett is None or sett.Value is None:
            return ""
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetHAMEnabled'), lock=rlock)
    def GetHAMEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('HAMEnabled')
        if sett is None:
            SettingsClass.SetSetting("HAMEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWiRocDeviceName'), lock=rlock)
    def GetWiRocDeviceName():
        f = open("../settings.yaml", "r")
        settings = yaml.load(f, Loader=yaml.BaseLoader)
        f.close()
        return settings['WiRocDeviceName']


    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetSendStatusMessage'), lock=rlock)
    def GetSendStatusMessages() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SendStatusMessages')
        if sett is None:
            SettingsClass.SetSetting("SendStatusMessages", "1")
            return True
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetLongPollCommandsEnabled'), lock=rlock)
    def GetLongPollCommandsEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('LongPollCommandsEnabled')
        if sett is None:
            SettingsClass.SetSetting("LongPollCommandsEnabled", "0")  # opt-in, operator picks ONE device per LAN
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetOneWayReceiveFromSIStation'), lock=rlock)
    def GetOneWayReceiveFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('OneWayReceive')
        if sett is None:
            SettingsClass.SetSetting("OneWayReceive", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'Force4800BaudRate'), lock=rlock)
    def GetForce4800BaudRateFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('Force4800BaudRate')
        if sett is None:
            SettingsClass.SetSetting("Force4800BaudRate", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRS232OneWayReceiveFromSIStation'), lock=rlock)
    def GetRS232OneWayReceiveFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('RS232OneWayReceive')
        if sett is None:
            SettingsClass.SetSetting("RS232OneWayReceive", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetForceRS2324800BaudRateFromSIStation'), lock=rlock)
    def GetForceRS2324800BaudRateFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('ForceRS2324800BaudRate')
        if sett is None:
            SettingsClass.SetSetting("ForceRS2324800BaudRate", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRS232Mode'), lock=rlock)
    def GetRS232Mode():
        sett = DatabaseHelper.get_setting_by_key('RS232Mode')
        if sett is None:
            SettingsClass.SetSetting("RS232Mode", "RECEIVE")
            return "RECEIVE"
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetBTSerialOneWayReceiveFromSIStation'), lock=rlock)
    def GetBTSerialOneWayReceiveFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('BTSerialOneWayReceive')
        if sett is None:
            SettingsClass.SetSetting("BTSerialOneWayReceive", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetForceBTSerial4800BaudRateFromSIStation'), lock=rlock)
    def GetForceBTSerial4800BaudRateFromSIStation():
        sett = DatabaseHelper.get_setting_by_key('ForceBTSerial4800BaudRate')
        if sett is None:
            SettingsClass.SetSetting("ForceBTSerial4800BaudRate", "0")
            return False
        return sett.Value == "1"

    #####
    # Not changed from web services
    #####
    TheBTAddress = "NoBTAddress"

    @staticmethod
    def GetBTAddress():
        # Not cached: settings.yaml is written by the startup script and may not
        # carry BluetoothAddress yet when this process starts, so a failed lookup
        # has to stay retryable (the old cacheForEver wrapper froze the first
        # "NoBTAddress" -- and with it a random mesh device id -- for the whole run).
        if SettingsClass.TheBTAddress == "NoBTAddress":
            if HardwareAbstraction.Instance is None:
                HardwareAbstraction.Instance = HardwareAbstraction()
            with rlock:
                btAddress = HardwareAbstraction.Instance.GetBTAddress()
            # Only a real adapter address may become the device's identity; anything else
            # would be used verbatim in server URLs and bodies (a ghost device record).
            if HardwareAbstraction.IsValidBTAddress(btAddress):
                SettingsClass.TheBTAddress = btAddress
        return SettingsClass.TheBTAddress

    @staticmethod
    def GetBTAddressAsInt():
        btAddressAsString = SettingsClass.GetBTAddress()
        if btAddressAsString == "NoBTAddress":
            return 0
        else:
            btAddressAsString = btAddressAsString.replace(':', '')
            btAddressAsInt = int(btAddressAsString, 16)
            return btAddressAsInt


    @staticmethod
    @cached(cacheForEver, key=partial(hashkey, 'GetAPIKey'), lock=rlock)
    def GetAPIKey():
        sett = DatabaseHelper.get_setting_by_key('APIKey')
        if sett is None:
            with open('../apikey.txt', 'r') as apikeyfile:
                apiKey = apikeyfile.read()
                apiKey = apiKey.strip()
                return apiKey
        return sett.Value

    @staticmethod
    @cached(cacheForEver, key=partial(hashkey, 'GetPowerCycle'), lock=rlock)
    def GetPowerCycle():
        sett = DatabaseHelper.get_setting_by_key('PowerCycle')
        if sett is None or sett.Value is None:
            SettingsClass.SetSetting("PowerCycle", "1")
            return 1
        return int(sett.Value)

    @staticmethod
    @cached(cacheUntilChangedByProcess, key=partial(hashkey, 'GetReceiveSIAdapterActive'), lock=rlock)
    def GetReceiveSIAdapterActive() -> bool:
        sett = DatabaseHelper.get_setting_by_key('ReceiveSIAdapterActive')
        if sett is None:
            SettingsClass.SetSetting("ReceiveSIAdapterActive", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cacheUntilChangedByProcess, key=partial(hashkey, 'GetSendSerialAdapterActive'), lock=rlock)
    def GetSendSerialAdapterActive() -> bool:
        sett = DatabaseHelper.get_setting_by_key('SendSerialAdapterActive')
        if sett is None:
            SettingsClass.SetSetting("SendSerialAdapterActive", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshEnabled'), lock=rlock)
    def GetWifiMeshEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshEnabled')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshGatewayEnabled'), lock=rlock)
    def GetWifiMeshGatewayEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshGatewayEnabled')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshGatewayEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshChannel'), lock=rlock)
    def GetWifiMeshChannel() -> int:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshChannel')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshChannel", "6")
            return 6
        return int(sett.Value)

    @staticmethod
    def GetWifiMeshFrequency() -> int:
        # SRR channel 2461 Mhz och 2471 Mhz
        meshChannel = SettingsClass.GetWifiMeshChannel()
        if meshChannel == 1:
            return 2412  # (2401-2423 MHz range)
        elif meshChannel == 2:
            return 2417  # (2406-2428 MHz range)
        elif meshChannel == 3:
            return 2422  # (2411-2433 MHz range)
        elif meshChannel == 4:
            return 2427  # (2416-2438 MHz range)
        elif meshChannel == 5:
            return 2432  # (2421-2443 MHz range)
        elif meshChannel == 6:
            return 2437  # (2426-2448 MHz range)
        elif meshChannel == 7:
            return 2442  # (2431-2453 MHz range)
        elif meshChannel == 8:
            return 2447  # (2436-2458 MHz range)
        elif meshChannel == 9:
            return 2452  # (2441-2463 MHz range)
        elif meshChannel == 10:
            return 2457  # (2446-2468 MHz range)
        elif meshChannel == 11:
            return 2462  # (2451-2473 MHz range)  SRR near
        elif meshChannel == 12:
            return 2467  # (2456-2478 MHz range)
        elif meshChannel == 13:
            return 2472 # (2461-2483 MHz range)  SRR near
        return 2437  # channel

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshNetworkNameNumber'), lock=rlock)
    def GetWifiMeshNetworkNameNumber() -> int:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshNetworkNameNumber')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshNetworkNameNumber", "0")
            return 0
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshIPNetworkNumber'), lock=rlock)
    def GetWifiMeshIPNetworkNumber() -> int:
        # This is used in the ip address 192.168.x.y (the x)
        sett = DatabaseHelper.get_setting_by_key('WifiMeshIPNetworkNumber')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshIPNetworkNumber", "25")
            return 25
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshNodeNumber'), lock=rlock)
    def GetWifiMeshNodeNumber() -> int:
        # This is used in the ip address 192.168.x.y (the y)
        sett = DatabaseHelper.get_setting_by_key('WifiMeshNodeNumber')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshNodeNumber", "2")
            return 2
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiRouteToInterface'), lock=rlock)
    def GetWifiMeshRouteToInterface() -> str:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshRouteToInterface')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshRouteToInterface", "wlan0")
            return 'wlan0'
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRocEnabled'), lock=rlock)
    def GetRocEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('RocEnabled')
        if sett is None:
            SettingsClass.SetSetting("RocEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRocServerUrl'), lock=rlock)
    def GetRocServerUrl() -> str:
        sett = DatabaseHelper.get_setting_by_key('RocServerUrl')
        if sett is None:
            SettingsClass.SetSetting("RocServerUrl", "https://roc.olresultat.se")
            return "https://roc.olresultat.se"
        return sett.Value

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetRocMiniCallHomeInterval'), lock=rlock)
    def GetRocMiniCallHomeInterval() -> int:
        sett = DatabaseHelper.get_setting_by_key('RocMiniCallHomeInterval')
        if sett is None:
            SettingsClass.SetSetting("RocMiniCallHomeInterval", "20")
            return 20
        return int(sett.Value)

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshRestrictEnabled'), lock=rlock)
    def GetWifiMeshRestrictEnabled() -> bool:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshRestrictEnabled')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshRestrictEnabled", "0")
            return False
        return sett.Value == "1"

    @staticmethod
    @cached(cache, key=partial(hashkey, 'GetWifiMeshAllowedIPs'), lock=rlock)
    def GetWifiMeshAllowedIPs() -> list:
        sett = DatabaseHelper.get_setting_by_key('WifiMeshAllowedIPs')
        if sett is None:
            SettingsClass.SetSetting("WifiMeshAllowedIPs", "[]")
            return []
        try:
            return json.loads(sett.Value)
        except (json.JSONDecodeError, Exception):
            SettingsClass.WiRocLogger.warning(
                f"SettingsClass::GetWifiMeshAllowedIPs() Failed to parse WifiMeshAllowedIPs JSON: {sett.Value}")
            return []
