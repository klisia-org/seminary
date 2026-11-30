# 102c — Captions stay editable, and a transcript can be made from them

**Date:** 2026-11-30
**Status:** Accepted 2026-11-30
**Amends:** 102 §6 (captions and the transcript file)
**Related:** 104 (tagged PDFs), 109 (rich content and media)

## Context

102 §6 lets an instructor upload caption files, or add drafts generated from the video's speech,
and mark a draft reviewed. After that, the only way to fix a word is to download the file, edit it
and upload it again. Instructors find small mistakes after review all the time. The transcript is a
separate upload, so a school that has good captions still has to produce the transcript by hand.

## Decision

1. **Any caption row can be edited in the lesson editor, draft or reviewed,** by anyone who may
   edit the lesson. An Edit button opens the cues in a list: each cue's time is shown and its text
   is editable. Timings are not edited here; a file with wrong timings is re-uploaded.
2. **Saving writes a new caption file** and points the row at it. Editing doesn't change the row's
   status: a draft stays a draft until someone marks it reviewed. A stream that carries the
   captions picks up the new file, because it compares the files' contents.
3. **Captions translated from the edited file are not redone.** They may have been edited too, and
   redoing them would overwrite that.
4. **"Make transcript from captions"** sits next to the transcript upload. It takes one caption
   row, by default the first reviewed one, and makes a tagged PDF through
   `seminary.pdf.render` (104): the lesson title as its heading, then the cues joined into
   paragraphs, a new paragraph starting after a pause of two seconds or more, each opening with
   its time (`12:04`). It replaces the lesson's transcript after a confirmation. Students download
   it where they download the transcript now.
5. **The transcript isn't kept in sync, but the editor says when it is out of date.** The lesson
   records which caption file a made transcript came from. When that file is no longer one of the
   lesson's captions, because it was edited or removed, the editor shows that the transcript is
   out of date and offers to make it again. An uploaded transcript records nothing and shows no
   such notice.

## Consequences

- Fixing a word takes seconds, without leaving the editor.
- One source, the captions, gives both the captions and the transcript. The instructor decides
  when the transcript is redone, and is told when it has fallen behind.
- Course Lesson gains one hidden field, `transcript_source`, set only by making a transcript.
- Each edit leaves the previous caption file behind, as replacing any upload does.
