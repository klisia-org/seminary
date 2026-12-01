# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""Streaming hooks for uploaded videos (seminary/seminary/video_stream.py).

What must not regress: a provider asked about a video the viewer may not read, or a lesson the
viewer may not see yet; a rich-text video's captions taken from the page instead of checked; and a
site with no provider answering anything but "play the file".
"""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import video_stream as vs

VIDEO = "/api/method/seminary.storage.api.download_file?key=media/zz-vs/lecture.mp4"
VTT = "/api/method/seminary.storage.api.download_file?key=media/zz-vs/lecture-en.vtt"


class TestVideoStream(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.cs = f"ZZVS-CS-{frappe.generate_hash(length=6)}"
		frappe.get_doc({"doctype": "Course Schedule", "name": self.cs}).db_insert()
		self.lesson = f"ZZVS-L-{frappe.generate_hash(length=6)}"
		frappe.get_doc(
			{
				"doctype": "Course Lesson",
				"name": self.lesson,
				"lesson_title": "Prologue",
				"course_sc": self.cs,
			}
		).db_insert()
		for url, name in ((VIDEO, "lecture.mp4"), (VTT, "lecture-en.vtt")):
			frappe.get_doc(
				{
					"doctype": "File",
					"name": f"zzvs-{frappe.generate_hash(length=6)}",
					"file_url": url,
					"file_name": name,
				}
			).db_insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def provider(self, answer=None):
		fn = MagicMock(
			return_value=answer or {"status": "ready", "src": "https://stream.example.test/x.m3u8"}
		)
		return patch.object(vs, "_hook", return_value=fn), fn

	def test_without_a_provider_the_file_plays_as_before(self):
		with patch.object(vs, "_hook", return_value=None):
			self.assertEqual(vs.play(VIDEO), {"status": "local", "provider": False})
			self.assertEqual(vs.download(VIDEO, "audio"), {"status": "unavailable"})

	def test_the_provider_is_asked_only_after_the_file_and_lesson_checks(self):
		hook, fn = self.provider()
		with hook:
			self.assertEqual(vs.play("/private/files/on-disk.mp4"), vs.LOCAL)  # not in object storage
			fn.assert_not_called()
			self.assertEqual(vs.play(VIDEO, lesson=self.lesson)["status"], "ready")
		self.assertEqual(fn.call_args.kwargs["video"], VIDEO)
		self.assertEqual(fn.call_args.kwargs["title"], "Prologue")
		frappe.set_user("Guest")
		with hook, self.assertRaises(frappe.PermissionError):
			vs.play(VIDEO, lesson=self.lesson)

	def test_a_lesson_not_open_to_the_viewer_is_refused(self):
		denied = {
			"seminary.seminary.utils.has_super_access": False,
			"seminary.seminary.utils.has_course_moderator_role": False,
			"seminary.seminary.utils.is_instructor": False,
		}
		patches = [patch(path, return_value=value) for path, value in denied.items()]
		for p in patches:
			p.start()
			self.addCleanup(p.stop)
		with patch("seminary.seminary.guards.may_view_content", return_value=False):
			self.assertFalse(vs._may_watch(self.lesson))
		with (
			patch("seminary.seminary.guards.may_view_content", return_value=True),
			patch("seminary.seminary.content_release.chapter_locked", return_value={"locked": True}),
		):
			self.assertFalse(vs._may_watch(self.lesson))  # its chapter is not released yet
		with (
			patch("seminary.seminary.guards.may_view_content", return_value=True),
			patch("seminary.seminary.content_release.chapter_locked", return_value=None),
		):
			self.assertTrue(vs._may_watch(self.lesson))

	def test_a_rich_text_videos_captions_are_kept_only_when_readable_here(self):
		hook, fn = self.provider()
		given = [
			{"src": VTT, "srclang": "en", "label": "English", "status": "Draft"},
			{"src": "https://elsewhere.example.test/evil.vtt", "srclang": "pt"},
		]
		with hook:
			vs.play(VIDEO, captions=frappe.as_json(given))
		self.assertEqual(
			fn.call_args.kwargs["captions"],
			[{"language": "en", "label": "English", "file": VTT, "status": "Draft"}],
		)

	def test_a_download_names_the_course_and_lesson(self):
		frappe.db.set_value("Course Schedule", self.cs, "course", None)
		answer = {"status": "ready", "url": "https://stream.example.test/x.mp4"}
		with patch.object(vs, "_hook", return_value=MagicMock(return_value=answer)) as hook:
			self.assertEqual(vs.download(VIDEO, "video", lesson=self.lesson), answer)
		self.assertEqual(hook.return_value.call_args.kwargs["filename"], "Prologue")
		with self.assertRaises(frappe.ValidationError):
			vs.download(VIDEO, "slides")

	def test_a_caption_file_opens_as_utf8(self):
		"""Opened in a tab, a caption without a charset reads "nÃ£o" for "não"."""
		from seminary.storage.api import _content_type

		self.assertEqual(_content_type("aula-pt-BR.vtt"), "text/vtt; charset=utf-8")
		self.assertEqual(_content_type("aula.txt"), "text/plain; charset=utf-8")
		self.assertEqual(_content_type("aula.mp4"), "video/mp4")
