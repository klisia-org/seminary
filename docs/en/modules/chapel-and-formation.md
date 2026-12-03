# Chapel and Formation Attendance

Chapel services, how students check in to them, and how chapel and cohort meetings count toward a
program's formation requirements.

## Chapel services

Create each service in Desk → **Chapel**:

- **Chapel Topic or Name**, which is what people see;
- **Starts on** and **Ends on**, and the **Room**;
- the **Chapel Team**: the preacher, worship leaders and others, picked from your contacts;
- a **Description**.

Tick **Confirmed** when the service is set. Only a confirmed chapel goes on the calendar, as a
public event with the chapel team as participants, and only a confirmed chapel takes check-ins.

**Google Calendar.** To publish chapels to the school's shared Google Calendar, tick **Sync chapels
with Google Calendar** in Seminary Settings and choose the **Official Google Calendar**. New chapels then start
with **Sync with Google Calendar** ticked, and each confirmed chapel is pushed to it.

**The Chaplain role** has full access to chapels and chapel attendance and can see rooms. Give it to
whoever plans chapel.

## Checking in

Students check in from their **Program Audit** in the portal, with **Check in** beside their chapel
requirement. Seminary Settings decides when and how:

- **Chapel Check-in Opens Before (mins)** and **Chapel Check-in Closes After (mins)** set the window
  around the service. Set both to 0 to allow check-in at any time.
- **Require check-in code**: students must type the chapel's **Check-in Code**, which you show in the
  service.

**Taking roll instead.** On a confirmed chapel, **Take Roll** (Chaplain, Seminary Manager or Program
Chair) lists the students who have a chapel requirement. Mark each **Present** once the service has
started, or **Excused**, which you can do ahead of time; clear a mark to remove it. **Save Roll**.
Each record keeps its **Method** (*Self check-in* or *Roster*). A student marked Excused who then
checks in becomes Present.

## Formation attendance requirements

Chapel and cohort meetings can be graduation requirements. In the requirement library (Desk →
**Graduation Requirement Item**), choose the **Requirement Type**:

- **Chapel Attendance**: chapel services count;
- **Cohort Meeting Attendance**: meetings of the cohorts in **Counted Cohort Types** count, for
  example *Mentoring Group*. A meeting counts when it was held, falls on or after the student's
  enrollment date, and the leader marked the student present.

Then choose the **Measure**:

- **Count**: attend a number of them, set in **Default Quantity** (for example 8 chapels).
- **Percentage**: attend a share of those held, with the percentage in **Default Quantity** (for
  example 75). **Percentage Over** is the *Whole program* or *Each term*, and **Minimum Held** is how
  many must have been held before the percentage is judged.

Excused never counts as attended. For a percentage, excused occasions and days the student was on
leave are left out of the total, so they neither help nor hurt.

**How the row's status moves:**

- *Count*: **Fulfilled** once the student reaches the number.
- *Percentage over the whole program*: **Fulfilled** while the rate is at or above the target and
  enough have been held; otherwise **In Progress**.
- *Percentage each term*: every completed term with enough occasions is judged. The row is Fulfilled
  when every judged term met the target. A term below it leaves the row In Progress, and only a
  waiver clears it.

A row can go back from Fulfilled when the rate drops; a waived row is never recalculated. The rate
is recalculated whenever attendance is recorded or removed, a chapel or meeting is moved or
cancelled, or a student goes on or returns from leave, and again every night, so a service the
student missed lowers it. Students see it on their audit, for example "82% (target 75%)".
