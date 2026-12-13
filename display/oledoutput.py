import display.displaystatemachine
import display.displaystate
from display.oleddisplaystate import OledDisplayState
from PIL import Image
from PIL import ImageDraw
from battery import Battery
import logging
from chipGPIO.hardwareAbstraction import HardwareAbstraction
from display.displaydata import DisplayData
from settings.settings import SettingsClass


class OledOutput(OledDisplayState):
    def __init__(self):
        super().__init__()
        self.wiRocLogger = logging.getLogger('WiRoc.Display')
        self.rotationIndex = 0
        self.lastLine1 = None
        self.lastLine2 = None
        self.OledImage = Image.new('1', (OledDisplayState.OledWidth, OledDisplayState.OledHeight))
        self.OledDraw = ImageDraw.Draw(self.OledImage)

    def GetActiveItems(self, displayData: DisplayData):
        items = []
        if SettingsClass.IsSenderRole():
            items.append("LORA")
        if displayData.sirapTCPEnabled:
            items.append("SIRAP")
            if displayData.sirapIPAddress:
                items.append(displayData.sirapIPAddress)
            if displayData.sirapIPPort:
                items.append(f"Port {displayData.sirapIPPort}")
        if displayData.rocEnabled:
            items.append("ROC")
        if displayData.sendSerialActive:
            items.append("Serial")
        if displayData.srrSendActive:
            items.append("SRR")
        return items

    def Draw(self, displayData: DisplayData):
        activeCount = sum((SettingsClass.IsSenderRole(), bool(displayData.sirapTCPEnabled), bool(displayData.rocEnabled),
                            bool(displayData.sendSerialActive), bool(displayData.srrSendActive)))
        line1 = f"Out: {activeCount}"
        if line1 != self.lastLine1:
            self.lastLine1 = line1
            self.imageChanged = True
            self.OledDraw.rectangle((0, 1, 128, 15), outline=0, fill=0)
            self.OledDraw.text((3, 1), line1, font=self.OledThinFont4, fill=255)

        items = self.GetActiveItems(displayData)
        line2 = items[self.rotationIndex % len(items)] if items else "none"
        self.rotationIndex += 1
        if line2 != self.lastLine2:
            self.lastLine2 = line2
            self.imageChanged = True
            self.OledDraw.rectangle((0, 16, 128, 31), outline=0, fill=0)
            self.OledDraw.text((3, 16), line2, font=self.OledThinFont4, fill=255)

        if self.imageChanged:
            self.imageChanged = False
            OledDisplayState.OledDisp.image(self.OledImage)
            self.OledDisp.show()

    def Next(self):
        # set imageChanged to true because next time this state is entered we
        # should draw the image
        self.imageChanged = True
        if SettingsClass.GetSRREnabled() and SettingsClass.GetSRRMode() == "RECEIVE":
            return display.displaystatemachine.DisplayStateMachine.OledSRR
        return display.displaystatemachine.DisplayStateMachine.OledErrorCode
