# Competency-Based Education

In a competency-based program, each course is an outcome made of **competencies**, and students
are judged on each competency, dimension by dimension, by their instructors, their mentors and
themselves. This page explains how a program is set up for it, and then how instructors and mentors
work in a competency-based section.

## Setting up: the scale and its dimensions

Everything starts from a **Grading Scale** of type *Competency-based education*. Its intervals are
the proficiency levels (for example *Beginning, Developing, Proficient, Exemplary*), each with its
pass or fail. Its **Dimensions** are the aspects every competency is judged on, such as
*Knowledge*, *Character* and *Skill*. Each dimension has a name, a **code**, an optional icon, an
order and a description.

A dimension's code is what every grade and result stores. Once records use it, the code can't be
renamed or removed; the name can be changed at any time.

## Setting up: course competencies

A competency-based course lists its competencies in Desk → **Course Competency**:

- **Competency Code**, **Competency Name** and **Sequence**;
- **Statement**, what the competency is;
- **Dimensions**, one row per dimension of the course's scale, with how it is demonstrated for this
  competency, and an optional weight in the competency's verdict.

The course's description is its outcome statement; there's no second field for it. The **Course
Competency Coverage** report lists competency-based courses with the gaps that would stop them
being assessed.

## Setting up: the competency framework

A **Competency Framework** holds the school's choices, once, for every program that uses it. It
has a **Status** (Draft, Active, Retired) and can **Supersede** an earlier framework, so changes
are versioned.

- **Grading Scale** — the competency scale above.
- **Evaluators** — who judges. Each row names an **Instructor Category** (a faculty mentor, a
  personal mentor, a vocational mentor…) and where that evaluator comes from: the section's
  instructors, or the student's own mentors (through their cohort). Tick whether they **Grade
  Activities**, **Give Competency Verdict** and are **Required**, and give their **Weight**.
- **Self-assessment** — whether students assess themselves **at Program Level** and **in
  Courses**, and **When** (start of course, end of course, end of each competency…), whether it
  **Counts Toward the Verdict** and with what weight, and when mentors and students see each
  other's assessments.
- **Activity Grading Mode** — one grade per activity, one per evaluator, or one per evaluator per
  dimension. **Require All Evaluators Before Sending Grades** blocks Send Grades until every
  required evaluator has graded.
- **The verdict** — **Verdict Source** (final assessments, activity grades or both),
  **Aggregation Method** (average, sum, weighted average, highest, lowest, or the instructor of
  record decides), **Include Self-Assessment in the Verdict** and **Rounding**.
- **Content Release Mode** — whether a chapter waits for the previous competency's self-assessment
  (closed, or readable with its activities locked), and **Notify Mentors After (Days)** when a
  student stalls on a self-assessment. **Allow Instructors to Override** lets a section choose its
  own mode.
- **Development plan** — **Require a Development Plan** at the end of each course, whether it
  **Blocks Course Completion**, and the **Standard Questions** every plan asks.
- **Default Pacing Mode** (cohort-paced or self-paced) and **Calculate a GPA** (off by default).

**Binding a program.** Choose the framework on the program. That makes it a competency-based
program: its courses must have competency-based scales, and a self-paced program can run
open-ended sections, where each student works until they reach competency.

## Teaching: the outline

When a competency-based section is created, its outline is built from the course's competencies:
one chapter per competency, already linked to it, with the reflection lessons the framework calls
for (a starting self-assessment, a final one, the development plan). These generated lessons are
marked: you can rename them and add text around them, but not delete or move them, or remove their
block.

Students see each competency's statement and dimensions in its chapter. Depending on the
framework, a chapter may stay closed, or its activities locked, until the student has self-assessed
the previous competency.

Each assessment names the competency it demonstrates. On the course's **Assessment** page you can
also set how much an assessment counts toward each dimension (a reading response is mostly
knowledge, a field report mostly skill) and which evaluators grade which dimensions. A cell switched
off is *not applicable*, not missing. Competency sections have no percentage weights.

## Teaching: grading and verdicts

**Grading activities.** On a submission, choose a level for the activity, or for each dimension,
depending on the grading mode. The level is the grade; there's no score box.

**The Competency Review tab.** On the course page, **Competency Review** shows the students you may
see on the left and the selected student's review on the right: for each competency, each dimension
as a strip of levels marking the student's starting and final self-assessments and each evaluator's
judgement. Record activity grades and your competency assessment from there.

**The gradebook's Assessments review tab** lists every student and competency-mapped assessment,
with when it was submitted (and a link to it) and a column per evaluator showing the level given.
It's read-only.

**The verdict.** Each competency's result is worked out per dimension: the weighted average of the
assessments, then any edit by an evaluator with authority, then rounding. An edit needs a reason and
keeps the computed value beside it. The instructor of record can override the overall result, also
with a reason.

**Sending grades.** When the section is in Grading, **Send Grades** on the competency page checks
that every assessment is graded by every required evaluator and that any required development plan
is in, and names what's missing. In an open-ended (self-paced) section, **Send Selected Grades**
finalises chosen students and leaves the section open for the rest.

## Mentors

A mentor reaches a section through their mentees. A mentor sees the outline, lessons and
assignments, and only their own mentees' submissions and progress, and grades only where their
evaluator row allows. They don't edit the outline, see the roster or take attendance, and they
can't send grades.

Mentors find their work under **Competency Assessments Due** on their Faculty Worklist. The
**Program Enrollments by Mentor** report lists who mentors whom.

**Development plans.** At the end of a course the student writes a development plan: a look back
on the course and goals, guided by the framework's standard questions. The mentor reads it and
gives feedback. Across courses, the student's **Development Plans** page shows every answer to each
question in order, goals by competency and dimension, and the student's **development notes**: a
journal anchored to a plan, a competency or a dimension. Notes aren't private; the student's
mentors can read them. Mentors open a mentee's plans from their worklist.
