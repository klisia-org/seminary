# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Streaming and downloads for lecture videos, when an installed app provides them.

Seminary plays an uploaded video as a single file from object storage. An app may stream it
instead, adapting to the viewer's connection, through two hooks:

- ``seminary_video_streams``: a dotted path called with ``(video, captions, lesson, title)``.
  It returns ``{"status": "ready", "src", "type", "poster", "languages", "downloads"}`` for a
  stream, or ``{"status": ...}`` with anything else, which plays the file as before.
  ``languages`` are the caption languages the stream carries itself; ``downloads`` maps
  ``"video"`` and ``"audio"`` to their state (``""``, ``"Preparing"``, ``"Ready"``) for the
  kinds this viewer may download.
- ``seminary_video_downloads``: a dotted path called with ``(video, kind, lesson, filename)``,
  returning ``{"status": "ready", "url"}``, ``{"status": "preparing"}`` or
  ``{"status": "unavailable"}``.

Both run only after Seminary's own checks: the viewer may read the file in storage, and, for a
lesson, may see the lesson's content now.
"""

from __future__ import annotations

import frappe
from frappe import _

LOCAL = {"status": "local"}
KINDS = ("video", "audio")
MAX_CAPTIONS = 20


def _hook(name):
	paths = frappe.get_hooks(name) or []
	return frappe.get_attr(paths[-1]) if paths else None


def _stored_video(video):
	"""The video's File URL, when it is in object storage and this user may read it."""
	from seminary.storage.api import _resolve_readable_file
	from seminary.storage.backend import key_from_url, normalize_file_url

	url = normalize_file_url((video or "").strip())
	key = key_from_url(url) if url else None
	if not key:
		return None
	file = _resolve_readable_file(key, None)
	return file.file_url if file else None


def _may_watch(lesson):
	"""The lesson's own gate: its section's readers and teachers, once its chapter is open."""
	from seminary.seminary import content_release
	from seminary.seminary.guards import may_view_content
	from seminary.seminary.utils import has_course_moderator_role, has_super_access, is_instructor

	row = frappe.db.get_value("Course Lesson", lesson, ["course_sc", "chapter"], as_dict=True)
	if not row or not row.course_sc:
		return False
	if has_super_access() or has_course_moderator_role() or is_instructor(row.course_sc):
		return True
	if not may_view_content(row.course_sc):
		return False
	return not content_release.chapter_locked(row.course_sc, row.chapter)


def _captions(lesson, given):
	"""A lesson's own captions, or a rich-text video's, kept only when readable on this site."""
	if lesson:
		from seminary.seminary.doctype.course_lesson.course_lesson import lesson_captions

		rows = lesson_captions(lesson)
		return [
			{"language": r["language"], "label": r["label"], "file": r["file"], "status": r["status"]}
			for r in rows
		]
	if isinstance(given, str):
		given = frappe.parse_json(given or "[]")
	out = []
	for c in (given or [])[:MAX_CAPTIONS]:
		if not isinstance(c, dict):
			continue
		file = _stored_video(c.get("file") or c.get("src"))
		if not file:
			continue
		out.append(
			{
				"language": str(c.get("language") or c.get("srclang") or "")[:20],
				"label": str(c.get("label") or "")[:80],
				"file": file,
				"status": "Draft" if c.get("status") == "Draft" else "Reviewed",
			}
		)
	return out


def _check(video, lesson):
	if frappe.session.user == "Guest":
		raise frappe.PermissionError
	file = _stored_video(video)
	if not file:
		return None
	if lesson and not _may_watch(lesson):
		raise frappe.PermissionError
	return file


def _title(lesson):
	return frappe.db.get_value("Course Lesson", lesson, "lesson_title") if lesson else None


@frappe.whitelist()
def play(video: str, lesson: str | None = None, captions: str | list | None = None) -> dict:
	"""How to play one video for this viewer: a stream from the provider, or the file itself."""
	provider = _hook("seminary_video_streams")
	if not provider:
		return {"status": "local", "provider": False}
	file = _check(video, lesson)
	if not file:
		return LOCAL
	try:
		result = provider(
			video=file, captions=_captions(lesson, captions), lesson=lesson, title=_title(lesson)
		)
	except Exception:
		frappe.log_error(title="Video stream not available")
		return LOCAL
	return result or LOCAL


@frappe.whitelist(methods=["POST"])
def download(video: str, kind: str, lesson: str | None = None) -> dict:
	"""A link to download a lecture for offline study, or that it is being prepared."""
	if kind not in KINDS:
		frappe.throw(_("Choose video or audio."))
	provider = _hook("seminary_video_downloads")
	file = _check(video, lesson) if provider else None
	if not file:
		return {"status": "unavailable"}
	course = frappe.db.get_value("Course Lesson", lesson, "course_sc") if lesson else None
	name = " - ".join(
		p
		for p in (
			frappe.db.get_value("Course Schedule", course, "course") if course else None,
			_title(lesson),
		)
		if p
	)
	return provider(video=file, kind=kind, lesson=lesson, filename=name or _("Lecture")) or {
		"status": "unavailable"
	}
