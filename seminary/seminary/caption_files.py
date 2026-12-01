# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""A caption file's words, edited in place, and a transcript made from captions (decisions/102c).

Editing keeps every cue's timing and changes only its text. Saving writes a new file, which the
editor puts in the caption row; the old file is left as a replaced upload is. A transcript is a
tagged PDF (104) of the cues joined into paragraphs, each opening with its time.
"""

from __future__ import annotations

import html
import re

import frappe
from frappe import _

#: "00:01:02.500 --> 00:01:04.000 align:start", or without hours.
TIMING = re.compile(r"^\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{3})\s+-->\s+((?:\d+:)?\d{1,2}:\d{2}[.,]\d{3})")
#: A pause this long starts a new paragraph in the transcript.
PARAGRAPH_PAUSE = 2.0
#: So does this much speech without one, so a time is never far away.
PARAGRAPH_MAX_SECONDS = 60.0
MAX_CUE_CHARS = 1000


def _seconds(stamp: str) -> float:
	parts = stamp.replace(",", ".").split(":")
	seconds = float(parts[-1])
	minutes = int(parts[-2])
	hours = int(parts[-3]) if len(parts) > 2 else 0
	return hours * 3600 + minutes * 60 + seconds


def clock(seconds: float) -> str:
	"""12:04, or 1:02:04 past the hour."""
	total = int(seconds)
	hours, rest = divmod(total, 3600)
	minutes, secs = divmod(rest, 60)
	return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def parse_vtt(text: str) -> list[dict]:
	"""[{"timing", "start", "end", "text"}] in order; the header, NOTE and STYLE blocks dropped."""
	cues = []
	for block in text.replace("\r\n", "\n").lstrip("﻿").split("\n\n"):
		lines = [line for line in block.split("\n") if line.strip()]
		at = next((i for i, line in enumerate(lines) if TIMING.match(line)), None)
		if at is None:
			continue
		match = TIMING.match(lines[at])
		cues.append(
			{
				"timing": lines[at].strip(),
				"start": _seconds(match.group(1)),
				"end": _seconds(match.group(2)),
				"text": "\n".join(lines[at + 1 :]),
			}
		)
	return cues


def build_vtt(cues: list[dict]) -> str:
	return "\n\n".join(["WEBVTT", *(f"{c['timing']}\n{c['text']}" for c in cues)]) + "\n"


def _caption_file(url):
	"""The caption File behind `url`, readable by this user."""
	from seminary.storage.backend import normalize_file_url

	url = normalize_file_url((url or "").strip())
	name = frappe.db.get_value("File", {"file_url": url}, "name") if url else None
	doc = frappe.get_doc("File", name) if name else None
	if not doc or not (doc.file_name or "").lower().endswith(".vtt"):
		frappe.throw(_("That is not a caption file on this site."))
	if not frappe.has_permission("File", "read", doc=doc):
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	return doc


def _cues_of(doc) -> list[dict]:
	content = doc.get_content()
	if isinstance(content, bytes):
		content = content.decode("utf-8", errors="replace")
	return parse_vtt(content or "")


@frappe.whitelist()
def caption_cues(file: str) -> list[dict]:
	"""The cues an editor shows: each one's time and its text."""
	from seminary.seminary.captions import _require_editor

	_require_editor()
	return [{"time": clock(c["start"]), "text": c["text"]} for c in _cues_of(_caption_file(file))]


@frappe.whitelist(methods=["POST"])
def save_caption_cues(file: str, texts: str | list) -> str:
	"""The same cues with new words, as a new file. Returns its URL for the caption row."""
	from seminary.seminary.captions import _require_editor

	_require_editor()
	doc = _caption_file(file)
	cues = _cues_of(doc)
	texts = frappe.parse_json(texts) if isinstance(texts, str) else texts
	if not isinstance(texts, list) or len(texts) != len(cues):
		frappe.throw(_("The captions changed while you were editing them. Open them again."))
	for n, (cue, text) in enumerate(zip(cues, texts, strict=True)):
		text = "\n".join(line.strip() for line in str(text or "").strip().splitlines() if line.strip())
		if not text:
			frappe.throw(_("Caption {0} is empty. Every caption needs some text.").format(n + 1))
		if "-->" in text:
			frappe.throw(_('Caption {0} contains "-->", which captions can\'t show.').format(n + 1))
		cue["text"] = text[:MAX_CUE_CHARS]
	new = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": doc.file_name,
			"content": build_vtt(cues).encode("utf-8"),
			# Private and loose, as an uploaded caption file is: saving the lesson that lists it
			# attaches it there (file_policy.adopt).
			"is_private": 1,
		}
	).insert(ignore_permissions=True)
	return new.file_url


def paragraphs(cues: list[dict]) -> list[tuple[float, str]]:
	"""(start, text) of each paragraph: a new one after a pause, or after a minute of speech."""
	out: list[tuple[float, list[str]]] = []
	last_end = None
	for cue in cues:
		text = " ".join(cue["text"].split())
		if not text:
			continue
		new = (
			not out
			or cue["start"] - last_end >= PARAGRAPH_PAUSE
			or cue["start"] - out[-1][0] >= PARAGRAPH_MAX_SECONDS
		)
		if new:
			out.append((cue["start"], [text]))
		else:
			out[-1][1].append(text)
		last_end = cue["end"]
	return [(start, " ".join(words)) for start, words in out]


def transcript_html(title: str, cues: list[dict], language: str | None = None) -> str:
	body = "".join(
		f'<p><span class="time">{clock(start)}</span> {html.escape(text)}</p>'
		for start, text in paragraphs(cues)
	)
	style = (
		"<style>body{font-family:sans-serif;font-size:11pt;line-height:1.5}"
		"h1{font-size:16pt}.time{color:#555;font-variant-numeric:tabular-nums;margin-right:.5em}</style>"
	)
	# The captions' language, so a screen reader reads the words in the right voice (104 §3).
	lang = f' lang="{html.escape(language)}"' if language else ""
	return f"{style}<div{lang}><h1>{html.escape(title)}</h1>{body}</div>"


@frappe.whitelist(methods=["POST"])
def make_transcript(lesson: str, file: str) -> dict:
	"""A tagged PDF of one caption file, for the lesson's transcript. The editor saves it there."""
	from seminary.pdf import render
	from seminary.seminary.captions import _require_editor

	_require_editor()
	if not frappe.has_permission("Course Lesson", "write", doc=lesson):
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	cues = _cues_of(_caption_file(file))
	if not cues:
		frappe.throw(_("These captions have no text to make a transcript from."))
	title = frappe.db.get_value("Course Lesson", lesson, "lesson_title") or _("Lesson")
	language = frappe.db.get_value(
		"Course Lesson Caption",
		{"parent": lesson, "parenttype": "Course Lesson", "caption_file": file},
		"language",
	)
	pdf = render(transcript_html(title, cues, language), title=_("Transcript: {0}").format(title))
	base = re.sub(r"[^\w\- ]+", "", title).strip()[:80] or "lesson"
	doc = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{base} - {_('transcript')}.pdf",
			"content": pdf,
			"is_private": 1,
		}
	).insert(ignore_permissions=True)
	return {"file_url": doc.file_url, "source": file}
