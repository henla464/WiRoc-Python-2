import time
import traceback
import subprocess
import json
import re

from battery import Battery
from chipGPIO.hardwareAbstraction import HardwareAbstraction
from datamodel.db_helper import DatabaseHelper
from settings.settings import SettingsClass, BLOCKED_COMMAND_PATHS
import requests
import yaml
import logging
from multiprocessing import Process, Queue
from queue import Full, Empty

from subscriberadapters.sendstatusadapter import SendStatusAdapter


class BackgroundTasks(object):
    WiRocLogger: logging.Logger = logging.getLogger('WiRoc')
    # Set from __init__ (main process) so any module can wake the infrequent-HTTP process.
    InfrequentHTTPQueue = None

    def __init__(self):
        self.lastWiRocDeviceNameSentToServer: str | None = None
        self.lastBatteryIsLow: bool | None = None
        self.lastBatteryIsLowReceived: bool | None = None
        self.webServerUpQueue = Queue()
        self.webServerUpQueueCommands = Queue()
        self.messageStatQueueCommands = Queue()
        self.doInfrequentDatabaseTasksQueueCommands = Queue()
        self.doInfrequentHTTPTasksQueueCommands = Queue()
        BackgroundTasks.InfrequentHTTPQueue = self.doInfrequentHTTPTasksQueueCommands

        self.messageStatProcess: Process | None = None
        self.updateWebServerUpProcess: Process | None = None

        self.doInfrequentHTTPTasksBackgroundProcess: Process | None = None
        self.doInfrequentDatabaseTasksBackgroundProcess: Process | None = None
        self.rocCallHomeBackgroundProcess: Process | None = None
        self.rocCallHomeQueueCommands = Queue()

    def SendDataToInfrequentHTTPTaskProcess(self):
        batteryIsLow = Battery.GetIsBatteryLow()
        try:
            if batteryIsLow:
                self.doInfrequentHTTPTasksQueueCommands.put("BATTERYISLOW", False)
            else:
                self.doInfrequentHTTPTasksQueueCommands.put("BATTERYISNOTLOW", False)
        except Full as fex:
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::SendDataToInfrequentHTTPTaskProcess() doInfrequentHTTPTasksQueueCommands full")

        batteryIsLowReceived = SettingsClass.GetBatteryIsLowReceived()
        try:
            if batteryIsLowReceived:
                self.doInfrequentHTTPTasksQueueCommands.put("BATTERYISLOWRECEIVED", False)
            else:
                self.doInfrequentHTTPTasksQueueCommands.put("BATTERYISLOWNOTRECEIVED", False)
        except Full as fex:
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::SendDataToInfrequentHTTPTaskProcess() doInfrequentHTTPTasksQueueCommands full 2")

    @staticmethod
    def RequestInfrequentHTTPTick():
        # Run an upload tick now instead of waiting out the process's inter-tick sleep,
        # e.g. when a fresh mesh snapshot has been stored and is waiting for upload.
        if BackgroundTasks.InfrequentHTTPQueue is None:
            return
        try:
            BackgroundTasks.InfrequentHTTPQueue.put("START", False)
        except Full:
            pass

    @staticmethod
    def _WaitForQueuedCommand(queueCommands: Queue, timeoutSeconds: float) -> str | None:
        try:
            return queueCommands.get(True, timeoutSeconds)
        except Empty:
            return None

    def GetDataFromSubProcesses(self):
        try:
            while not self.webServerUpQueue.empty():
                webServerUp = self.webServerUpQueue.get(False)
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::GetDataFromSubProcesses() webServerUp {webServerUp}")
                SettingsClass.SetWebServerUp(webServerUp)
                try:
                    if webServerUp:
                        self.messageStatQueueCommands.put("WEBSERVERUP", False)
                        self.doInfrequentHTTPTasksQueueCommands.put("WEBSERVERUP", False)
                    else:
                        self.messageStatQueueCommands.put("WEBSERVERDOWN", False)
                        self.doInfrequentHTTPTasksQueueCommands.put("WEBSERVERDOWN", False)
                except Full as fex:
                    BackgroundTasks.WiRocLogger.error(
                        f"BackgroundTasks::GetDataFromSubProcesses() : messageStatQueueCommands FULL")
                    pass
        except Exception as ex:
            BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::GetDataFromSubProcesses() exception: {ex}")

    def StartInfrequentHTTPTasks(self):
        try:
            if self.doInfrequentHTTPTasksBackgroundProcess is None:
                batteryIsLow = Battery.GetIsBatteryLow()
                batteryIsLowReceived = SettingsClass.GetBatteryIsLowReceived()
                self.doInfrequentHTTPTasksBackgroundProcess = Process(
                    target=BackgroundTasks.DoInfrequentHTTPTasksBackground,
                    args=(self.doInfrequentHTTPTasksQueueCommands,
                          batteryIsLow,
                          batteryIsLowReceived,
                          ),
                    daemon=True)
                self.doInfrequentHTTPTasksBackgroundProcess.start()
            try:
                self.doInfrequentHTTPTasksQueueCommands.put("START", False)
            except Full as fex:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::StartInfrequentHTTPTasks() doInfrequentHTTPTasksQueueCommands FULL Exception: {fex}")
        except Exception as ex:
            tb = traceback.format_exc()
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::StartInfrequentHTTPTasks() Exception: {ex} StackTrace: {tb}")

    @staticmethod
    def DoInfrequentHTTPTasksBackground(doInfrequentHTTPTasksQueueCommands: Queue,
                                        batteryIsLow: bool,
                                        batteryIsLowReceived: bool,
                                        ):
        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DoInfrequentHTTPTasksBackground()")
        lastWiRocDeviceNameSentToServer: str | None = None
        lastBatteryIsLow: bool | None = None
        lastBatteryIsLowReceived: bool | None = None
        meshUploadState = {"meshState": None, "topology": None, "stateSent": 0.0, "topologySent": 0.0}
        webServerUp = True
        availableCommandsSent = False
        pendingCmd: str | None = None
        while True:
            try:
                SettingsClass.InvalidateCachesIfSettingsUpdated()
                if pendingCmd is not None:
                    cmd, pendingCmd = pendingCmd, None
                else:
                    cmd = "START"
                    if not doInfrequentHTTPTasksQueueCommands.empty():
                        try:
                            cmd = doInfrequentHTTPTasksQueueCommands.get(False)
                        except Empty:
                            BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DoInfrequentHTTPTasksBackground() doInfrequentDatabaseTasksQueueCommands is empty")
                            time.sleep(1)
                            continue

                if cmd == "START":
                    if webServerUp:
                        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::doInfrequentHTTPTasksBackground()")
                        btAddress = SettingsClass.GetBTAddress()
                        webServerUrl = SettingsClass.GetWebServerUrl()
                        apiKey = SettingsClass.GetAPIKey()
                        wiRocDeviceName = SettingsClass.GetWiRocDeviceName() if SettingsClass.GetWiRocDeviceName() is not None else "WiRoc Device"
                        updateWiRocDevice = (btAddress != "NoBTAddress" and (lastWiRocDeviceNameSentToServer != wiRocDeviceName))

                        if btAddress != "NoBTAddress":
                            if lastBatteryIsLowReceived is None:
                                lastBatteryIsLowReceived = not batteryIsLowReceived # so it saves the new value
                            lastBatteryIsLowReceived = BackgroundTasks.UpdateBatteryIsLowReceivedBackground(webServerUrl,
                                                                                                            apiKey,
                                                                                                            batteryIsLowReceived,
                                                                                                            btAddress,
                                                                                                            lastBatteryIsLowReceived)
                            if lastBatteryIsLow is None:
                                lastBatteryIsLow = not batteryIsLow # so it saves the new value
                            lastBatteryIsLow = BackgroundTasks.UpdateBatteryIsLowBackground(batteryIsLow, webServerUrl, apiKey,
                                                                                            btAddress, lastBatteryIsLow)
                            BackgroundTasks.SendSetConnectedToInternetBackground(webServerUrl, apiKey, btAddress)

                            meshUploadState = BackgroundTasks.SendMeshSnapshotBackground(
                                webServerUrl, apiKey, btAddress, meshUploadState)

                            if updateWiRocDevice:
                                lastWiRocDeviceNameSentToServer = wiRocDeviceName
                                BackgroundTasks.AddDeviceBackground(wiRocDeviceName, btAddress, apiKey, webServerUrl)

                            if not availableCommandsSent:
                                availableCommandsSent = BackgroundTasks.PostAvailableCommandsBackground(
                                    webServerUrl, apiKey, btAddress)
                    # Idle until the next tick; a queued command (state change or upload nudge)
                    # wakes us early. Also covers webServerUp False, which used to busy-loop.
                    pendingCmd = BackgroundTasks._WaitForQueuedCommand(
                        doInfrequentHTTPTasksQueueCommands, 40)
                elif cmd == "EXIT":
                    return
                elif cmd == "WEBSERVERUP":
                    webServerUp = True
                elif cmd == "WEBSERVERDOWN":
                    webServerUp = False
                elif cmd == "BATTERYISLOW":
                    batteryIsLow = True
                elif cmd == "BATTERYISNOTLOW":
                    batteryIsLow = False
                elif cmd == "BATTERYISLOWRECEIVED":
                    batteryIsLowReceived = True
                elif cmd == "BATTERYISLOWNOTRECEIVED":
                    batteryIsLowReceived = False
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoInfrequentHTTPTasksBackground() exception: {ex}")
                pendingCmd = BackgroundTasks._WaitForQueuedCommand(
                    doInfrequentHTTPTasksQueueCommands, 40)

    @staticmethod
    def UpdateBatteryIsLowBackground(batteryIsLow, webServerURL, apiKey, btAddress, lastBatteryIsLow) -> bool:
        try:
            headers = {'X-Authorization': apiKey}

            if batteryIsLow and (lastBatteryIsLow is None or not lastBatteryIsLow):
                URL = webServerURL + "/api/v1/Devices/" + btAddress + "/SetBatteryIsLow"
                resp = requests.get(url=URL, timeout=1, headers=headers, verify=False)
                if resp.status_code == 200:
                    retDevice = resp.json()
                    batteryIsLow = retDevice['batteryIsLow'] == '1'
            elif not batteryIsLow and (lastBatteryIsLow is None or lastBatteryIsLow):
                URL = webServerURL + "/api/v1/Devices/" + btAddress + "/SetBatteryIsNormal"
                resp = requests.get(url=URL, timeout=1, headers=headers, verify=False)
                if resp.status_code == 200:
                    retDevice = resp.json()
                    batteryIsLow = retDevice['batteryIsLow'] == '1'
            return batteryIsLow
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::UpdateBatteryIsLowBackground() Exception: " + str(ex))
            return lastBatteryIsLow

    @staticmethod
    def UpdateBatteryIsLowReceivedBackground(webServerUrl, apiKey, batteryIsLowReceived, btAddress, lastBatteryIsLowReceived) -> bool:
        try:
            headers = {'X-Authorization': apiKey}

            if batteryIsLowReceived and (lastBatteryIsLowReceived is None or not lastBatteryIsLowReceived):
                URL = webServerUrl + "/api/v1/Devices/" + btAddress + "/SetBatteryIsLowReceived"
                resp = requests.get(url=URL, timeout=1, headers=headers, verify=False)
                if resp.status_code == 200:
                    retDevice = resp.json()
                    batteryIsLowReceived = retDevice['batteryIsLowReceived'] == '1'
            elif not batteryIsLowReceived and (lastBatteryIsLowReceived is None or lastBatteryIsLowReceived):
                URL = webServerUrl + "/api/v1/Devices/" + btAddress + "/SetBatteryIsNormalReceived"
                resp = requests.get(url=URL, timeout=1, headers=headers, verify=False)
                if resp.status_code == 200:
                    retDevice = resp.json()
                    batteryIsLowReceived = retDevice['batteryIsLowReceived'] == '1'
            return batteryIsLowReceived
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error(
                "BackgroundTasks::updateBatteryIsLowReceivedBackground() Exception: " + str(ex))
            return lastBatteryIsLowReceived

    @staticmethod
    def SendSetConnectedToInternetBackground(webServerUrl, apiKey, btAddress):
        headers = {'X-Authorization': apiKey}
        URL = webServerUrl + "/api/v1/Devices/" + btAddress + "/SetConnectedToInternetTime"
        try:
            localIp = BackgroundTasks._get_local_ip()
            body = {"localIPAddress": localIp} if localIp and localIp != '0.0.0.0' else None
            BackgroundTasks.WiRocLogger.debug(
                f"BackgroundTasks::SendSetConnectedToInternetBackground() POST {URL} body: {body}")
            resp = requests.post(url=URL, timeout=2, headers=headers, json=body, verify=False)
            if resp.status_code != 200 and resp.status_code != 303:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::SendSetConnectedToInternetBackground() resp.status_code {resp.status_code}")
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::SendSetConnectedToInternetBackground() Exception: " + str(ex))

    @staticmethod
    def AddDeviceBackground(wiRocDeviceName, btAddress, apiKey, webServerUrl):
        try:
            with open("../settings.yaml", "r") as f:
                settings = yaml.load(f, Loader=yaml.BaseLoader)
            wirocPythonVersion = settings['WiRocPythonVersion']
            wirocBLEAPIVersion = settings['WiRocBLEAPIVersion']
            hardwareVersion = settings["WiRocHWVersion"]

            headers = {'X-Authorization': apiKey}
            device = {"BTAddress": btAddress, "headBTAddress": btAddress, "name": wiRocDeviceName,
                      "wirocPythonVersion": wirocPythonVersion, "wirocBLEAPIVersion": wirocBLEAPIVersion,
                      "hardwareVersion": hardwareVersion}
            URL = webServerUrl + "/api/v1/Devices"
            resp = requests.post(url=URL, json=device, timeout=1, headers=headers, verify=False)
            BackgroundTasks.WiRocLogger.warning(
                "BackgroundTasks::AddDeviceBackground resp statuscode btaddress " + btAddress + "  " + str(
                    resp.status_code) + " " + resp.text)
            if resp.status_code == 200:
                BackgroundTasks.WiRocLogger.info(
                    f"BackgroundTasks::AddDeviceBackground resp statuscode: {resp.status_code} btaddress: {btAddress} {resp.text}")
                retDevice = resp.json()
                BackgroundTasks.WiRocLogger.info(
                    f"BackgroundTasks::AddDeviceBackground returned json: {retDevice}")
            else:
                BackgroundTasks.WiRocLogger.warning(
                    f"BackgroundTasks::AddDeviceBackground resp statuscode: {resp.status_code} btaddress: {btAddress} {resp.text}")

        except Exception as ex:
            BackgroundTasks.WiRocLogger.warning(
                "BackgroundTasks::AddDeviceBackground error creating device on webserver")
            BackgroundTasks.WiRocLogger.warning("BackgroundTasks::AddDeviceBackground " + str(ex))

    @staticmethod
    def SendMeshSnapshotBackground(webServerUrl, apiKey, btAddress, uploadState) -> dict:
        try:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::SendMeshSnapshotBackground() entering")
            sett = DatabaseHelper.get_setting_by_key('MeshSnapshot')
            if sett is None or not sett.Value:
                return uploadState
            snapshot = json.loads(sett.Value)
            snapshotTime = snapshot["snapshotTime"]
            if time.time() - snapshotTime > 900:
                # mesh disabled or the radio stopped answering; let the server's freshness gate take over
                return uploadState
            meshState = snapshot["meshState"]
            headers = {'X-Authorization': apiKey}
            stateBody = {"BTAddress": btAddress, "snapshotTime": snapshotTime, "isRoot": snapshot["isRoot"],
                         "addr": meshState["ownaddr"], "state": meshState["state"],
                         "parentAddr": meshState["parent"], "hopCount": meshState["hops"],
                         "pathCost": meshState["cost"], "neighbourCount": meshState["neighbours"],
                         "transmitQueue": meshState["txq"], "allocatedAddresses": meshState["alloc"],
                         "allocVersion": meshState.get("allocver"),
                         "deviceId": meshState.get("devid"),
                         "txOk": meshState.get("tx_ok"), "txBusy": meshState.get("tx_busy"),
                         "txHost": meshState.get("tx_host"), "rxDownlink": meshState.get("rx_downlink"),
                         "epoch": meshState["epoch"], "overheadPercent": meshState["overhead"],
                         "ackTimeoutMs": meshState["ackms"], "standby": meshState["standby"] == 1,
                         "unknownType": meshState.get("unk_type"),
                         "unknownSrc": meshState.get("unk_src"),
                         "unknownPlen": meshState.get("unk_plen"),
                         "unknownDeviceId": meshState.get("unk_devid"),
                         "unknownLastHop": meshState.get("unk_last_hop"),
                         "unknownRssi": meshState.get("unk_rssi"),
                         "unknownSnr": meshState.get("unk_snr"),
                         "unknownAgeMs": meshState.get("unk_age_ms"),
                         "demodFloorX10": meshState.get("demodfloor"),
                         "parentSnrX10": meshState.get("parentsnr")}
            if meshState != uploadState["meshState"] or time.monotonic() - uploadState["stateSent"] >= 300:
                url = webServerUrl + "/api/v1/Devices/" + btAddress + "/MeshState"
                if BackgroundTasks.PostMeshJson(url, stateBody, headers):
                    uploadState["meshState"] = meshState
                    uploadState["stateSent"] = time.monotonic()
            nodes = snapshot.get("topology")
            if nodes:
                # Every mesh node knows its own row and the rows its relays carried;
                # the server shows each node's view in its own popup and does not
                # derive mesh links from it.
                topologyBody = {"BTAddress": btAddress, "snapshotTime": snapshotTime, "isRoot": snapshot["isRoot"],
                                "nodes": nodes}
                if nodes != uploadState["topology"] or time.monotonic() - uploadState["topologySent"] >= 300:
                    url = webServerUrl + "/api/v1/Devices/" + btAddress + "/MeshTopology"
                    if BackgroundTasks.PostMeshJson(url, topologyBody, headers):
                        uploadState["topology"] = nodes
                        uploadState["topologySent"] = time.monotonic()
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error(
                "BackgroundTasks::SendMeshSnapshotBackground() Exception: " + str(ex))
        return uploadState

    @staticmethod
    def PostMeshJson(url, body, headers) -> bool:
        try:
            resp = requests.post(url=url, json=body, timeout=2, headers=headers, verify=False)
            if resp.status_code in (200, 303):
                return True
            BackgroundTasks.WiRocLogger.error(
                f"BackgroundTasks::PostMeshJson() {url} status {resp.status_code} {resp.text}")
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::PostMeshJson() Exception: " + str(ex))
        return False

    # ################## Database tasks ##############
    def StartInfrequentDatabaseTasks(self):
        try:
            if self.doInfrequentDatabaseTasksBackgroundProcess is None:
                self.doInfrequentDatabaseTasksBackgroundProcess = Process(
                    target=BackgroundTasks.DoInfrequentDatabaseTasksBackground,
                    args=(self.doInfrequentDatabaseTasksQueueCommands,),
                    daemon=True)
                self.doInfrequentDatabaseTasksBackgroundProcess.start()
            try:
                self.doInfrequentDatabaseTasksQueueCommands.put("START", False)
            except Full as fex:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::StartInfrequentDatabaseTasks() doInfrequentDatabaseTasksQueueCommands FULL Exception: {fex}")
        except Exception as ex:
            tb = traceback.format_exc()
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::StartInfrequentDatabaseTasks() Exception: {ex} StackTrace: {tb}")

    @staticmethod
    def DoInfrequentDatabaseTasksBackground(doInfrequentDatabaseTasksQueueCommands: Queue):
        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DoInfrequentDatabaseTasksBackground()")
        while True:
            try:
                cmd = "START"
                if not doInfrequentDatabaseTasksQueueCommands.empty():
                    try:
                        cmd = doInfrequentDatabaseTasksQueueCommands.get(False)
                    except Empty:
                        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DoInfrequentDatabaseTasksBackground() doInfrequentDatabaseTasksQueueCommands is empty")
                        time.sleep(1)
                        continue

                if cmd == "START":
                    BackgroundTasks.ArchiveFailedMessagesBackground()
                    BackgroundTasks.ArchiveOldRepeaterMessagesBackground()
                    BackgroundTasks.PruneReceivedLoraMessagesBackground()
                elif cmd == "EXIT":
                    return
                time.sleep(20)
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoInfrequentDatabaseTasksBackground() exception: {ex}")
                time.sleep(40)

    @staticmethod
    def ArchiveOldRepeaterMessagesBackground():
        DatabaseHelper.archive_old_repeater_message()

    @staticmethod
    def ArchiveFailedMessagesBackground():
        msgSubscriptions = DatabaseHelper.get_message_subscriptions_view_to_archive(100)
        for msgSub in msgSubscriptions:
            BackgroundTasks.WiRocLogger.info(
                "BackgroundTasks::archiveFailedMessages() subscription reached max tries: " + msgSub.SubscriberInstanceName + " Transform: " + msgSub.TransformName + " msgSubId: " + str(
                    msgSub.id))
            DatabaseHelper.archive_message_subscription_view_not_sent(msgSub.id)

    @staticmethod
    def PruneReceivedLoraMessagesBackground():
        DatabaseHelper.prune_received_lora_messages()

    # ############### ROC CallHome / MiniCallHome #############
    ROC_VERSION = "ver7.3"

    def StartRocCallHome(self):
        try:
            if self.rocCallHomeBackgroundProcess is None:
                self.rocCallHomeBackgroundProcess = Process(
                    target=BackgroundTasks.DoRocCallHomeBackground,
                    args=(self.rocCallHomeQueueCommands,),
                    daemon=True)
                self.rocCallHomeBackgroundProcess.start()
            try:
                self.rocCallHomeQueueCommands.put("START", False)
            except Full as fex:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::StartRocCallHome() rocCallHomeQueueCommands FULL Exception: {fex}")
        except Exception as ex:
            tb = traceback.format_exc()
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::StartRocCallHome() Exception: {ex} StackTrace: {tb}")

    @staticmethod
    def _get_local_ip() -> str:
        """Get the local IP address. Priority: ethernet → USB ethernet → WiFi → mesh → mobile USB.
        Creates a HardwareAbstraction instance if needed (the subprocess won't have one)."""
        try:
            if HardwareAbstraction.Instance is None:
                HardwareAbstraction.Instance = HardwareAbstraction()

            candidates = []

            eth = HardwareAbstraction.Instance.GetBuiltinEthernetInterfaceName()
            if eth and HardwareAbstraction.Instance.DoesInterfaceExist(eth):
                candidates.append(eth)

            # Own try/except: a failure here (e.g. nmcli missing/not running) must not
            # throw away the builtin ethernet/wifi/mesh candidates gathered above.
            try:
                usbEths = HardwareAbstraction.Instance.GetUSBEthernetInterfaces()
                candidates.extend(usbEths)
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::_get_local_ip() GetUSBEthernetInterfaces() Exception: {ex}")

            wifi = HardwareAbstraction.Instance.GetBuiltinWifiInterfaceName()
            if wifi and HardwareAbstraction.Instance.DoesInterfaceExist(wifi):
                candidates.append(wifi)

            mesh = HardwareAbstraction.Instance.GetMeshInterfaceName()
            if mesh and HardwareAbstraction.Instance.DoesInterfaceExist(mesh):
                candidates.append(mesh)

            # Look for mobile USB stick interfaces (wwan, usb)
            try:
                result = subprocess.run(["ls", "/sys/class/net/"], capture_output=True, text=True, timeout=1)
                all_ifaces = result.stdout.strip().split('\n')
                mobile_patterns = ['wwan', 'wwp', 'usb']
                for iface in all_ifaces:
                    if any(p in iface.lower() for p in mobile_patterns) and iface not in candidates:
                        if HardwareAbstraction.Instance.DoesInterfaceExist(iface):
                            candidates.append(iface)
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::_get_local_ip() mobile USB scan Exception: {ex}")

            BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::_get_local_ip() candidates: {candidates}")

            for iface in candidates:
                ips = HardwareAbstraction.Instance.GetAllIPAddressesOnInterface(iface)
                if ips and len(ips) > 0:
                    BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::_get_local_ip() using {iface} -> {ips[0]}")
                    return ips[0]

            BackgroundTasks.WiRocLogger.debug(
                "BackgroundTasks::_get_local_ip() no candidate interface had an IPv4 address")
            return '0.0.0.0'
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::_get_local_ip() Exception: {ex}")
            return '0.0.0.0'

    @staticmethod
    def DoRocCallHomeBackground(rocCallHomeQueueCommands: Queue):
        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DoRocCallHomeBackground() begin")
        import requests
        failedCallHomes = 0
        callHomeSent = False
        while True:
            try:
                cmd = "START"
                while not rocCallHomeQueueCommands.empty():
                    try:
                        cmd = rocCallHomeQueueCommands.get(False)
                    except Empty:
                        time.sleep(1)
                        continue

                if cmd == "EXIT":
                    return
                elif cmd != "START":
                    time.sleep(5)
                    BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoRocCallHomeBackground() not start")
                    continue
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoRocCallHomeBackground() START!")
                SettingsClass.InvalidateCachesIfSettingsUpdated()
                rocEnabled = SettingsClass.GetRocEnabled()
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoRocCallHomeBackground() {rocEnabled}!")
                if not rocEnabled:
                    callHomeSent = False
                    failedCallHomes = 0
                    time.sleep(SettingsClass.GetRocMiniCallHomeInterval())
                    continue

                rocServerUrl = SettingsClass.GetRocServerUrl()
                unitId = SettingsClass.GetBTAddress().replace(':', '').lower()
                rocVersion = BackgroundTasks.ROC_VERSION
                localIp = BackgroundTasks._get_local_ip()
                stationCode = f"{SettingsClass.GetSIStationNumber()}-?"
                deviceName = "WiRoc: " + (SettingsClass.GetWiRocDeviceName() or "WiRoc Device")

                if not callHomeSent:
                    # Send CallHome
                    URL = (f"{rocServerUrl}/{rocVersion}/receivedata.php"
                           f"?function=callhome&command=set"
                           f"&computername={deviceName}"
                           f"&macaddr={unitId}"
                           f"&signalstrength=0"
                           f"&rocversion={rocVersion}"
                           f"&rocrevision=1"
                           f"&timetoonline=0"
                           f"&localipaddress={localIp}"
                           f"&rasphardware=1")
                    BackgroundTasks.WiRocLogger.debug(
                        f"BackgroundTasks::DoRocCallHomeBackground() CallHome URL: {URL}")
                    try:
                        resp = requests.get(url=URL, timeout=10, verify=False)
                        if resp.status_code == 200:
                            BackgroundTasks.WiRocLogger.info(
                                f"BackgroundTasks::DoRocCallHomeBackground() CallHome OK, unitId: {unitId}")
                            callHomeSent = True
                        else:
                            BackgroundTasks.WiRocLogger.warning(
                                f"BackgroundTasks::DoRocCallHomeBackground() CallHome failed: {resp.status_code}, response: {resp.text[:500]}")
                    except Exception as ex:
                        BackgroundTasks.WiRocLogger.warning(
                            f"BackgroundTasks::DoRocCallHomeBackground() CallHome exception: {ex}")
                else:
                    # Send MiniCallHome
                    # https://roc.olresultat.se/ver7.3/mch.php?unitid=<macaddr>&codes=32-Co,99-Co,3-St&totaldatatx=12,4MB&totaldatarx=5,1MB&failedcallhomes=2&localipaddress=192.168.1.50&signaldbm=-73&networktype=19&temperature=52.3&volts=1.20&minfreq=600&maxfreq=1200&freq=900&vpnip=10.255.255.2
                    URL = (f"{rocServerUrl}/{rocVersion}/mch.php"
                           f"?unitid={unitId}"
                           f"&codes={stationCode}"
                           f"&totaldatatx=0"
                           f"&totaldatarx=0"
                           f"&failedcallhomes={failedCallHomes}"
                           f"&localipaddress={localIp}")
                    BackgroundTasks.WiRocLogger.debug(
                        f"BackgroundTasks::DoRocCallHomeBackground() MiniCallHome URL: {URL}")
                    try:
                        resp = requests.get(url=URL, timeout=10, verify=False)
                        if resp.status_code == 200:
                            failedCallHomes = 0
                            BackgroundTasks.WiRocLogger.debug(
                                f"BackgroundTasks::DoRocCallHomeBackground() MiniCallHome OK")
                        else:
                            failedCallHomes += 1
                            BackgroundTasks.WiRocLogger.warning(
                                f"BackgroundTasks::DoRocCallHomeBackground() MiniCallHome failed: {resp.status_code}, response: {resp.text[:500]}")
                    except Exception as ex:
                        failedCallHomes += 1
                        BackgroundTasks.WiRocLogger.warning(
                            f"BackgroundTasks::DoRocCallHomeBackground() MiniCallHome exception: {ex}")

                time.sleep(SettingsClass.GetRocMiniCallHomeInterval())
            except Exception as ex:
                BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::DoRocCallHomeBackground() exception: {ex}")
                time.sleep(5)

    # ############### message stats #############
    def StartMessageStats(self):
        try:
            if self.messageStatProcess is None:
                self.messageStatProcess = Process(target=BackgroundTasks.SendMessageStatsBackground, args=(self.messageStatQueueCommands, SettingsClass.GetWebServerUp()), daemon=True)
                self.messageStatProcess.start()
            try:
                self.messageStatQueueCommands.put("START",False)
            except Full as fex:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::sendMessageStats() messageStatQueueCommands FULL Exception: {fex}")
        except Exception as ex:
            tb = traceback.format_exc()
            BackgroundTasks.WiRocLogger.error(f"BackgroundTasks::sendMessageStats() Exception: {ex} StackTrace: {tb}")

    @staticmethod
    def SendMessageStatsBackground(messageStatQueueCommands: Queue, webServerUp: bool):
        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::SendMessageStatsBackground() begin")
        while True:
            try:
                SettingsClass.InvalidateCachesIfSettingsUpdated()
                cmd = "START"
                while not messageStatQueueCommands.empty():
                    try:
                        cmd = messageStatQueueCommands.get(False)
                    except Empty:
                        BackgroundTasks.WiRocLogger.debug("BackgroundTasks::SendMessageStatsBackground() messageStatQueueCommands is empty")
                        time.sleep(1)
                        continue

                if cmd == "START":
                    if webServerUp:
                        while True:
                            messageStat = DatabaseHelper.get_message_stat_to_upload()
                            if messageStat is None:
                                break
                            else:
                                btAddress = SettingsClass.GetBTAddress()
                                if not HardwareAbstraction.IsValidBTAddress(btAddress):
                                    # No real identity yet: leave the stats queued rather than
                                    # report them under a ghost BT address.
                                    break
                                webServerUrl = SettingsClass.GetWebServerUrl()
                                apiKey = SettingsClass.GetAPIKey()

                                headers = {'X-Authorization': apiKey}
                                URL = webServerUrl + "/api/v1/MessageStats"
                                messageStatToSend = {"adapterInstance": messageStat.AdapterInstanceName,
                                                     "BTAddress": btAddress,
                                                     "messageType": messageStat.MessageSubTypeName,
                                                     "status": messageStat.Status,
                                                     "noOfMessages": messageStat.NoOfMessages,
                                                     "messageId": messageStat.MessageID,
                                                     "siCardNumber": messageStat.SICardNumber,
                                                     "stationNumber": messageStat.StationNumber,
                                                     "punchTime": messageStat.PunchTime,
                                                     "punchNumber": messageStat.PunchNumber}

                                try:
                                    resp = requests.post(url=URL, json=messageStatToSend, timeout=3,
                                                         headers=headers,
                                                         verify=False)
                                    if resp.status_code == 200 or resp.status_code == 303:
                                        DatabaseHelper.set_message_stat_uploaded(messageStat.id)
                                except Exception as ex:
                                    tb = traceback.format_exc()
                                    BackgroundTasks.WiRocLogger.error(
                                        f"BackgroundTasks::SendMessageStatsBackground() Exception: {ex} StackTrace: {tb}")
                        time.sleep(10)
                elif cmd == "WEBSERVERUP":
                    webServerUp = True
                elif cmd == "WEBSERVERDOWN":
                    webServerUp = False
                elif cmd == "EXIT":
                    return
                time.sleep(5)
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::SendMessageStatsBackground() exception: {ex}")
                time.sleep(1)

    # ############ WEB SERVER UP ##############
    def StartUpdateWebServerUp(self):
        if SettingsClass.GetSendStatusMessages():
            if self.updateWebServerUpProcess is None:
                webServerUrl = SettingsClass.GetWebServerUrl()
                self.updateWebServerUpProcess = Process(target=self.UpdateWebServerUpBackground, args=(self.webServerUpQueueCommands, self.webServerUpQueue, webServerUrl), daemon=True)
                self.updateWebServerUpProcess.start()

            self.webServerUpQueueCommands.put("CHECK", False)
        else:
            SettingsClass.SetWebServerUp(False)

    @staticmethod
    def TestConnection(webServerUrl):
        try:
            URL = webServerUrl + "/api/v1/ping"
            BackgroundTasks.WiRocLogger.debug("BackgroundTasks::TestConnection() " + URL)
            r = requests.get(url=URL, timeout=2, headers={}, verify=False)
            data = r.json()
            return data['code'] == 0
        except Exception as ex:
            SendStatusAdapter.WiRocLogger.error("BackgroundTasks::TestConnection() " + webServerUrl + " Exception: " + str(ex))
            return False

    @staticmethod
    def UpdateWebServerUpBackground(webServerUpQueueCommands, webServerUpQueue, webServerUrl):
        while True:
            try:
                cmd = "CHECK"
                if not webServerUpQueueCommands.empty():
                    cmd = webServerUpQueueCommands.get(False)
                if cmd == "CHECK":
                    webServerUp: bool = BackgroundTasks.TestConnection(webServerUrl)
                    webServerUpQueue.put(webServerUp)
                    # Read the address each cycle: it may not exist yet when this process
                    # starts, and a missing address must never poll (ghost device record).
                    btAddress = SettingsClass.GetBTAddress()
                    if webServerUp and SettingsClass.GetLongPollCommandsEnabled() and \
                            HardwareAbstraction.IsValidBTAddress(btAddress):
                        # Keep polling back-to-back while commands keep coming in; fall back to
                        # the normal 15s cadence only once a poll comes back with nothing.
                        while BackgroundTasks.DoPendingCommandsBackground(webServerUrl, SettingsClass.GetAPIKey(), btAddress):
                            pass
                elif cmd == "EXIT":
                    return
                time.sleep(15)
            except Exception as ex:
                BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::UpdateWebServerUpBackground() exception: {ex}")
                webServerUpQueue.put(False)
                time.sleep(1)

    @staticmethod
    def DoPendingCommandsBackground(webServerUrl, apiKey, btAddress) -> bool:
        """Returns True if at least one command was fetched (the caller polls again
        immediately in that case), False on an empty poll, bad response, or error."""
        try:
            headers = {'X-Authorization': apiKey}
            URL = webServerUrl + "/api/v1/Devices/" + btAddress + "/PendingCommands"
            # PendingCommands is a genuine long-poll (monitor holds it open ~25s waiting for a
            # command before replying) - needs a longer timeout than this file's other, quick calls.
            resp = requests.get(url=URL, timeout=30, headers=headers, verify=False)
            if resp.status_code != 200:
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::DoPendingCommandsBackground() resp.status_code {resp.status_code}")
                return False
            commands = resp.json().get("commands", [])
            BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DoPendingCommandsBackground() fetched {len(commands)} command(s)")
            for command in commands:
                commandId = command.get("commandId")
                targetBtAddress = command.get("targetBtAddress")
                try:
                    status, result = BackgroundTasks.DispatchCommandBackground(command, btAddress)
                except Exception as ex:
                    status, result = -1, str(ex)
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::DoPendingCommandsBackground() commandId {commandId} "
                    f"targetBtAddress {targetBtAddress} -> status {status}")
                if commandId is None:
                    # Don't let one malformed command abort the rest of the batch; log the raw
                    # dict so a field-name mismatch with the server's contract is visible.
                    BackgroundTasks.WiRocLogger.error(
                        f"BackgroundTasks::DoPendingCommandsBackground() command missing commandId, raw: {command}")
                    continue
                BackgroundTasks.PostCommandResultBackground(webServerUrl, apiKey, btAddress, commandId,
                                                            targetBtAddress, status, result)
            return len(commands) > 0
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::DoPendingCommandsBackground() Exception: " + str(ex))
            return False

    @staticmethod
    def _IsSafeLocalPath(path):
        return bool(path) and path.startswith("/") and "@" not in path and not any(c.isspace() for c in path)

    @staticmethod
    def BuildCommandPathAndQuery(pathTemplate, params):
        # pathTemplate may be a literal path ("/api/status/") or a Flask-style template
        # ("/api/setting/<key>/<value>/"). Placeholders are filled from params; whatever's
        # left over (e.g. /api/roc/'s lastId/date/time) is passed through as a query string.
        remaining = dict(params or {})

        def replace(match):
            name = match.group(1).split(':')[-1]
            return str(remaining.pop(name))

        path = re.sub(r'<([^>]+)>', replace, pathTemplate)
        return path, remaining

    @staticmethod
    def DispatchCommandBackground(command, selfBtAddress):
        try:
            targetBtAddress = command.get("targetBtAddress")
            pathTemplate = command.get("path", "")
            BackgroundTasks.WiRocLogger.debug(
                f"BackgroundTasks::DispatchCommandBackground() commandId {command.get('commandId')} "
                f"targetBtAddress {targetBtAddress} path {pathTemplate} params {command.get('params')}")

            if not BackgroundTasks._IsSafeLocalPath(pathTemplate):
                BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DispatchCommandBackground() invalid command path")
                return -1, "invalid command path"
            if pathTemplate in BLOCKED_COMMAND_PATHS:
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::DispatchCommandBackground() blocked command path {pathTemplate}")
                return -1, "command not allowed"

            try:
                path, queryParams = BackgroundTasks.BuildCommandPathAndQuery(pathTemplate, command.get("params"))
            except KeyError as ex:
                return -1, f"missing param {ex} for command path"
            if not BackgroundTasks._IsSafeLocalPath(path):
                return -1, "invalid command path"

            if targetBtAddress == selfBtAddress:
                host = "localhost"
                BackgroundTasks.WiRocLogger.debug("BackgroundTasks::DispatchCommandBackground() self-targeted, dispatching locally")
            else:
                targetIp = command.get("targetLocalIPAddress")
                verify = requests.get(url=f"http://{targetIp}:5000/api/device/identify/", timeout=0.5)
                verifyBtAddress = verify.json().get("Value", {}).get("btAddress") if verify.status_code == 200 else None
                BackgroundTasks.WiRocLogger.debug(
                    f"BackgroundTasks::DispatchCommandBackground() relay verify at {targetIp}: expected {targetBtAddress}, got {verifyBtAddress}")
                if verifyBtAddress != targetBtAddress:
                    return -1, "target not reachable or btAddress mismatch at given IP"
                host = targetIp

            url = f"http://{host}:5000{path}"
            resp = requests.get(url=url, params=queryParams, timeout=10)
            BackgroundTasks.WiRocLogger.debug(
                f"BackgroundTasks::DispatchCommandBackground() {url} -> status {resp.status_code}")
            return resp.status_code, resp.text[:20000]
        except Exception as ex:
            BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::DispatchCommandBackground() Exception: {ex}")
            return -1, str(ex)

    @staticmethod
    def PostAvailableCommandsBackground(webServerUrl, apiKey, btAddress) -> bool:
        try:
            localResp = requests.get(url="http://localhost:5000/api/device/availablecommands/", timeout=5)
            if localResp.status_code != 200:
                return False
            catalog = localResp.json().get("Value", {})

            headers = {'X-Authorization': apiKey}
            URL = webServerUrl + "/api/v1/Devices/" + btAddress + "/AvailableCommands"
            resp = requests.post(url=URL, timeout=5, headers=headers, json=catalog, verify=False)
            if resp.status_code != 200:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::PostAvailableCommandsBackground() resp.status_code {resp.status_code}")
                return False
            return True
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::PostAvailableCommandsBackground() Exception: " + str(ex))
            return False

    @staticmethod
    def PostCommandResultBackground(webServerUrl, apiKey, pollerBtAddress, commandId, targetBtAddress, status, result):
        try:
            headers = {'X-Authorization': apiKey}
            URL = webServerUrl + "/api/v1/Devices/" + pollerBtAddress + "/CommandResult"
            body = {"commandId": commandId, "targetBtAddress": targetBtAddress, "status": status, "result": result}
            BackgroundTasks.WiRocLogger.debug(f"BackgroundTasks::PostCommandResultBackground() POST {URL} body: {body}")
            resp = requests.post(url=URL, timeout=3, headers=headers, json=body, verify=False)
            if resp.status_code != 200:
                BackgroundTasks.WiRocLogger.error(
                    f"BackgroundTasks::PostCommandResultBackground() resp.status_code {resp.status_code}")
            else:
                BackgroundTasks.WiRocLogger.debug("BackgroundTasks::PostCommandResultBackground() posted ok")
        except Exception as ex:
            BackgroundTasks.WiRocLogger.error("BackgroundTasks::PostCommandResultBackground() Exception: " + str(ex))
