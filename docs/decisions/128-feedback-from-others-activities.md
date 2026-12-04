# 128 — Feedback from others: 360-style activities

**Date:** 2026-12-04
**Status:** Accepted 2026-12-04; implemented 2026-12-04
**Amends:** 111 and 124 §4 (Application Question gains `used_for`, and pickers filter on it)
**Related:** 054 (internship supervisor evaluations), 065 (CBE evaluators), 079 (competency work in
the outline), 082 (due dates), 095 (rubrics), 111 (question pool), 120 (peer review), 124
(applicant references), 127 (My Schedule)

## Context

Every course activity is graded on what the student hands in. Competency-based programs, and
formation generally, need other voices: a pastor, a ministry supervisor, church members, a
classmate, as in a workplace 360. Today an instructor collects them by email, and the answers
stay outside the course. 124 solved the same shape for applications: the applicant names people,
they answer through a link without an account, and staff read what the applicant cannot. 054
covers one assigned site supervisor with an account, not several people the student chooses.

## Decision

1. **Feedback Activity** is a new course activity beside Assignment, Discussion and Oral
   Activity, copied with the course template and mapped to competencies like the others (079):
   - `instructions` for the student and `contact_intro` shown to contacts;
   - `questions`: Application Questions (111) with *Required* and *Order*, no Table sections,
     as in 124 §4. Application Question gains `used_for` (*Application*, *Reference*,
     *Feedback*), and each picker offers only its own: the application form, a program's
     reference questions, and this activity. A migration sets *Reference* on questions linked
     from a program's reference questions, and *Application* on the rest;
   - `rubric` (095, optional): contacts pick a level per criterion, without points;
   - `contact_roles`: a role (e.g. *Ministry supervisor*, *Church member*, *Classmate*), a
     description, and a minimum and maximum;
   - `self_rating` (Check): the student answers the same form about themselves;
   - `grading`: *Graded*, *Complete/Incomplete* or *Not graded*.
2. **Dates per section.** Contacts are named by the activity's due date (082). The instructor sets
   `feedback_closes_on` on the section's assessment row, as 120 keeps its close dates. Every link
   expires then. Contacts are reminded a few days before.
3. **The student names contacts.** On the activity page the student fills the self-rating first
   when it is on, then adds contacts (name, email, role, relation) within each role's limits and
   sends. Each contact becomes a **Feedback Request**: the student's submission, the contact's
   details, role, status (*Requested*, *Received*, *Declined*, *Expired*, *Cancelled*), dates,
   answers and levels. The student sees each request's status, never its content. Until the
   close date they can fix an email, which sends a new link, or replace a contact.
4. **Link, no account.** The contact page and token follow 124 §3; its token helpers move to one
   module both use. The page names the student, course and role, says the answers go to the
   instructor and not to the student, and offers *Decline*.
5. **Instructor view.** Per student: the self-rating beside the others, grouped by role, with
   each rubric criterion's levels side by side and every answer named. Per section: each
   student's received count against the role minimums. The instructor can extend one student's
   close date, *Record Received* for feedback given by phone or on paper, or cancel a request.
6. **Grade and debrief.** The instructor grades per `grading`. In a competency section the
   evaluator records levels through the existing grading panel; contacts are evidence, never
   evaluators (065 §4). Apart from the grade, the instructor records the debrief: *Written*,
   *Call* or *Meeting*, a date, a place or link, comments to the student and private notes. A
   planned call or meeting shows on the student's My Schedule (127).
7. **Who reads answers:** the section's instructors and the student's CBE evaluators only. Not
   the student, and not observers (105).

## Consequences

- Schools gather formation evidence from people around the student inside the course, and the
  instructor decides what reaches the student.
- Contacts need only an email address. A contact without one is handled by *Record Received*.
- Contacts' details are entered by students, so they are personal data of outsiders and follow
  the school's retention rules with the submission.
- A school wanting the same form every term builds it once in the template.
- Answers are never anonymous to the instructor, so honest feedback depends on that trust.

**Rejected:**
- A mirror question doctype for feedback. The pool, answer types and rendering are the same,
  and one qualifier keeps the lists apart without a second copy.
- Reusing Reference Request. It belongs to an applicant and counts toward application
  completeness. Only its token pattern is shared.
- Contacts as CBE evaluators. Evaluators are people the school may pay (065 §4); outside voices
  are evidence the evaluator weighs.
- Showing students their contacts' answers. Contacts speak more freely to the instructor, who
  passes on what helps in the debrief.

## Found in implementation

- **Instructors add feedback questions.** The pool starts with none, so the activity form lets an
  instructor write a question into the shared list, marked *Feedback*. Application and reference
  questions stay with the registrars.
- **Not graded** excuses the student's gradebook cell, with the reason *Not graded*, once the
  instructor marks the activity done, so it never counts and never blocks sending grades.
- **No close date, no sending.** A student can't send requests until the section's close date is
  set. Contacts get one reminder, three days before it.
- **Token helpers** live in `link_tokens`, which references now use too.
- **Course packs** carry the roles and each question's text. An import links the site's feedback
  question with the same text and answer type, or creates one.
- **Not built:** attaching a file when recording feedback given another way (the endpoint takes
  one; the page asks only for a note).
