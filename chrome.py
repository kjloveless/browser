from layout import WIDTH, DrawRect, DrawText, get_font, DrawOutline, Rect, DrawLine
from url import URL

class Chrome:
    def __init__(self, browser):
        self.browser = browser
        self.font = get_font(20, "normal", "roman")
        self.font_height = self.font.metrics("linespace")
        self.padding = 5
        self.tabbar_top = 0
        self.tabbar_bottom = self.font_height + 2*self.padding

        plus_width = self.font.measure("+") + 2*self.padding
        self.newtab_rect = Rect(
                self.padding, self.padding,
                self.padding + plus_width,
                self.padding + self.font_height)
        self.bottom = self.tabbar_bottom

    def click(self, x, y):
        if self.newtab_rect.contains_point(x, y):
            self.browser.new_tab(URL("file://suspense.txt"))
        else:
            for i, tab in enumerate(self.browser.tabs):
                if self.tab_rect(i).contains_point(x, y):
                    self.browser.active_tab = tab
                    break

    def tab_rect(self, i):
        tabs_start = self.newtab_rect.right + self.padding
        tabs_width = self.font.measure("Tab {}".format(i)) + 2*self.padding
        return Rect(
                tabs_start + tabs_width * i,  self.tabbar_top,
                tabs_start + tabs_width * (i + 1), self.tabbar_bottom)

    def paint(self):
        cmds = []
        cmds.append(DrawRect(
            Rect(0, 0, WIDTH, self.bottom),
            "white"))
        cmds.append(DrawOutline(self.newtab_rect, "black", 1))
        cmds.append(DrawText(Rect(self.newtab_rect.left + self.padding,
                                  self.newtab_rect.top, 
                                  self.newtab_rect.right, 
                                  self.newtab_rect.bottom),
            "+", self.font, "black"))

        for i, tab in enumerate(self.browser.tabs):
            bounds = self.tab_rect(i)
            cmds.append(DrawLine(
                bounds.left, 0, bounds.left, bounds.bottom,
                "black", 1))
            cmds.append(DrawLine(
                bounds.right, 0, bounds.right, bounds.bottom,
                "black", 1))
            cmds.append(DrawText(
                Rect(bounds.left + self.padding,
                     bounds.top + self.padding,
                     bounds.right,
                     bounds.bottom),
                "Tab {}".format(i), self.font, "black"))

            if tab == self.browser.active_tab:
                cmds.append(DrawLine(
                    0, bounds.bottom, bounds.left, bounds.bottom,
                    "black", 1))
                cmds.append(DrawLine(
                    bounds.right, bounds.bottom, WIDTH, bounds.bottom,
                    "black", 1))

        return cmds
