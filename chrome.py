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
        self.focus = None
        self.address_bar = ""

        plus_width = self.font.measure("+") + 2*self.padding
        self.newtab_rect = Rect(
                self.padding, self.padding,
                self.padding + plus_width,
                self.padding + self.font_height)

        self.urlbar_top = self.tabbar_bottom
        self.urlbar_bottom = self.urlbar_top + \
            self.font_height + 2*self.padding

        self.bottom = self.urlbar_bottom

        back_width = self.font.measure("<-") + 2*self.padding
        self.back_rect = Rect(
            self.padding,
            self.urlbar_top + self.padding,
            self.padding + back_width,
            self.urlbar_bottom - self.padding)
        self.address_rect = Rect(
            self.back_rect.right + self.padding,
            self.urlbar_top + self.padding,
            WIDTH - self.padding,
            self.urlbar_bottom - self.padding)

    def click(self, x, y):
        self.focus = None
        if self.newtab_rect.contains_point(x, y):
            self.browser.new_tab(URL("file://suspense.txt"))
        elif self.back_rect.contains_point(x, y):
            self.browser.active_tab.go_back()
        elif self.address_rect.contains_point(x, y):
            self.focus = "address bar"
            self.address_bar = ""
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

        cmds.append(DrawOutline(self.back_rect, "black", 1))
        cmds.append(DrawText(Rect(
            self.back_rect.left + self.padding,
            self.back_rect.top,
            self.back_rect.right,
            self.back_rect.bottom),
            "<-", self.font, "black"))

        cmds.append(DrawOutline(self.address_rect, "black", 1))
        url = str(self.browser.active_tab.url)
        cmds.append(DrawText(Rect(
            self.address_rect.left + self.padding,
            self.address_rect.top,
            self.address_rect.right,
            self.address_rect.bottom),
            url, self.font, "black"))


        if self.focus == "address bar":
            cmds.append(DrawText(Rect(
                self.address_rect.left + self.padding,
                self.address_rect.top,
                self.address_rect.right,
                self.address_rect.bottom),
                self.address_bar, self.font, "black"))
            w = self.font.measure(self.address_bar)
            cmds.append(DrawLine(
                self.address_rect.left + self.padding + w,
                self.address_rect.top,
                self.address_rect.left + self.padding + w,
                self.address_rect.bottom,
                "red", 1))
        else:
            url = str(self.browser.active_tab.url)
            cmds.append(DrawText(Rect(
                self.address_rect.left + self.padding,
                self.address_rect.top,
                self.address_rect.right,
                self.address_rect.bottom),
                url, self.font, "black"))

        return cmds
