# Building a Course

How instructors put a course section together in the portal: its outline, when each chapter
opens, what goes into a lesson, lessons shared from the school's library, and who else can see
the course. Assessments are covered in [Grading](grading.md).

## The outline

A section's content is an outline of **chapters**, each holding **lessons**. Use **Add Chapter**
and the lesson form to build it.

To reorder, drag a chapter or lesson, or use the **Move** menu beside its title (it shows on
hover and when you tab to it). A chapter can **Move up** or **Move down**; a lesson can also
**Move to** any other chapter, which puts it at the end of that chapter. After a move the outline
says where the item went and keeps your place on it, so the whole outline can be arranged from
the keyboard. **Edit Chapter** and **Delete Chapter** are buttons on each chapter.

Nothing can be moved into or out of a SCORM chapter, and a reflection lesson stays where it is.

**The course image.** On the course form, choose the image, then drag it (or use the arrow keys)
to pick what the course card shows, and zoom with the slider, the scroll wheel or + and -. The
preview is the card exactly as students see it. The file itself is never changed, so you can
reframe at any time; choosing a new image starts the framing over.

## When chapters open

Each chapter has a **Content Release** setting:

- **Always open** (the default).
- **On a date** — opens at that date and time, in the school's time zone.
- **Days after start** — opens that many days after the section starts. In an open-ended
  (self-paced) section, it counts from the day each student joined.

**Prerequisites.** Use **Add prerequisite** to make a chapter wait for:

- **Complete a chapter** — every lesson of another chapter is complete; or
- **Pass a quiz** — the student's best attempt reaches the quiz's passing percentage, or a
  minimum you set on the row.

Every prerequisite must be met. They can only point to chapters and quizzes in the same section,
and a loop is refused when you save.

What students see: a locked chapter shows greyed out, with its title, its lesson titles and why
it's locked ("Opens Thu 12 Feb, 09:00", "Finish Chapter 2 first"). Its lessons can't be opened
and its activities can't be submitted until it opens. You, other instructors, observers and the
registrar see every chapter, with a badge saying when students get it.

**One student, different timing.** From a student's row you can open a chapter earlier or later
for that student only, or waive its prerequisites, with a reason. This works like a due-date
override and is saved at once.

**Notices.** When a chapter opens, each enrolled student who can now get in is told "Chapter X is
now open". A student still held back by a prerequisite is told once that clears. Untick **Notify
students when a chapter opens** on the section to turn this off.

Copying a section (from a template or a course pack) keeps the release settings. *On a date*
releases move by the gap between the old and the new start date; prerequisites point at the
copied chapters, and any that can't are dropped and listed.

## Lesson content

**Rich text and embeds.** The editor takes headings, lists, tables, quotes, images and embedded
media. An embed asks for a title, which screen-reader users hear. Embeds come only from services
the site trusts; anything else is kept as a plain link.

**Text direction.** Each paragraph, heading, list item, quote and table cell takes the direction
of its own text, so a Hebrew line reads right to left inside English content, and the other way
round.

**Audio and video files.** Upload the formats browsers play: video in mp4, m4v, webm, mov or ogv,
and audio in mp3, m4a, aac, wav, ogg, oga, opus or flac. Other formats, such as mkv or avi, show
only as a download link.

**Upload limits.** Each upload has the site's size limit, shown as *Max N MB* beside the upload
button; a larger file is refused before it uploads. Recordings made in the browser stop at three
minutes. For longer videos, upload a file or link a video service.

**Captions.** A video you upload or record takes captions, one WebVTT (`.vtt`) file per language,
from **Captions** under the video (YouTube and Vimeo videos keep their own captions).

- **Generate captions**, when your site offers it, drafts captions from the speech. Students see
  draft captions labelled as machine-generated. Check them and click **Mark reviewed**; only
  reviewed captions count as captioned in the accessibility check.
- **Edit captions** lists each caption with its time and lets you change the words. To change the
  times, upload a new file. Editing doesn't change a caption's status.
- **Make from captions** turns a caption file into the lesson's transcript, a PDF with the
  lesson title, paragraphs and times. When the captions it came from change, the editor says the
  transcript is out of date and offers to make it again.

**Lesson history.** **History** in the lesson editor lists every saved version of the lesson and
its instructor notes, with who saved it and when. Open one to read it, and **Restore this
version** to load it into the editor; saving the restore makes a new version, so it can be undone
too.

## The school's lesson library

Some lessons belong to the school rather than one term: an orientation, a library skills lesson,
a lesson every section of a course uses. Those live in the **Lesson Library** (portal sidebar).

- **Finding and placing.** Search the library by title, tag or course, preview a lesson, see
  where it's used, and **Add to a chapter**. On the lesson form, **From the library** does the
  same. A library lesson limited to certain courses can only be placed in their sections.
- **Placed, not copied.** A placed lesson shows the library's content. Its quizzes, assignments,
  discussions and grading stay in your section. When the library lesson is edited, the change
  reaches every open section that uses it, and their instructors get one notice a day saying what
  changed.
- **Detach** copies the library content into your section so you can change it; it then stops
  receiving updates. When a section closes, its placed lessons are detached automatically, so the
  archived course keeps what students saw.
- **Who edits.** A library lesson's **maintainers** and the Seminary Manager edit it (**Edit in
  the library**); everyone else can only place it. Use **New library lesson** to start one.
- **Shared questions and quizzes.** A question or quiz can be shared with other courses. The
  pickers for those courses then offer it, and editing a shared question updates every quiz that
  uses it. Past attempts keep the question as it was answered.

**Required lessons.** The Seminary Manager can require a library lesson in every section of the
courses in chosen programs, for chosen terms (or every term from now on), at the start of the
first chapter or the end of the last (Desk → **Library Lesson Requirement**). Each such section
gets the lesson with a *Required by the school* badge. Instructors can't detach, move or delete
it. When the requirement is turned off, the lesson leaves the sections still open, except where a
student has already completed it.

## Importing questions

**Import Questions** on a quiz or exam takes a QTI 1.2 or 2.1 package (`.zip`) or a single `.xml`
file, as exported by Canvas, Blackboard or Brightspace.

- Into a **quiz**: multiple choice, multiple answer and true/false become choice questions; short
  answer and fill-in-the-blank become typed answers with their accepted answers. Points come from
  the package.
- Into an **exam**: essay questions become open questions.
- Anything that doesn't fit (matching, numeric, file upload, or an essay sent to a quiz) is
  listed with the reason and skipped. Images in the package are kept with their questions.

Questions take any number of choices and accepted answers.

## SCORM chapters

A chapter can be a SCORM package: tick **SCORM Package** when adding the chapter and upload the
package. Students play it in the course like any chapter. Where the site isn't set up to play
SCORM, the chapter says so instead.

## External tools in a lesson

When the school has registered an LTI tool, you can add it to a lesson, and grades the tool sends
back come into your gradebook. See [External Tools](../administration/lti-tools.md#adding-a-tool-to-a-course).

## Observers

A supervisor, mentor or visitor can follow a section without teaching it. The registrar adds them
on the section in Desk, in **Observers**: the person, an optional **Until** date and the reason.
An observer sees the published course read-only: its outline, lessons, assessments and
announcements. They never see students: no roster, grades, submissions or discussion posts. Their
access ends on the *Until* date or when the section is cancelled.

To let someone see student work, list them as an instructor in a category with no actions ticked
(see [User Roles](../administration/user-roles.md#what-an-instructor-may-do-on-a-section)).
