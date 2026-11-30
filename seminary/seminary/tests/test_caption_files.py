# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""Editing caption words and making a transcript from captions (decisions/102c).

What must not regress: an edit that moves a cue's time; an edit saved over captions that changed
meanwhile; an empty cue or one that breaks the file; non-ASCII words mangled; a transcript that
loses a pause or runs on for minutes without a time.
"""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import caption_files as cf

VTT = (
	"WEBVTT\n\nNOTE made by a machine\n\n"
	"00:00:01.000 --> 00:00:03.500\nNo princípio\n\n"
	"00:00:03.600 --> 00:00:05.000 align:start\nera o Verbo\n\n"
	"00:00:09.000 --> 00:00:11.000\ne o Verbo estava com Deus\n"
)


def _blank_pdf() -> bytes:
	from io import BytesIO

	from pypdf import PdfWriter

	writer, out = PdfWriter(), BytesIO()
	writer.add_blank_page(width=200, height=200)
	writer.write(out)
	return out.getvalue()


class TestCaptionFiles(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.file = frappe.get_doc(
			{"doctype": "File", "file_name": "zzcf-aula-pt-BR.vtt", "content": VTT, "is_private": 1}
		).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_editing_changes_the_words_and_keeps_every_time(self):
		cues = cf.caption_cues(self.file.file_url)
		self.assertEqual([c["time"] for c in cues], ["0:01", "0:03", "0:09"])
		url = cf.save_caption_cues(
			self.file.file_url, ["No princípio", "  era a Palavra  ", "e a Palavra estava com Deus"]
		)
		self.assertNotEqual(url, self.file.file_url)
		text = frappe.get_doc("File", {"file_url": url}).get_content()
		text = text.decode("utf-8") if isinstance(text, bytes) else text
		before, after = cf.parse_vtt(VTT), cf.parse_vtt(text)
		self.assertEqual([c["timing"] for c in after], [c["timing"] for c in before])
		self.assertEqual([c["text"] for c in after][1:], ["era a Palavra", "e a Palavra estava com Deus"])
		self.assertIn("princípio", text)

	def test_a_bad_edit_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			cf.save_caption_cues(self.file.file_url, ["only one"])  # the file has three cues
		with self.assertRaises(frappe.ValidationError):
			cf.save_caption_cues(self.file.file_url, ["a", "  ", "c"])
		with self.assertRaises(frappe.ValidationError):
			cf.save_caption_cues(self.file.file_url, ["a", "b --> c", "d"])
		with self.assertRaises(frappe.ValidationError):
			cf.caption_cues("/private/files/not-a-caption.mp4")

	def test_a_transcript_paragraph_breaks_at_a_pause_and_after_a_minute(self):
		self.assertEqual(
			cf.paragraphs(cf.parse_vtt(VTT)),
			[(1.0, "No princípio era o Verbo"), (9.0, "e o Verbo estava com Deus")],
		)
		long = [{"start": float(s), "end": s + 4.5, "text": f"w{s}"} for s in range(0, 130, 5)]
		self.assertEqual([start for start, _ in cf.paragraphs(long)], [0.0, 60.0, 120.0])
		self.assertEqual(cf.clock(3725), "1:02:05")

	def test_a_transcript_is_a_pdf_of_the_captions(self):
		lesson = f"ZZCF-L-{frappe.generate_hash(length=6)}"
		frappe.get_doc({"doctype": "Course Lesson", "name": lesson, "lesson_title": "Prólogo"}).db_insert()
		with patch("seminary.pdf.render", return_value=_blank_pdf()) as render:
			made = cf.make_transcript(lesson, self.file.file_url)
		html = render.call_args.args[0]
		self.assertIn("<h1>Prólogo</h1>", html)
		self.assertNotIn("lang=", html)  # these captions are on no lesson row
		self.assertIn('<div lang="pt-BR">', cf.transcript_html("x", [], "pt-BR"))
		self.assertIn('<span class="time">0:09</span> e o Verbo estava com Deus', html)
		self.assertEqual(made["source"], self.file.file_url)
		self.assertEqual(
			frappe.db.get_value("File", {"file_url": made["file_url"]}, "file_name"),
			"Prólogo - transcript.pdf",
		)
