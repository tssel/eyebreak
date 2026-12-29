"""Eye Break: a macOS menu-bar reminder using AppKit."""
import math
import os
import plistlib
import sys
import time

from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSBackingStoreBuffered,
    NSButton,
    NSColor,
    NSFont,
    NSFloatingWindowLevel,
    NSTextField,
    NSMenu,
    NSMenuItem,
    NSPanel,
    NSSound,
    NSStatusBar,
    NSVariableStatusItemLength,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
)
from Foundation import (
    NSDistributedNotificationCenter,
    NSRunLoop,
    NSRunLoopCommonModes,
    NSBundle,
    NSObject,
    NSTimer,
)
from objc import IBAction


SHORT_BREAK_SECS = 20
DEFAULT_INTERVAL_MIN = 20
SNOOZE_MIN = 5
LAUNCH_AGENT_NAME = "com.thomassellars.eye-break.plist"


def launch_arguments():
    """Command launchd runs at login: the app's own executable when packaged."""
    if getattr(sys, "frozen", False):
        return [NSBundle.mainBundle().executablePath()]
    return [sys.executable, os.path.abspath(__file__)]


class EyeBreakApp(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        NSApplication.sharedApplication().setActivationPolicy_(
            NSApplicationActivationPolicyAccessory
        )

        self.interval_min = DEFAULT_INTERVAL_MIN
        self.remaining = self.interval_min * 60
        self.paused = False
        self.lock_paused = False
        self.popup = None
        self.popup_remaining = 0
        self.popup_running = False
        self.popup_timer = None
        self.popup_deadline = None
        self.done_sound = NSSound.soundNamed_("Glass")

        notifications = NSDistributedNotificationCenter.defaultCenter()
        notifications.addObserver_selector_name_object_(
            self, "screenLocked:", "com.apple.screenIsLocked", None
        )
        notifications.addObserver_selector_name_object_(
            self, "screenUnlocked:", "com.apple.screenIsUnlocked", None
        )

        self.status_item = NSStatusBar.systemStatusBar().statusItemWithLength_(
            NSVariableStatusItemLength
        )
        self.status_item.setHighlightMode_(True)
        self.status_item.button().setTitle_("Eye 20:00")

        menu = NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)

        self.pause_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Pause", "togglePause:", ""
        )
        self.pause_item.setTarget_(self)
        menu.addItem_(self.pause_item)

        break_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Show Break", "showBreak:", ""
        )
        break_item.setTarget_(self)
        menu.addItem_(break_item)

        snooze_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Snooze 5m", "snooze:", ""
        )
        snooze_item.setTarget_(self)
        menu.addItem_(snooze_item)

        menu.addItem_(NSMenuItem.separatorItem())
        interval_menu = NSMenu.alloc().init()
        for minutes in (1, 5, 10, 20, 30, 45, 60):
            item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                f"{minutes} min", "setInterval:", ""
            )
            item.setTarget_(self)
            item.setTag_(minutes)
            item.setState_(1 if minutes == self.interval_min else 0)
            interval_menu.addItem_(item)

        interval_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Interval", None, ""
        )
        interval_item.setSubmenu_(interval_menu)
        menu.addItem_(interval_item)

        self.login_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Start at Login", "toggleStartAtLogin:", ""
        )
        self.login_item.setTarget_(self)
        self.login_item.setState_(1 if self.startAtLoginEnabled() else 0)
        menu.addItem_(self.login_item)

        menu.addItem_(NSMenuItem.separatorItem())
        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit Eye Break", "quit:", ""
        )
        quit_item.setTarget_(self)
        menu.addItem_(quit_item)

        self.status_item.setMenu_(menu)
        self.updateClock()

        self.timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            1.0, self, "tick:", None, True
        )
        NSRunLoop.mainRunLoop().addTimer_forMode_(self.timer, NSRunLoopCommonModes)

    def tick_(self, timer):
        if not self.paused and not self.lock_paused and self.popup is None:
            self.remaining -= 1
            if self.remaining <= 0:
                self.showBreak_(None)
        self.updateClock()

    def updateClock(self):
        if self.lock_paused:
            title = "Eye Locked"
        elif self.paused:
            title = "Eye Paused"
        elif self.popup is not None:
            title = "Eye Break!"
        else:
            minutes, seconds = divmod(max(0, self.remaining), 60)
            title = f"Eye {minutes:02d}:{seconds:02d}"
        self.status_item.button().setTitle_(title)

    def screenLocked_(self, notification):
        self.lock_paused = True
        if self.popup is not None:
            self.startCountdown_(None)
        self.updateClock()

    def screenUnlocked_(self, notification):
        was_locked = self.lock_paused
        self.lock_paused = False
        if was_locked and self.popup is not None and self.popup_running:
            self.popupTick_(None)
            if self.popup is not None:
                self.popup_timer.invalidate()
                self.popup_timer = None
                self.popup_deadline = None
                self.popup_running = False
                self.start_popup_button.setEnabled_(True)
        self.resetTimer()

    def resetTimer(self):
        self.remaining = self.interval_min * 60
        self.updateClock()

    @IBAction
    def togglePause_(self, sender):
        self.paused = not self.paused
        self.pause_item.setTitle_("Resume" if self.paused else "Pause")
        self.updateClock()

    @IBAction
    def setInterval_(self, sender):
        self.interval_min = sender.tag()
        submenu = sender.menu()
        for item in submenu.itemArray():
            item.setState_(1 if item.tag() == self.interval_min else 0)
        self.resetTimer()

    @IBAction
    def showBreak_(self, sender):
        if self.popup is not None:
            self.popup.orderFrontRegardless()
            return
        self.popup_remaining = SHORT_BREAK_SECS
        message = "Look at something 20 feet away"

        screen = NSApplication.sharedApplication().mainMenu()
        visible = None
        for window in NSApplication.sharedApplication().windows():
            visible = window
        if not screen:
            visible = None

        from AppKit import NSScreen

        frame = NSScreen.mainScreen().visibleFrame()
        x = frame.origin.x + frame.size.width - 320
        y = frame.origin.y + 20
        rect = ((x, y), (300, 140))

        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            rect, 0, NSBackingStoreBuffered, False
        )
        panel.setReleasedWhenClosed_(False)
        panel.setLevel_(NSFloatingWindowLevel)
        panel.setHidesOnDeactivate_(False)
        panel.setMovableByWindowBackground_(True)
        panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorFullScreenAuxiliary
        )
        panel.setBackgroundColor_(NSColor.colorWithWhite_alpha_(0.12, 1.0))
        panel.setOpaque_(True)

        content = panel.contentView()
        label = NSTextField.alloc().initWithFrame_(((20, 92), (260, 28)))
        label.setStringValue_(message)
        label.setEditable_(False)
        label.setBordered_(False)
        label.setDrawsBackground_(False)
        label.setTextColor_(NSColor.whiteColor())
        label.setAlignment_(1)
        label.setFont_(NSFont.boldSystemFontOfSize_(13))
        content.addSubview_(label)

        self.countdown_label = NSTextField.alloc().initWithFrame_(((20, 58), (260, 32)))
        self.countdown_label.setEditable_(False)
        self.countdown_label.setBordered_(False)
        self.countdown_label.setDrawsBackground_(False)
        self.countdown_label.setTextColor_(NSColor.colorWithSRGBRed_green_blue_alpha_(0.5, 0.86, 0.56, 1.0))
        self.countdown_label.setAlignment_(1)
        self.countdown_label.setFont_(NSFont.boldSystemFontOfSize_(24))
        content.addSubview_(self.countdown_label)
        self.updatePopupCountdown()

        self.start_popup_button = NSButton.alloc().initWithFrame_(((26, 18), (70, 26)))
        self.start_popup_button.setTitle_("Start")
        self.start_popup_button.setTarget_(self)
        self.start_popup_button.setAction_("startCountdown:")
        content.addSubview_(self.start_popup_button)

        snooze_button = NSButton.alloc().initWithFrame_(((106, 18), (88, 26)))
        snooze_button.setTitle_("Snooze 5m")
        snooze_button.setTarget_(self)
        snooze_button.setAction_("snooze:")
        content.addSubview_(snooze_button)

        skip_button = NSButton.alloc().initWithFrame_(((204, 18), (70, 26)))
        skip_button.setTitle_("Skip")
        skip_button.setTarget_(self)
        skip_button.setAction_("finishBreak:")
        content.addSubview_(skip_button)

        self.popup = panel
        panel.orderFrontRegardless()
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        self.updateClock()

    def updatePopupCountdown(self):
        minutes, seconds = divmod(max(0, self.popup_remaining), 60)
        text = f"{minutes}:{seconds:02d}" if minutes else f"{seconds}s"
        self.countdown_label.setStringValue_(text)

    @IBAction
    def startCountdown_(self, sender):
        if self.popup_running:
            return
        self.popup_running = True
        self.popup_deadline = time.time() + self.popup_remaining
        self.start_popup_button.setEnabled_(False)
        self.popup_timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            1.0, self, "popupTick:", None, True
        )
        NSRunLoop.mainRunLoop().addTimer_forMode_(self.popup_timer, NSRunLoopCommonModes)

    def popupTick_(self, timer):
        if self.popup is None or not self.popup_running:
            return
        self.popup_remaining = max(0, math.ceil(self.popup_deadline - time.time()))
        if self.popup_remaining <= 0:
            self.completeBreak()
            return
        self.updatePopupCountdown()

    def closePopup(self):
        if self.popup_timer is not None:
            self.popup_timer.invalidate()
            self.popup_timer = None
        self.popup_deadline = None
        if self.popup is not None:
            self.popup.orderOut_(None)
            self.popup = None
        self.popup_running = False

    @IBAction
    def finishBreak_(self, sender):
        self.closePopup()
        self.resetTimer()

    def completeBreak(self):
        self.closePopup()
        if self.done_sound is not None:
            self.done_sound.play()
        self.resetTimer()

    @IBAction
    def snooze_(self, sender):
        self.closePopup()
        self.remaining = SNOOZE_MIN * 60
        self.updateClock()

    def launchAgentPath(self):
        return os.path.expanduser("~/Library/LaunchAgents/" + LAUNCH_AGENT_NAME)

    def startAtLoginEnabled(self):
        return os.path.isfile(self.launchAgentPath())

    @IBAction
    def toggleStartAtLogin_(self, sender):
        path = self.launchAgentPath()
        if os.path.isfile(path):
            os.unlink(path)
            sender.setState_(0)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = {
                "Label": "com.thomassellars.eye-break",
                "ProgramArguments": launch_arguments(),
                "RunAtLoad": True,
            }
            with open(path, "wb") as handle:
                plistlib.dump(data, handle)
            sender.setState_(1)

    @IBAction
    def quit_(self, sender):
        NSApplication.sharedApplication().terminate_(None)


def main():
    app = NSApplication.sharedApplication()
    delegate = EyeBreakApp.alloc().init()
    app.setDelegate_(delegate)
    app.run()


if __name__ == "__main__":
    main()
