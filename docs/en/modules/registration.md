# Registration and Term Progress

How students move from one term of a program to the next, how they get into each term's courses,
and how schedule clashes are caught. For sections, seats and payment, see
[Enrollment](enrollment.md); for the courses a program asks for, see [Programs](program.md).

## Moving to the next term

In a **Time-based** program, each student's Program Enrollment records the term of the program
they're on (**Current Term (index)**). It moves forward on its own when grades are sent: when a student's
last grade of an Academic Term is sent, the program's **Advance to next term when** rule decides
whether they move on.

- **At least one course is passed** (the default). A student who failed everything they took that
  term stays where they are.
- **Every course is passed.**
- **The registrar advances.** Nothing moves on its own.

A student moves at most one term per Academic Term, never past the program's last term, and never
backwards on their own. A student with no grades in a term, such as one on leave, stays put.

**Change Term** on the Program Enrollment moves one student up or down by hand. It asks for a
reason, which is kept in the timeline. Use it for a student you let continue after being held
back, for advanced standing, and for every move in a program where the registrar advances.

**When a student is held back** (on the program) decides what happens to their cohort: *Stay in
the current cohort* (the default), or *Remove from the current program cohort*, after which you
place them by hand or with the Cohort Planner.

Self-paced pacing is only for Credits-based programs; a Time-based program refuses it.

## Programs where staff enroll students

Tick **Staff enroll students in courses (no self-enrollment)** on a program when the school, not
the student, puts students into their courses, as in most cohort programs. Its students then
can't enroll themselves on the portal; the portal tells them the school does it.

With that on, you can also tick **Enroll students in their next term's courses when they
advance**. When a student moves to the next term, they are enrolled in that term's courses in the
next Academic Term, in the same way as mandatory-on-enrollment courses (see
[Programs](program.md#auto-enrolling-students-into-courses)). A section that isn't open yet enrolls
them when it opens. Anything that couldn't be done is listed in the **Time-based Enrollment
Gaps** report.

## Bulk Course Enrollment

**Bulk Course Enrollment** (Registrar sidebar) enrolls many students in their term's courses in
one run, and keeps the run as the record of what was done. It works for Time-based programs where
staff enroll students.

1. Choose the **Academic Term** to enroll in and the **Programs**.
2. Narrow the students if you need to: **Student Term** (only students at that term of their
   program) and **Intake Term** (only students who started in that term; choose the term you're
   enrolling to pick new students).
3. **Get Students** lists the active students. Students with a hold are flagged; untick anyone who
   shouldn't be enrolled.
4. **Get Courses** lists every course the included students' term expects, with the open sections
   of each and the seats left. Pick a section for each course, or split the students between
   sections, and untick a course you don't want to enroll now. When your school charges for
   courses, each row shows what one student would be charged.
5. **Enroll**. The run works in the background, one student at a time.

The **Results** table shows each student and course as *Enrolled*, *Awaiting Payment*,
*Waitlisted*, *Skipped* (already enrolled or passed) or *Failed*, with the reason.
Prerequisites, capacity and the waitlist, and payment rules apply as they do for a single
enrollment. Running it again retries only the failed rows and the ones that never ran.

## Schedule conflicts

The system warns about a student taking two sections that meet at the same time, but never
blocks it. Draft, unpaid and waitlisted enrollments count, because each holds a place on the
student's calendar. Back-to-back meetings and online meetings with no set time never clash.

- On the portal, the section card shows **Schedule overlap**, and enrolling asks the student to
  confirm.
- On a Course Enrollment Individual in Desk, saving asks you to **Proceed Anyway** or cancel.
- The **Student Schedule Conflicts** report lists every clash, one row per enrollment, and flags
  the clashes where either side is already on a roster. Tick rows and **Resolve Selected**: a
  draft is deleted, an unpaid seat is released (which moves the waitlist up), and an enrollment
  that is submitted, waitlisted or paid goes to a prefilled Withdrawal Request, so its record is
  kept.
