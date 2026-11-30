#!/usr/bin/env python3
"""Unit tests for RSS Reader Pro core functionality."""
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import core
import config
import gui


class MockEntry:
    def __init__(self, link=None, summary=None, media_thumbnail=None):
        self.link = link
        self.summary = summary
        self.media_thumbnail = media_thumbnail


def make_item(item_id, title="Test Article", published="2026-08-18T12:00:00", clicks=0):
    return {
        "id": item_id,
        "title": title,
        "link": f"https://example.test/{item_id}",
        "summary": f"Summary for {title}",
        "published": published,
        "image_url": "",
        "video_url": "",
        "video_type": "",
        "click_count": clicks,
    }


class CoreHelpersTests(unittest.TestCase):
    def test_detect_video(self):
        url, video_type = core.detect_video(MockEntry(link="https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        self.assertIn("youtube.com/watch?v=dQw4w9WgXcQ", url)
        self.assertEqual(video_type, "youtube")

        url, video_type = core.detect_video(MockEntry(link="https://redgifs.com/watch/coolvideo123"))
        self.assertEqual(video_type, "redgifs")
        self.assertIn("redgifs.com/watch/coolvideo123", url)

        url, video_type = core.detect_video(MockEntry(link="https://example.com/video.mp4"))
        self.assertEqual((url, video_type), ("https://example.com/video.mp4", "direct"))

    def test_redgifs_link_in_body_text_keeps_redgifs_host(self):
        entry = MockEntry(link="https://example.test/story",
                          summary="Watch it here: https://redgifs.com/watch/coolvideo123")
        url, video_type = core.detect_video(entry)
        self.assertEqual(video_type, "redgifs")
        self.assertEqual(url, "https://redgifs.com/watch/coolvideo123")

    def test_ip_detection_rejects_shorthand_numbers(self):
        self.assertFalse(core._is_ip("1.1"))
        self.assertFalse(core._is_ip("10"))
        self.assertTrue(core._is_ip("2001:db8::1"))

    def test_image_extraction_and_cache(self):
        entry = MockEntry(media_thumbnail=[{"url": "https://example.com/image.jpg"}])
        self.assertEqual(core.extract_image_from_feed_entry(entry), "https://example.com/image.jpg")
        core.clear_cache()
        core._feed_cache["test"] = ([{"title": "Test"}], core.time.time())
        self.assertIn("test", core._feed_cache)
        core.clear_cache()
        self.assertFalse(core._feed_cache)

    def test_feed_result_distinguishes_empty_feed_from_http_error(self):
        empty_feed = b"<?xml version='1.0'?><rss version='2.0'><channel><title>Empty</title></channel></rss>"
        response = mock.Mock(status_code=200, content=empty_feed)
        with mock.patch("core.httpx.get", return_value=response):
            core.clear_cache()
            result = core.fetch_feed_result("https://empty.example/rss")
        self.assertEqual(result["status"], "no_new_items")
        self.assertEqual(result["items"], [])

        error_response = mock.Mock(status_code=503, content=b"")
        with mock.patch("core.httpx.get", return_value=error_response):
            core.clear_cache()
            result = core.fetch_feed_result("https://down.example/rss")
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error"], "HTTP 503")

    def test_ip_detection(self):
        self.assertTrue(core._is_ip("192.168.1.1"))
        self.assertFalse(core._is_ip("example.com"))


class VideoPlayerRoutingTests(unittest.TestCase):
    def test_system_player_is_default(self):
        self.assertFalse(config.DEFAULTS["video_internal"])

    def test_custom_player_path_is_used_when_configured(self):
        window = gui.VideoWindow.__new__(gui.VideoWindow)
        window._external_player_path = "/opt/player/custom-player"
        window._url = "https://example.test/video.mp4"
        with mock.patch("gui.os.path.isfile", return_value=True), \
             mock.patch("subprocess.Popen") as popen:
            gui.VideoWindow._open_system(window)
        popen.assert_called_once_with(["/opt/player/custom-player", "https://example.test/video.mp4"])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "reader.db")
        self.store = core.Store(self.db_path)

    def tearDown(self):
        self.store.close()
        self.temp_dir.cleanup()

    def test_categories_unread_and_mark_all_read(self):
        self.store.add_feed("https://news.example/rss", "News", "اخبار")
        self.store.add_feed("https://tech.example/rss", "Tech", "فناوری")
        feeds = self.store.get_feeds()
        self.assertEqual({feed["category"] for feed in feeds}, {"اخبار", "فناوری"})

        self.assertTrue(self.store.upsert(make_item("article-1"), "https://news.example/rss"))
        self.assertFalse(self.store.upsert(make_item("article-1", "Updated"), "https://news.example/rss"))
        self.assertEqual(self.store.get_unread_counts(), {"https://news.example/rss": 1})
        self.assertEqual(self.store.mark_all_seen("https://news.example/rss"), 1)
        self.assertEqual(self.store.get_unread_counts(), {})

    def test_feed_scoped_ids_prevent_cross_feed_collisions(self):
        news, tech = "https://news.example/rss", "https://tech.example/rss"
        self.store.add_feed(news, "News", "اخبار")
        self.store.add_feed(tech, "Tech", "فناوری")
        self.assertTrue(self.store.upsert(make_item("article-1", "News item"), news))
        self.assertTrue(self.store.upsert(make_item("article-1", "Tech item"), tech))
        news_item = self.store.get_items(news)[0]
        tech_item = self.store.get_items(tech)[0]
        self.assertEqual(news_item["title"], "News item")
        self.assertEqual(tech_item["title"], "Tech item")
        self.assertNotEqual(news_item["id"], tech_item["id"])

    def test_advanced_search_and_popularity_sort(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        self.store.upsert(make_item("article-1", "Python release", "2026-08-10T10:00:00"), feed)
        self.store.upsert(make_item("article-2", "Sports update", "2026-08-12T10:00:00"), feed)
        items = {item["title"]: item["id"] for item in self.store.get_items(feed)}
        self.store.mark_seen(items["Sports update"])
        self.store.mark_seen(items["Sports update"])
        self.store.toggle_bookmark(items["Python release"])

        results = self.store.search_items("python", feed, bookmarked_only=True,
                                          start_date="2026-08-01", end_date="2026-08-31")
        self.assertEqual([item["title"] for item in results], ["Python release"])
        self.assertEqual(self.store.get_items(feed, "popularity")[0]["title"], "Sports update")


    def test_empty_source_id_gets_stable_scoped_key(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        item = make_item("", "No GUID article")
        item["link"] = ""
        self.assertTrue(self.store.upsert(item, feed))
        self.assertFalse(self.store.upsert(item, feed))
        saved = self.store.get_items(feed)
        self.assertEqual(len(saved), 1)
        self.assertTrue(saved[0]["id"])

    def test_refresh_does_not_erase_existing_media_or_metadata(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        original = make_item("article-1", "Original", "2026-08-18T12:00:00")
        original.update({"image_url": "https://example.test/image.jpg", "video_url": "https://example.test/video.mp4", "video_type": "direct"})
        self.store.upsert(original, feed)
        refreshed = make_item("article-1", "Updated", "")
        self.store.upsert(refreshed, feed)
        saved = self.store.get_items(feed)[0]
        self.assertEqual(saved["title"], "Updated")
        self.assertEqual(saved["image_url"], original["image_url"])
        self.assertEqual(saved["video_url"], original["video_url"])
        self.assertEqual(saved["published"], original["published"])


    def test_feed_url_validation_and_status(self):
        with self.assertRaises(ValueError):
            self.store.add_feed("not-a-url", "Bad", "Test")
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "Test")
        self.store.update_feed_status(feed, "error", "timeout")
        saved = self.store.get_feeds()[0]
        self.assertEqual(saved["last_status"], "error")
        self.assertEqual(saved["last_error"], "timeout")


    def test_database_backup_is_created_on_reopen(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "Test")
        self.store.close()
        reopened = core.Store(self.db_path)
        try:
            backups = list(Path(self.temp_dir.name, "backups").glob("rss_reader-*.db"))
            self.assertTrue(backups)
            self.assertEqual(reopened.get_feeds()[0]["url"], feed)
        finally:
            reopened.close()

    def test_schema_version_and_image_cache(self):
        version = self.store.conn.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, core.Store.SCHEMA_VERSION)
        old_dir = config.IMAGE_CACHE_DIR
        with tempfile.TemporaryDirectory() as cache_dir:
            config.IMAGE_CACHE_DIR = cache_dir
            response = mock.Mock(status_code=200, content=b"image-data")
            response.headers = {"content-type": "image/png"}
            with mock.patch("core.httpx.get", return_value=response) as request:
                self.assertEqual(core.fetch_image_bytes("https://example.test/a.png"), b"image-data")
                self.assertEqual(core.fetch_image_bytes("https://example.test/a.png"), b"image-data")
                request.assert_called_once()
        config.IMAGE_CACHE_DIR = old_dir

    def test_opml_and_bookmark_html_export(self):
        self.store.add_feed("https://news.example/rss", "News", "اخبار")
        self.store.add_feed("https://tech.example/rss", "Tech", "فناوری")
        self.store.upsert(make_item("article-1", "Saved news"), "https://news.example/rss")
        self.store.toggle_bookmark(self.store.get_items("https://news.example/rss")[0]["id"])

        opml_path = os.path.join(self.temp_dir.name, "feeds.opml")
        html_path = os.path.join(self.temp_dir.name, "bookmarks.html")
        pdf_path = os.path.join(self.temp_dir.name, "bookmarks.pdf")
        self.store.export_opml(opml_path)
        self.store.export_bookmarks_html(html_path)
        self.store.export_bookmarks_pdf(pdf_path)
        self.assertTrue(Path(opml_path).exists())
        self.assertIn("https://news.example/rss", Path(opml_path).read_text(encoding="utf-8"))
        self.assertIn("Saved news", Path(html_path).read_text(encoding="utf-8"))
        self.assertTrue(Path(pdf_path).read_bytes().startswith(b"%PDF"))

        imported = core.Store(os.path.join(self.temp_dir.name, "imported.db"))
        try:
            self.assertEqual(imported.import_opml(opml_path), 2)
            self.assertEqual(len(imported.get_feeds()), 2)
        finally:
            imported.conn.close()

    def test_upsert_accepts_partial_items(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        self.assertTrue(self.store.upsert({"title": "Only a title"}, feed))
        saved = self.store.get_items(feed)[0]
        self.assertEqual(saved["title"], "Only a title")
        self.assertEqual(saved["summary"], "")

    def test_legacy_rows_with_null_text_do_not_break_search(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        self.store.conn.execute(
            "INSERT INTO items (id, feed, title, summary) VALUES ('legacy:1', ?, NULL, NULL)",
            (feed,))
        self.store.conn.commit()
        self.assertEqual(self.store.search_items("anything", feed), [])
        self.assertEqual(self.store.search_items("", feed)[0]["id"], "legacy:1")

    def test_newest_sort_uses_real_dates_not_text(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "اخبار")
        # Insert the newer ISO item first: rowid ordering alone would be wrong,
        # and raw text ordering would always put the ISO value first.
        self.store.upsert(make_item("iso", "ISO item", "2026-08-20T10:00:00"), feed)
        self.store.upsert(make_item("rfc", "RFC item", "Mon, 10 Aug 2026 10:00:00 GMT"), feed)
        self.assertEqual(
            [item["title"] for item in self.store.get_items(feed)], ["ISO item", "RFC item"])
        self.assertEqual(
            [item["title"] for item in self.store.get_items(feed, "oldest")], ["RFC item", "ISO item"])

    def test_updating_a_feed_keeps_its_category(self):
        feed = "https://news.example/rss"
        self.store.add_feed(feed, "News", "فناوری")
        self.store.add_feed(feed, "Renamed news")
        saved = self.store.get_feeds()[0]
        self.assertEqual(saved["title"], "Renamed news")
        self.assertEqual(saved["category"], "فناوری")

    def test_explicit_refresh_can_bypass_the_feed_cache(self):
        empty_feed = b"<?xml version='1.0'?><rss version='2.0'><channel><title>Empty</title></channel></rss>"
        response = mock.Mock(status_code=200, content=empty_feed)
        core.clear_cache()
        with mock.patch("core.httpx.get", return_value=response) as request:
            core.fetch_feed_result("https://cache.example/rss")
            core.fetch_feed_result("https://cache.example/rss")
            self.assertEqual(request.call_count, 1)
            core.fetch_feed_result("https://cache.example/rss", use_cache=False)
            self.assertEqual(request.call_count, 2)


class PlainScannerTests(unittest.TestCase):
    def test_socket_is_closed_when_probe_times_out(self):
        sock = mock.Mock()
        sock.recvfrom.side_effect = socket.timeout
        with mock.patch("core.socket.socket", return_value=sock):
            result = core.PlainDNSScanner().scan_ip("192.0.2.1")
        self.assertFalse(result["working"])
        sock.close.assert_called_once()


class UpdateCheckTests(unittest.TestCase):
    def test_version_comparison_ignores_prefix_and_suffix(self):
        self.assertTrue(core.is_newer_version("v1.2.0", "1.1.1"))
        self.assertTrue(core.is_newer_version("1.10.0", "1.9.9"))
        self.assertFalse(core.is_newer_version("1.1.1", "1.1.1"))
        self.assertFalse(core.is_newer_version("1.1", "1.1.0"))
        self.assertFalse(core.is_newer_version("1.0.9", "1.1.0"))
        self.assertFalse(core.is_newer_version("", "1.1.1"))
        self.assertFalse(core.is_newer_version("release", "1.1.1"))

    def test_fetch_latest_release_reads_tag_and_url(self):
        response = mock.Mock(status_code=200)
        response.json.return_value = {
            "tag_name": "v1.2.0", "name": "RSS Reader Pro v1.2.0",
            "html_url": "https://github.com/example/releases/tag/v1.2.0",
            "published_at": "2026-12-01T10:00:00Z",
        }
        with mock.patch("core.httpx.get", return_value=response):
            release = core.fetch_latest_release()
        self.assertEqual(release["version"], "1.2.0")
        self.assertEqual(release["tag"], "v1.2.0")
        self.assertIn("/releases/tag/v1.2.0", release["url"])

    def test_fetch_latest_release_handles_http_and_network_errors(self):
        response = mock.Mock(status_code=403)
        with mock.patch("core.httpx.get", return_value=response):
            self.assertIsNone(core.fetch_latest_release())
        with mock.patch("core.httpx.get", side_effect=OSError("offline")):
            self.assertIsNone(core.fetch_latest_release())
        bad = mock.Mock(status_code=200)
        bad.json.return_value = {"tag_name": "nightly"}
        with mock.patch("core.httpx.get", return_value=bad):
            self.assertIsNone(core.fetch_latest_release())


if __name__ == "__main__":
    unittest.main(verbosity=2)
