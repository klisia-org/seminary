# Student Status, Leave and Holds

Each Program Enrollment has a **Status** that says where the student is in the program, and each
student has **holds** that can stop them registering again. This page covers both, and leaves of
absence.

## Program status

| Status | Meaning |
| --- | --- |
| **Active** | Studying in the program. |
| **Leave of Absence** | Away for a time, expected back. |
| **Withdrawn** | Left the program. |
| **Dismissed** | Removed by the school, usually through discipline. |
| **Graduated** | Completed the program. |
| **Transferred** | Moved to another program or school. |

You never pick the status from the list. It changes through the actions that cause it: **Place on
Leave of Absence** and **Return from Leave** (below), **Separate / Withdraw from Program** (see
[Withdrawal](withdrawal.md)), a dismissal (see [Discipline](discipline.md)), and an approved
graduation request. Each change adds a row to **Status History** with the date it takes effect,
its reason and the record that caused it, so the enrollment keeps its whole story.

Only an Active enrollment counts as active for course enrollment, rosters and reports. The four
statuses that end the program (Withdrawn, Dismissed, Graduated, Transferred) also end any open
graduation request and give the student's academic advisor place back.

## Leave of absence

**Place on Leave of Absence** on the Program Enrollment asks for:

- **Leave Start Date**;
- **Expected Return Date**, if known;
- **Max Return Date**, the date by which the student must be back. A student who doesn't return
  by then may be withdrawn;
- **Reason**.

While on leave:

- the student isn't counted as active, and absences on leave days never count toward any
  course's absence limit, chapel or cohort meeting attendance;
- the student keeps their academic advisor;
- recurring billing can be suspended (next section).

**Return from Leave** makes the enrollment Active again, restarts billing and, if your billing
setup charges a readmission fee for the program, raises it.

### Billing during a leave

Whether a leave stops recurring charges is set on the **Program Level**, so every program at that
level follows the same rule:

- **LOA Billing Suspension Threshold (days)**: a leave longer than this suspends billing. `0`
  means leave never suspends billing.
- **Suspend Monthly Charges**, **Suspend New Academic Term Charges** and **Suspend New Academic
  Year Charges** choose which recurring charges stop.

The enrollment's **Billing Suspended** box shows when billing is suspended. A leave with no
expected return, or one extended past the threshold, is checked daily.

## Holds

Holds are kept on the **Student** record, in its **Student Hold** table. Each hold has a **Hold
Type** (*Disciplinary*, *Financial*, *Academic* or *Administrative*), a **Reason**, who raised it
and when, and the record that raised it, if any.

- **Blocks Re-enrollment.** A hold with this ticked stops a new program enrollment for the
  student. A registrar or Seminary Manager can still go ahead: they see a warning, not an error.
- **Raising and lifting by hand.** Add a row to raise a hold; it records you and today as who
  raised it. To lift one, untick **Active** and save: **Lifted On** and **Lifted By** are filled in
  for you, and the student's standing updates at once. Ticking it again reinstates the hold. Holds
  raised by the system are lifted by the record that resolves them, which also notes that record.
  Don't delete a hold: the history should stay.

Holds are mostly raised for you:

- a disciplinary dismissal raises an active **Disciplinary** hold that blocks re-enrollment;
- an academic suspension recorded with **Record Standing** raises an **Academic** hold (see
  [Academic standing](grading.md#academic-standing)).

The student's **Student Standing** is worked out from their active holds. Withdrawals and
transfers set it for information but don't block anything.

When a student with a disciplinary or academic hold applies again, the application goes to
readmission review, and admitting them lifts those holds (see
[Admissions](admissions.md#returning-students)). Financial and administrative holds stay until
you lift them.
