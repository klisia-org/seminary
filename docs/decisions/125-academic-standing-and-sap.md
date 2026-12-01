# 125 — Academic standing and satisfactory academic progress

**Date:** 2026-11-30
**Status:** Accepted 2026-11-30; implemented 2026-11-30
**Delivers:** SIS-GRD-05 (Yes), SIS-AID-02 (Yes)
**Related:** 033 (holds), 084 (term advancement), 115 (catalog years), 119 (final grades)

## Context

`Student.student_standing` offers *Probation*, but nothing sets it. The label is derived from holds
and is per student, which suits discipline but not grades: a student in two programs can be on
probation in one only. GPA is recalculated whenever a grade is sent or changed, but schools have no
rules to compare it against and no record of standing decisions by term. Satisfactory academic
progress (SAP) for aid varies by scholarship: each sets its own minimum GPA and credits per term.
tamias and oikonomos store those thresholds but each works out the GPA and term credits itself from
seminary's tables, so the two can disagree.

## Decision

1. **Standing rules live on the Program**, so the catalog year fixes them (115): minimum
   cumulative GPA, minimum term GPA, and the number of terms on probation before suspension. A
   blank rule is not checked. SAP rules stay on each scholarship (§6).
2. **Standing is per Program Enrollment.** `Student.student_standing` stays per student for holds
   and discipline, which alert on or block new enrollments (033).
3. **The system flags and staff decide.** Each GPA recalculation re-evaluates the enrollment:
   after Send Grades, a grade change, a finished incomplete, a withdrawal or an import. The term GPA
   is worked out from the rows of that `academic_term` and is not stored.
   - **In an open term,** grades sent so far that break a rule flag *Probation risk*, or
     *Suspension risk* for a student already on probation. Staff can act before the term ends.
   - **When the term closes** (the student has no ungraded seat in a dated section of it, as in
     084), the flag becomes *Probation due*, *Suspension due* or, for a student coming off
     probation, *Good standing due*.
   - The registrar and the student's active mentors are notified when a flag is set.
4. **An `Academic Standing` record holds each decision.** It records the enrollment, term, standing
   (Good Standing, Probation, Suspension), the GPA and credit figures it was based on, who
   decided and a note for the student. A confirmed suspension adds an Academic hold, which already
   blocks re-enrollment (033). Recording Good Standing or Probation afterwards reinstates the
   student and lifts the hold. A grade change in a decided term reflags the enrollment. It never
   rewrites a decision.
5. **Seminary owns the progress figures.**
   `seminary.academic_standing.get_academic_progress(program_enrollment, academic_term=None)`
   returns the figures for that enrollment and term:
   - cumulative and term GPA;
   - credits enrolled, attempted and earned in the term, and total credits earned;
   - the latest confirmed standing and any open flag.
6. **Billing apps ask with their own thresholds.**
   `check_academic_progress(program_enrollment, min_gpa=None, min_credits_per_term=None, min_credits_total=None, academic_term=None)`
   compares those figures with the thresholds the billing app passes in. It returns pass or fail
   and a reason for each threshold missed. tamias and oikonomos pass each scholarship's own
   thresholds. They use it to check eligibility, to review retention at term close, and for
   mid-term at-risk lists. They stop reading seminary's tables directly.
   - Credits per term count enrolled credits while the term is open and earned credits once it
     closes, so a dropped or failed course counts against the student.
   - Decisions on aid stay in the billing app.

## Consequences

- Advisors see at-risk students mid-term instead of after grades are final.
- Standing history per term survives grade changes, for appeals and accreditor review.
- tamias and oikonomos give the same answer for the same student. Each keeps its per-scholarship
  thresholds, and each replaces its own GPA and credit queries with one call.
- Students on the same Program but different catalog years can be held to different thresholds.

**Rejected:**
- Applying probation and suspension automatically. Rules miss context such as a medical leave,
  and appeals need a person anyway.
- One SAP status per enrollment. Scholarships set different thresholds, so a single status would
  be wrong for some of them.
- SAP in tamias. Its inputs are academic, and oikonomos schools would lose it.
