# The Gradebook: Weights, Due Dates and Feedback

The rules a section's grades follow, and the tools an instructor uses to give feedback and keep
an eye on students. Where grading happens day to day and how grades are sent are in
[Grading](grading.md).

All of these are set per section, on the course's **Assessment** page in the portal (the same
fields are on the section's **Grade Setup** tab in Desk). Copying a section from a template
carries the rules, but not dates, overrides or excuses, which belong to that section's calendar
and students.

## Weights and categories

Each assessment has a **Weight**, its share of the final grade. A row with no weight shares
what's left evenly with the other blank rows.

**Categories** are optional. Add them to group assessments (Quizzes 20%, Papers 50%, Final 30%):

- each category has a **Category** name, a **Code**, a **Weight (%)** and a **Drop Lowest**
  count; the categories total 100%;
- once a section has categories, every assessment that isn't extra credit names its category, and
  its weight becomes a share *of its category*. Five quizzes with no weight each count 20% of
  Quizzes, and adding a sixth needs no arithmetic;
- the assessment table groups rows by category and shows each row's share of the final grade.

**Drop Lowest** removes each student's lowest N scores in the category from their grade, ranked
by percent after any late deduction. Tick **Never Drop** on an assessment that must always count.
Ties drop the one due earlier. At least one row must be left that can be dropped.

**Excusing a student** from one assessment takes it out of their grade entirely. In the gradebook,
use **Excuse** in the cell's menu and give a reason; the cell shows *EX*. An excused row doesn't
use up a drop.

When a row stops counting for a student (dropped or excused), the rows still counting in its
category share its weight. If nothing in a category counts, that category's weight spreads over
the others.

Categories work with points and descriptive scales. Competency-based sections have no weights.

## Due dates, cut-offs and late work

Each assessment has a **Due Date and time**. Open its clock button for the rest:

- **Cut-off Date and Time** — after it, no attempts are started or submitted, and discussion
  replies stop counting toward the grade. A timed attempt started before the cut-off ends at the
  cut-off at the latest. Leave it blank to accept late work at any time.
- **Replies Due Date and Time** — for a discussion with *post before reply* and a reply minimum.
  The due date then applies to the first post, and replies have their own date.
- **No Late Deduction** — this assessment ignores the late policy.

**The late policy** (numeric scales only) is set once for the section:

- **Deduct Points for Late Work** turns it on;
- **Deduction per Interval (%)** and **Interval** (Day or Hour): percentage points of the maximum
  taken off for each day or hour late;
- **Grace Period (minutes)**: work this close after the due date isn't late;
- **Lowest Possible Score (%)**: late deductions never go below this;
- **Deduction per Missing Reply (%)**: for discussions with a replies due date, taken off for each
  reply missing at that date. Replies posted after it don't count.

The raw score is kept, and the deduction is worked out from when the work was submitted and the
student's due date. So moving a due date or adding an override later still gives the right grade.
A late cell shows the deduction beside the score. From the cell's menu you can waive the deduction
or change it for that one submission, with a reason. Send Grades freezes the result.

### One student, different dates

A **due-date override** gives one student different terms on one assessment: a later **Due Date
and Time**, a later **Cut-off**, a later **Replies Due Date**, **Extra Minutes** on a timed quiz or
exam, **Extra Attempts** on a quiz, or **Written Instead of Oral**. It needs a reason. Add one from
the student's cell menu in the gradebook, or from the assessment's clock button. Instructors and
the registrar can create them.

When you mark a student **Excused** on a class meeting, you're offered an override, or an excuse
from the assessment, for anything due that day. Nothing is created unless you confirm.

Students always see their own dates, on their to-do list, the course outline and the lesson.

## Descriptive scales

On a descriptive scale (such as *Exceeds / Meets / Approaching / Beginning*), you grade each
assessment by choosing a level. The course grade is the weighted average of the levels of the
assessments that are graded, so an ungraded assessment is left out rather than counted as the
lowest level. Extra credit doesn't apply. A score that isn't one of the scale's levels is refused.

## The course grade column

The gradebook's last column, **Grade**, shows each student's score and letter:

- before Send Grades, the current grade: what the student sees in **My Status**, with missing work
  counted as 0 and drops and excuses applied. It's refreshed when you save, so it always matches
  what Send Grades will produce;
- after Send Grades, or once a student is failed for absences, the final grade that went to the
  transcript, marked as final.

The section's roster in Desk shows the same grade. Competency-based sections have their own
gradebook and no course grade.

Students can also try **Simulate Grades** on their My Status page to see what scores they'd need.

## Feedback on submitted work

Opening a submission shows it in the page, with no download needed: PDFs, images, Word documents
(`.docx`), text, links and YouTube videos. An old `.doc` file is offered as a download.

Comments can be anchored to the work:

- on a PDF, a comment on a page, or a pin on a spot on the page;
- on an image, a pin on a spot;
- on text, a comment on the words you select;
- on a video, **Comment at current time**, which students can click to jump there;
- or a general comment on the whole submission.

The first time a submission is marked graded, the system records who graded it and when.

## The Students tab

The course page's **Students** tab, for the section's instructors, has one row per student:

- submissions waiting for your feedback, and how many days the oldest has waited;
- the student's last activity in the course: a submission, a discussion reply, SCORM work, or
  being marked present;
- whether they're at risk of failing (their projected grade is below passing);
- their attendance alert.

Use it each week to see who needs feedback and who has gone quiet.
