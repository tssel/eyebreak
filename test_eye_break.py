import unittest
from unittest.mock import MagicMock, patch

from eye_break import EyeBreakApp, SHORT_BREAK_SECS


class LockCountdownTests(unittest.TestCase):
    def setUp(self):
        self.app = EyeBreakApp.alloc().init()
        self.app.interval_min = 20
        self.app.remaining = 100
        self.app.paused = False
        self.app.lock_paused = False
        self.app.popup = MagicMock()
        self.app.popup_remaining = SHORT_BREAK_SECS
        self.app.popup_running = False
        self.app.popup_timer = None
        self.app.popup_deadline = None
        self.app.start_popup_button = MagicMock()
        self.app.countdown_label = MagicMock()
        self.app.status_item = MagicMock()
        self.app.done_sound = MagicMock()
        self.clock = patch("eye_break.time.time", return_value=1000)
        self.now = self.clock.start()
        self.addCleanup(self.clock.stop)
        self.timer_patch = patch("eye_break.NSTimer")
        self.timer_factory = self.timer_patch.start()
        self.addCleanup(self.timer_patch.stop)
        self.run_loop_patch = patch("eye_break.NSRunLoop")
        self.run_loop_patch.start()
        self.addCleanup(self.run_loop_patch.stop)

    def test_lock_starts_prompt_and_countdown_runs_while_locked(self):
        self.app.screenLocked_(None)
        self.assertTrue(self.app.popup_running)
        self.app.start_popup_button.setEnabled_.assert_called_with(False)
        self.now.return_value = 1007
        self.app.popupTick_(None)
        self.assertEqual(self.app.popup_remaining, 13)

    def test_unlock_pauses_and_start_resumes_remaining_time(self):
        self.app.screenLocked_(None)
        timer = self.app.popup_timer
        self.now.return_value = 1007
        self.app.screenUnlocked_(None)
        self.assertEqual(self.app.popup_remaining, 13)
        self.assertFalse(self.app.popup_running)
        timer.invalidate.assert_called_once()
        self.app.start_popup_button.setEnabled_.assert_called_with(True)
        self.now.return_value = 1100
        self.app.startCountdown_(None)
        self.now.return_value = 1105
        self.app.popupTick_(None)
        self.assertEqual(self.app.popup_remaining, 8)

    def test_lock_does_not_restart_an_existing_countdown(self):
        self.app.startCountdown_(None)
        timer = self.app.popup_timer
        self.now.return_value = 1005
        self.app.screenLocked_(None)
        self.assertIs(self.app.popup_timer, timer)
        self.app.screenUnlocked_(None)
        self.assertEqual(self.app.popup_remaining, 15)

    def test_break_finishes_while_locked(self):
        popup = self.app.popup
        self.app.screenLocked_(None)
        self.now.return_value = 1020
        self.app.popupTick_(None)
        self.assertIsNone(self.app.popup)
        popup.orderOut_.assert_called_once_with(None)
        self.app.done_sound.play.assert_called_once()

    def test_unlock_finishes_expired_break_after_sleep(self):
        self.app.screenLocked_(None)
        self.now.return_value = 1030
        self.app.screenUnlocked_(None)
        self.assertIsNone(self.app.popup)
        self.app.done_sound.play.assert_called_once()

    def test_lock_without_prompt_does_not_start_countdown(self):
        self.app.popup = None
        self.app.screenLocked_(None)
        self.app.screenUnlocked_(None)
        self.timer_factory.timerWithTimeInterval_target_selector_userInfo_repeats_.assert_not_called()
        self.assertEqual(self.app.remaining, 1200)

    def test_unrelated_unlock_does_not_pause_countdown(self):
        self.app.startCountdown_(None)
        self.app.screenUnlocked_(None)
        self.assertTrue(self.app.popup_running)


if __name__ == "__main__":
    unittest.main()
