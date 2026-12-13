import display.displaystatemachine
from display.oleddisplaystate import OledDisplayState
from PIL import Image
from PIL import ImageDraw
import logging
from settings.settings import SettingsClass
from display.displaydata import DisplayData


class OledMesh(OledDisplayState):
    def __init__(self):
        super().__init__()
        self.wiRocLogger = logging.getLogger('WiRoc.Display')
        self.lastLine1 = None
        self.lastLine2 = None
        self.OledImage = Image.new('1', (OledDisplayState.OledWidth, OledDisplayState.OledHeight))
        self.OledDraw = ImageDraw.Draw(self.OledImage)

    def Draw(self, displayData: DisplayData):
        if SettingsClass.GetMeshEnabled():
            mode = SettingsClass.GetLoraMode()
            if mode == 'MESHROOT' or (mode == 'MESHSTANDBYROOT' and SettingsClass.GetMeshPromoted()):
                role = "ROOT"
            elif mode == 'MESHNODE':
                role = "NODE"
            else:
                role = "STBY"
            stateText = {0: "off", 1: "joining", 2: "joined"}.get(SettingsClass.GetMeshJoinState(), "?")
            line1 = f"{role} {SettingsClass.GetMeshOwnAddr()} {stateText}"
            line2 = f"H:{SettingsClass.GetMeshHopCount()} N:{SettingsClass.GetMeshNeighbours()} C:{SettingsClass.GetMeshParentCost()}"
        else:
            line1 = "Mesh: off"
            line2 = ""

        if self.lastLine1 != line1:
            self.lastLine1 = line1
            self.imageChanged = True
            self.OledDraw.rectangle((0, 0, 128, 15), outline=0, fill=0)
            self.OledDraw.text((0, 0), line1, font=self.OledThinFont4, fill=255)
        if self.lastLine2 != line2:
            self.lastLine2 = line2
            self.imageChanged = True
            self.OledDraw.rectangle((0, 16, 128, 32), outline=0, fill=0)
            self.OledDraw.text((0, 16), line2, font=self.OledThinFont4, fill=255)

        if self.imageChanged:
            self.imageChanged = False
            OledDisplayState.OledDisp.image(self.OledImage)
            OledDisplayState.OledDisp.show()

    def Next(self):
        # set imageChanged to true because next time this state is entered we
        # should draw the image
        self.imageChanged = True
        return display.displaystatemachine.DisplayStateMachine.OledOutput
