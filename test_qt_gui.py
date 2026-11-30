"""Regression tests for the Qt interaction paths introduced in v1.0.3."""
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
import core
import qt_gui
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QTextBrowser


class QuietMonitor:
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass

    def stop(self):
        pass


class QtInteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db = config.DB_FILE
        self.original_settings = config.SETTINGS_FILE
        self.original_default_feeds = config.DEFAULT_FEEDS
        self.original_monitor = core.InternetMonitor
        self.original_fetch_initial = qt_gui.MainWindow.fetch_initial_async
        self.original_image_load = qt_gui.ImageLabel.load
        self.original_browser_open = qt_gui.webbrowser.open
        config.DB_FILE = os.path.join(self.temp_dir.name, "rss_reader.db")
        config.SETTINGS_FILE = os.path.join(self.temp_dir.name, "settings.json")
        config.DEFAULT_FEEDS = []
        core.InternetMonitor = QuietMonitor
        qt_gui.MainWindow.fetch_initial_async = lambda _self: None
        qt_gui.ImageLabel.load = lambda _self, _url, _article_url="": None
        self.browser_calls = []
        qt_gui.webbrowser.open = lambda url: self.browser_calls.append(url)
        self.window = qt_gui.MainWindow()
        self.window.store.add_feed("https://news.example/rss", "News", "News")
        self.window.store.upsert({
            "id": "article-1",
            "title": "Regression article",
            "link": "https://news.example/article",
            "summary": "Regression summary.",
            "published": "2026-08-18",
            "image_url": "",
            "video_url": "",
            "video_type": "",
        }, "https://news.example/rss")
        self.window.show()
        self.process_events()

    def tearDown(self):
        for dialog in [w for w in self.app.topLevelWidgets() if isinstance(w, qt_gui.VideoDialog)]:
            dialog.close()
        self.window.close()
        self.process_events()
        self.window.store.close()
        config.DB_FILE = self.original_db
        config.SETTINGS_FILE = self.original_settings
        config.DEFAULT_FEEDS = self.original_default_feeds
        core.InternetMonitor = self.original_monitor
        qt_gui.MainWindow.fetch_initial_async = self.original_fetch_initial
        qt_gui.ImageLabel.load = self.original_image_load
        qt_gui.webbrowser.open = self.original_browser_open
        self.temp_dir.cleanup()

    def process_events(self):
        for _ in range(8):
            self.app.processEvents()

    def test_selecting_feed_keeps_cards_parented_and_opens_nothing(self):
        self.window.fetch_feed_async = lambda _url, notify=False: None
        before = set(self.app.topLevelWidgets())
        self.window.select_feed("https://news.example/rss")
        self.process_events()
        extra = [widget for widget in self.app.topLevelWidgets() if widget not in before and widget.isVisible()]
        self.assertTrue(self.window.isVisible())
        self.assertEqual(self.window.active_feed, "https://news.example/rss")
        self.assertFalse(extra)
        self.assertFalse(self.browser_calls)

    def test_close_suppresses_late_background_fetch_callback(self):
        started = threading.Event()
        release = threading.Event()
        failures = []
        original_hook = threading.excepthook

        def record_failure(args):
            failures.append(f"{args.exc_type.__name__}: {args.exc_value}")

        def slow_fetch(_url, _title, _notify):
            started.set()
            release.wait(timeout=3)
            return []

        threading.excepthook = record_failure
        self.window.fetch_feed_data = slow_fetch
        self.window.fetch_feed_async("https://news.example/rss")
        self.assertTrue(started.wait(timeout=2))
        self.window.close()
        self.window.deleteLater()
        self.process_events()
        release.set()
        time.sleep(0.2)
        self.process_events()
        threading.excepthook = original_hook
        self.assertFalse(failures, "A late worker callback must not access a deleted Qt signal source.")


    def test_duplicate_refresh_is_ignored_while_fetch_is_running(self):
        started = threading.Event()
        release = threading.Event()
        original = self.window.fetch_feed_data
        def slow_fetch(*args):
            started.set()
            release.wait(timeout=2)
            return []
        self.window.fetch_feed_data = slow_fetch
        self.window.fetch_all_async()
        self.assertTrue(started.wait(timeout=1))
        self.window.fetch_all_async()
        self.assertEqual(self.window._fetch_in_progress, True)
        release.set()
        time.sleep(0.1)
        self.window.fetch_feed_data = original

    def test_load_images_setting_is_honoured(self):
        recorded = []
        original = qt_gui.ImageLabel.load
        qt_gui.ImageLabel.load = lambda _self, url, article_url="": recorded.append(url)
        try:
            self.window.settings["load_images"] = True
            self.window.refresh_view()
            self.assertTrue(recorded, "cards should request images when the setting is on")
            recorded.clear()
            self.window.settings["load_images"] = False
            self.window.refresh_view()
            self.assertEqual(recorded, [], "cards must not request images when the setting is off")
        finally:
            qt_gui.ImageLabel.load = original

    def test_settings_dialog_accepts_values_outside_the_presets(self):
        dialog = qt_gui.SettingsDialog(
            {"check_interval": 120, "font_size": 14, "auto_scroll_speed": 7}, self.window)
        try:
            value = dialog.value()
        finally:
            dialog.close()
        self.assertEqual(value["check_interval"], 120)
        self.assertEqual(value["font_size"], 14)
        self.assertEqual(value["auto_scroll_speed"], 7)

    def test_filter_dialog_does_not_apply_a_date_range_by_default(self):
        dialog = qt_gui.FilterDialog({}, self.window)
        try:
            value = dialog.value()
        finally:
            dialog.close()
        self.assertEqual(value["from"], "")
        self.assertEqual(value["to"], "")

    def test_shortcuts_are_ignored_while_typing_in_search(self):
        item = self.window.store.get_items("https://news.example/rss")[0]
        self.window.focused_item = item
        before = self.window.store.get_items("https://news.example/rss")[0]["bookmarked"]
        with mock.patch.object(qt_gui.MainWindow, "_text_input_has_focus", return_value=True):
            self.window.shortcut_bookmark()
        after = self.window.store.get_items("https://news.example/rss")[0]["bookmarked"]
        self.assertEqual(before, after)

    def test_detail_dialog_renders_feed_markup_as_text(self):
        item = {
            "title": "Markup article",
            "link": "https://news.example/markup",
            "feed": "https://news.example/rss",
            "summary": "<img src='https://tracker.example/pixel.gif'>visible text",
            "published": "2026-08-18",
        }
        dialog = qt_gui.DetailDialog(item, self.window)
        try:
            view = dialog.findChildren(QTextBrowser)[0]
            self.assertIn("<img", view.toPlainText())
        finally:
            dialog.close()

    def test_video_dialog_uses_configured_player_path_from_main_window(self):
        self.window.settings["external_player_path"] = "/opt/player/custom-player"
        detail = qt_gui.DetailDialog(
            {"title": "Clip", "link": "https://news.example/clip", "feed": "https://news.example/rss",
             "summary": "", "video_url": "https://example.test/clip.mp4", "video_type": "direct"},
            self.window)
        dialog = qt_gui.VideoDialog("https://example.test/clip.mp4", "Clip", detail)
        try:
            self.assertEqual(dialog._player_path(), "/opt/player/custom-player")
        finally:
            dialog.close()
            detail.close()

    def test_update_banner_appears_for_a_newer_release(self):
        self.window.on_update_result({"release": {
            "version": "9.9.9", "tag": "v9.9.9",
            "name": "RSS Reader Pro v9.9.9",
            "url": "https://example.test/releases/v9.9.9",
            "published": "2026-12-01T10:00:00Z"}, "manual": False})
        self.assertFalse(self.window.update_banner.isHidden())
        self.assertIn("9.9.9", self.window.update_text.text())

    def test_update_banner_is_hidden_when_running_the_latest_release(self):
        self.window.show_update_banner({"version": "9.9.9", "name": "Old notice", "url": ""})
        self.assertFalse(self.window.update_banner.isHidden())
        self.window.on_update_result({"release": {
            "version": qt_gui.APP_VERSION, "tag": "v" + qt_gui.APP_VERSION,
            "name": "Current", "url": ""}, "manual": False})
        self.assertTrue(self.window.update_banner.isHidden())

    def test_dismissed_release_does_not_show_the_banner_again(self):
        self.window.settings["dismissed_update"] = "9.9.9"
        self.window.on_update_result({"release": {
            "version": "9.9.9", "tag": "v9.9.9", "name": "RSS Reader Pro v9.9.9",
            "url": "https://example.test/releases/v9.9.9"}, "manual": False})
        self.assertTrue(self.window.update_banner.isHidden())

    def test_dismissing_the_banner_is_remembered(self):
        self.window.on_update_result({"release": {
            "version": "9.9.9", "tag": "v9.9.9", "name": "RSS Reader Pro v9.9.9",
            "url": "https://example.test/releases/v9.9.9"}, "manual": False})
        self.window.dismiss_update()
        self.assertTrue(self.window.update_banner.isHidden())
        self.assertEqual(self.window.settings["dismissed_update"], "9.9.9")

    def test_manual_update_check_reports_up_to_date(self):
        with mock.patch.object(qt_gui.QMessageBox, "information") as info:
            self.window.on_update_result({"release": {
                "version": qt_gui.APP_VERSION, "tag": "v" + qt_gui.APP_VERSION,
                "name": "Current", "url": ""}, "manual": True})
        info.assert_called_once()

    def test_update_check_can_be_disabled(self):
        self.window.settings["check_updates"] = False
        with mock.patch("qt_gui.threading.Thread") as thread_cls:
            self.window.check_for_updates()
        thread_cls.assert_not_called()
        with mock.patch("qt_gui.threading.Thread") as thread_cls:
            self.window.check_for_updates(manual=True)
        thread_cls.assert_called_once()
        self.window._update_check_running = False

    def test_view_release_opens_the_release_page(self):
        self.window.latest_release = {"version": "9.9.9", "url": "https://example.test/releases/v9.9.9"}
        self.window.open_update_release()
        self.assertEqual(self.browser_calls, ["https://example.test/releases/v9.9.9"])

    def test_settings_dialog_can_disable_update_checks(self):
        dialog = qt_gui.SettingsDialog({"check_updates": False}, self.window)
        try:
            self.assertFalse(dialog.value()["check_updates"])
        finally:
            dialog.close()

    def test_direct_video_opens_native_in_app_player(self):
        item = {
            "title": "Direct media",
            "link": "https://news.example/video",
            "summary": "Direct media regression test.",
            "video_url": "https://media.w3.org/2010/05/sintel/trailer.mp4",
            "video_type": "direct",
        }
        detail = qt_gui.DetailDialog(item, self.window)
        play = next(button for button in detail.findChildren(QPushButton) if button.text() == qt_gui.t("play_video"))
        play.click()
        self.process_events()
        dialogs = [widget for widget in self.app.topLevelWidgets() if isinstance(widget, qt_gui.VideoDialog) and widget.isVisible()]
        self.assertEqual(len(dialogs), 1)
        self.assertEqual(dialogs[0].player.source().toString(), item["video_url"])
        self.assertFalse(self.browser_calls)
        detail.close()


if __name__ == "__main__":
    unittest.main()
