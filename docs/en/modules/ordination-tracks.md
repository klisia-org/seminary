# Ordination Tracks

Many students study for ordination in their denomination at the same time as
they earn a degree. Each denomination sets its own requirements: courses such
as polity or the denomination's history, and steps such as an endorsement
letter, a candidacy interview or a council. An **Ordination Track** holds one
denomination's requirements. You define it once, declare it on a student's
program enrollment, and follow it in the Program Audit beside the degree
requirements.

## Overview

| What | Where | Who |
| --- | --- | --- |
| The denomination's courses and steps | **Ordination Track** | Seminary Manager |
| Which track a student follows | **Program Enrollment → Ordination Tracks** | Registrar, Seminary Manager, Program Chair |
| Each student's progress | **Program Audit** (Desk and the student portal) | Staff and the student |
| Who is on each track | **Ordination Tracks** report | Registrar, Seminary Manager, Program Chair |

A track belongs to no program. The same track serves a student in the MDiv,
in an MA or in a certificate, and it doesn't change when the program moves to
a new catalog year.

By default a track **doesn't affect graduation**. The student can graduate
whether or not the track is finished. A school run by a denomination can make
its own track required for graduation (see
[Requiring a track for graduation](#requiring-a-track-for-graduation)).

## Setting up a track

Before you start:

- Add the denomination as a **Partner Organization** with the partner type
  **Denomination**.
- Add each step to the **Graduation Requirement Item** library if it isn't
  there yet. Most ordination steps are a *Manual Verification* (an interview,
  a council's minutes) or a *Linked Document* (a recommendation letter). See
  [Graduation Requirements](graduation-requirements.md).

Then open **Ordination Track** (Seminary Setup → Ordination Track) and create
one:

1. **Track Name**, for example *United Methodist Ordination*.
2. **Denomination**: the Partner Organization.
3. **Courses**: each course the denomination requires.
4. **Steps**: each requirement item, with a **Quantity** for a Manual
   Verification that's needed more than once (for example two endorsement
   letters).
5. Leave **Active** on so staff can declare it.

A course counts as met when it counts as passed for the student's
enrollment. That includes a course passed here, transfer credit, a placed-out
course, a course waiver and an approved substitution. Track courses add
nothing to the degree's credits. If the course is also part of the program,
it counts for both.

Changes to a track reach every student on it: a new step is added to each
of their enrollments, and a removed step is taken off unless the student has
already fulfilled it or had it waived.

To stop new declarations, turn **Active** off. Students already on the track
keep it.

## Declaring a track for a student

Open the student's **Program Enrollment**. In **Emphases and Ordination**, add
a row to **Ordination Tracks** and pick the track. **Declared** defaults to
today. Save.

Each step of the track becomes a row in the enrollment's **Graduation
Requirements**, marked with the track's name. You work these rows like any
other requirement: mark them fulfilled, attach evidence, start a
recommendation letter or waive them. If the program already requires the same
item, the student has one row and it serves both.

Students can't declare a track themselves in the portal, because some
denominations and schools have their own entry requirements for ordination.

### When the track is completed

**Status** moves to **Completed** by itself when every course and every step
of the track is met. It moves back to **Active** if something stops being
met. You only ever set **Dropped** by hand.

### Changing denomination

A student who changes denomination keeps a record of both:

1. Set the old track's **Status** to **Dropped**. **Dropped** is filled in with
   today's date.
2. Add a row for the new track.
3. Save.

The old track's unfinished steps are removed. Steps already fulfilled or
waived stay on the enrollment as history and no longer count toward
anything, so the evidence is still there if the student returns to the
track.

## What the Program Audit shows

Each declared track adds an **Ordination** section to the Program Audit, under
the degree requirements, in Desk and in the student portal. It lists:

- each course of the track, with its grade and status;
- each step, with its status;
- the denomination, whether the track is required for graduation, and
  whether it's completed.

The track's steps also appear in the **Graduation Requirements** table, with
*Ordination: <track>* under their name, so the student can upload evidence or
start a letter from there.

## Requiring a track for graduation

Turn on **Required for Graduation** on the track only when the school requires
it of every student on that track, usually because the school is run by that
denomination. Other tracks the school hosts stay off.

When it's on:

- the track's steps are mandatory and block the Graduation Request until they
  are fulfilled or waived;
- the track's courses must be met before the student becomes a graduation
  candidate. Courses still in progress count when the program lets students
  apply in their final courses;
- the Program Audit lists what's missing among the reasons the student isn't
  eligible yet.

Turning it on or off updates every enrollment on the track.

## The Ordination Tracks report

**Ordination Tracks** (Registrar workspace) lists every declaration with the
student, program, track, denomination, status, the dates declared and
dropped, and **Courses Met** and **Steps Met** (for example *2 of 3*). Filter by
track, denomination, program or status. It shows active enrollments unless you
tick **Include Inactive Enrollments**.

## Quick reference

| I want to… | Do this |
| --- | --- |
| Define a denomination's requirements | Create an **Ordination Track** with its courses and steps |
| Put a student on a track | Program Enrollment → Ordination Tracks → add a row |
| Move a student to another denomination | Set the old row to Dropped, add the new track |
| Make a track count for graduation | Turn on **Required for Graduation** on the track |
| See who is on each track | **Ordination Tracks** report |
| Excuse a student from one step | Waive the step's row in the enrollment's Graduation Requirements |

## Related

- [Graduation Requirements](graduation-requirements.md)
- [Program](program.md)
- [Graduation Request](graduation-request.md)
