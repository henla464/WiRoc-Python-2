import display.displaystatemachine
from display.oleddisplaystate import OledDisplayState
from PIL import Image
from PIL import ImageDraw
import logging
from settings.settings import SettingsClass
from display.displaydata import DisplayData


class OledSRR(OledDisplayState):
    def __init__(self):
        super().__init__()
        self.wiRocLogger = logging.getLogger('WiRoc.Display')
        self.lastLine1 = None
        self.lastLine2 = None
        self.OledImage = Image.new('1', (OledDisplayState.OledWidth, OledDisplayState.OledHeight))
        self.OledDraw = ImageDraw.Draw(self.OledImage)

    @staticmethod
    def GetChannelText(name, enabled, listenOnly):
        if not enabled:
            return f"SRR {name}: off"
        return f"SRR {name}: {'Listen' if listenOnly else 'RX/TX'}"

    def Draw(self, displayData: DisplayData):
        line1 = self.GetChannelText("Red", SettingsClass.GetSRRRedChannelEnabled(), SettingsClass.GetSRRRedChannelListenOnly())
        line2 = self.GetChannelText("Blue", SettingsClass.GetSRRBlueChannelEnabled(), SettingsClass.GetSRRBlueChannelListenOnly())

        if self.lastLine1 != line1:
            self.lastLine1 = line1
            self.imageChanged = True
            self.OledDraw.rectangle((0, 1, 128, 15), outline=0, fill=0)
            self.OledDraw.text((3, 1), line1, font=self.OledThinFont4, fill=255)
        if self.lastLine2 != line2:
            self.lastLine2 = line2
            self.imageChanged = True
            self.OledDraw.rectangle((0, 16, 128, 31), outline=0, fill=0)
            self.OledDraw.text((3, 16), line2, font=self.OledThinFont4, fill=255)

        if self.imageChanged:
            self.imageChanged = False
            OledDisplayState.OledDisp.image(self.OledImage)
            OledDisplayState.OledDisp.show()

    def Next(self):
        # set imageChanged to true because next time this state is entered we
        # should draw the image
        self.imageChanged = True
        return display.displaystatemachine.DisplayStateMachine.OledErrorCode
