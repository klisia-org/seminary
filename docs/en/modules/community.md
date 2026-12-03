# Community

Community is where students, alumni and invited guests meet in small groups called **cohorts**.
Members post, pray, read the Bible together and meet, and mentors walk with them over time. Staff
set the rules for each kind of cohort in Desk; leaders and members do most of the daily work in the
portal, under **Community** and **Reading Plans**.

## Cohorts and cohort types

A **Cohort** is one group: a mentoring group, a formation group, a faculty development group. Each
cohort has a **Cohort Name**, a **Cohort Type**, a **Leader** and a **Status** (*Active* or
*Archived*). In Desk, the cohort settings are under **Community** in the sidebar.

A **Cohort Type** is the policy for every cohort of that kind. You set a rule once on the type, and
it applies to every cohort and membership of that type. The main settings are:

- **Category**: what binds the cohort.
  - *Paced Program*: a stage of a time-based program. Needs a **Program**.
  - *Throughout Program*: runs from enrollment to graduation. Needs a **Program** or a **Program
    Tier**.
  - *Course scoped*: formed by a course (see below).
  - *Unrestricted*: no lifecycle at all. Use it for alumni groups and anything made by hand.
- **Leader Eligibility**: who may lead. *Anyone*, *Instructor*, *Alumnus of the bound program or
  level*, *Any alumnus* or *Staff*. It is checked each time someone is made a leader.
- **Cohorts Per Member**: how many cohorts of this type one person may be in at once. A cohort and
  the groups split from it count as one. `0` means any number.
- **Default Max Size**: a healthy group size. Going past it warns; it does not refuse.
- **Allow Self-Split**: leaders may split a cohort into two.
- **Remove Separated Students** (program categories): when a student withdraws, transfers or is
  dismissed, their membership is closed. Leave it off to let the leader decide.
- **When a Cohort Is Archived**: whether archiving also ends the members' place in it. Usually
  *Follow the category*.
- **Is Active**: untick it to stop new cohorts of this type. Existing cohorts keep working.

For alumni-led types, two more settings appear:

- **Alumni May Start Their Own Cohort**: an eligible alumnus can press **Start a group** on their
  alumni home page and lead what they start, with no staff set-up.
- **Portal Size Limit**: a hard ceiling for those groups, counting members and unanswered
  invitations together. Unlike **Default Max Size**, it refuses.

### Cohorts formed by a course

For formation courses, tick **Forms Community Cohorts** on the **Course** and choose its **Cohort
Type** (a *Course scoped* type). Several courses in a sequence can share one type.

After the course's student groups are made, the instructor opens **Configure Student Groups** in the
portal. The **Community Cohort** section turns each student group into a cohort:

1. Choose **Include instructor as leader of each cohort**, or pick a student from each group as
   **Cohort leader**.
2. Press **Create Community Cohort from Student Group**, then **Create Cohorts**.

**Separate groups by gender** is offered when the groups are first created. Once cohorts exist,
they are managed on their own; later changes to the student groups do not reach them. With
**Persists Across Courses** ticked on the type, students keep their cohort in the next course of
the sequence. **Students not in a cohort** lists anyone left over, with **Assign to cohort…** to
place them.

## Members, leaders and mentors

Each person in a cohort has a **Cohort Membership**. Open it from the cohort's **Memberships**
button. A membership records:

- **Person** and **Role**: *Member* or *Mentor*;
- **Is Leader**: whether this person runs the cohort;
- **Invite Status**: *Invited*, *Active*, *Left* or *Removed*. **Active** follows from it;
- **Joined On** and **Left On**.

Leading and mentoring are separate. A leader runs the cohort: invites, splits, moderates and
schedules meetings. A mentor walks with the members. The leader named on a new cohort is added as
both.

**Co-mentoring.** A cohort can have several mentors, and several leaders, at the same time. Add a
membership for each one. To rotate mentors, close the old mentor's membership and open a new one;
no student membership changes.

**Ending a mentorship.** Nothing ends a mentorship on its own. When it ends, the leader or staff set
**Invite Status** to *Left* (or *Removed*) and set **Left On** to the date it ended. If you leave
the date empty, today is used. Don't delete the row: it is the history.

**Mentors on the enrollment.** The **Program Enrollment** shows the student's **Cohort Mentors**,
taken live from their cohort. To change them, change the cohort. The **Mentors** table below is
only for a student no cohort supplies a mentor for.

**Being a mentor gives no access to grades.** A cohort mentor sees the cohort's posts and meeting
attendance. Reading a student's academic record, notes or competency work is granted by the program,
not by the cohort.

### In the portal

A leader opens the cohort's members from its row in Community. From there they can:

- **Invite** someone, by searching the alumni directory, or by name and email for someone who is not
  in it. The person gets a portal notice and an email and accepts in Community. A guest with no
  account, such as a pastor the alumni mentor, gets a light account that sees only Community and
  Reading Plans. **Re-send** and **Copy** help when an invitation goes astray.
- **Make leader**, to hand leadership to another member.
- **Split cohort**, when the type allows it. The new cohort stays in the same family, and the
  original leader keeps oversight of it.

To archive a cohort, set its **Status** to *Archived* in Desk.

### Watching for problems

The **Cohorts Needing Attention** report lists cohorts with **No active leader**, a **Leader is no
longer an active instructor**, a **Member on leave of absence**, and students of a plannable type
still **Waiting for a cohort**.

## Planning mentoring groups

The **Cohort Planner** places many students with mentors in one reviewed batch. Nothing is placed
automatically: the planner proposes, a person adjusts, and nothing is saved until they press
**Create Cohorts**. It is open to the Seminary Manager, Registrar and Program Chair, and to the chair
of the mentoring unit.

### Set-up

1. **The mentor pool.** Create an **Academic Unit** with **Unit Type** *Mentoring Department*. Give
   each mentor an **Academic Unit Membership** in it with the **Program Cohort Mentorship**
   capability, and set **Max Students** to how many students they can carry. See
   [Academic Units](academic-units.md).
2. **The cohort type.** On a *Paced Program* or *Throughout Program* type, under **Bulk Planning**:
   - tick **May Be Planned in Bulk**;
   - set **Mentor Unit** to the mentoring department;
   - set **Minimum Planned Cohort Size** and **Maximum Planned Cohort Size**;
   - add **Matching Rules**, if any. *Match student and mentor gender* is a filter; *Mentor closest
     to the student* is a ranking. Rankings apply in the order listed. With no rules, the planner
     only balances group sizes.
3. **Required data.** A matching rule can be chosen only when the detail it reads is marked
   **Required** in **Mandatory Personal Field**. Distances show in the **Distance Unit** set in
   Seminary Settings.

The type's form shows how many mentors and students are missing the data a rule needs. Missing
mentor data stops the rule working; missing student data leaves that student unplaced.

### Running a plan

Press **Open Cohort Planner** on the cohort type, or open **Cohort Planner** from the search bar.

1. **What to Plan.** Choose the **Cohort Type**. Then choose the **Students**: *All*, *Never in this
   cohort type* (first placement) or *No longer in this cohort type* (someone who has lost a
   mentor). Students who already have an active cohort of this type are never offered.
2. **Mentors.** Untick any mentor to leave them out of this run only, such as someone on
   sabbatical.
3. **Matching Rules for This Run.** Adjust the rules for this run. Your changes are not saved to the
   type.
4. Press **Match Students and Mentors**.

### Reviewing and applying

**Proposed Cohorts** shows one group per mentor, with an editable name (students will see it), the
mentor's free places and the group size. Each student has a short note explaining the choice, such
as how far away the mentor is and how far the next one is. Groups below the minimum are flagged.

- Drag students between groups, or out of the plan. Breaking a rule warns but is allowed.
- **Add a Cohort** to open another group.
- **Not Placed** lists students the rules could not match, with the reason. Leaving them unplaced is
  fine; they are offered again next time.

Press **Create Cohorts**. All the cohorts are created together, or none are. If something changed
since you matched (a mentor left the pool, or a student was placed elsewhere), nothing is created and
the planner says what moved. A mentor taken past **Max Students** is allowed, and you are told to
confirm the exception with them. Each membership's **Placed By** records whether the rules or a
person made the pairing.

The plan is not saved while you work: refreshing the page loses your changes.

## Channels and posts

### Channels

A **Cohort Channel** is a topic area such as *Prayer*, *Discipleship* or *Missions*. Its **Channel
Kind** decides how posts look:

- **Sermon Lab** posts need a **YouTube link**. Members comment at a moment in the video, and
  clicking a comment jumps there.
- **Exegetical Insight** posts are tied to Bible passages.
- **Prayer** posts can be marked answered (below).
- Other channels are plain discussion.

Each **Cohort Type** lists its **Channels**, and its cohorts offer only those. A new type starts with
the channels ticked **Default for new cohort types**. This is how a faculty cohort gets channels
that students never see: members only see posts in channels one of their own cohorts offers.

### Who can see a post

When posting, members choose **Who can see this**:

- **Cohort only**: members of the cohort.
- **Whole community**: everyone in a cohort that offers the channel.
- **Mentors in this cohort**: the mentors of the cohort and of the groups split from it. Only staff
  and the cohort's leaders see this choice.
- **One person**: someone the author can reach in their cohorts.
- **Only me**: a private note or journal entry.

Any reply can be marked **Private — only the author and leaders will see this**.

### Reactions and prayer

Each channel lists the **Reactions** offered on it, from the **Cohort Reaction Type** catalog
(*Like*, *Amen*, *Pray*, *Insightful* to start). Each reaction shows its count and who reacted.

A reaction with **Reacting also saves the post** ticked, such as *Pray*, also saves the post. In
**Saved**, prayer requests show under **Praying for** until answered, then under **Answered**. When
the author presses **Mark answered** and shares how it was answered, everyone who prayed is told by
portal notice and email.

### Passages and topics

Posts can carry **Scripture** references and **Topics**. The **Passage** filter finds every post
touching a book, chapter or reference, across all channels.

### Moderation

Any member can **Report** a post or comment. Leaders and staff see open reports under
**Moderation** and can **Pin**, **Block** or dismiss. Staff can also review **Cohort Content Flag**
in Desk. Private posts and private replies stay out of moderation. Leaders can also **Announce** to
the leaders of cohorts they oversee.

## Cohort meetings

Only a cohort's leader schedules, moves or cancels its meetings. Members see their cohorts'
meetings from the cohort's row in Community, under **Meetings**.

**Schedule a meeting** offers two ways. Every member sees the times in their own time zone.

- **Ask members**: offer several times and set when the poll closes. Members answer **Yes**, **If
  need be** or **No**. Each time shows the leader which members have a class then. Members who have
  not answered are reminded 24 hours before the poll closes, and the leader is told when it closes.
  The leader then picks a time.
- **Set the time**: once, or repeating **Every week**, **Every two weeks** or **Every month**, until
  a date or for a number of times. Each meeting in a series can be moved or cancelled on its own, or
  **Cancel the rest** ends the series.

A meeting is **Online** with the leader's own link, or **In person** with an address or room. If the
type ticks **Meetings may use a school meeting account**, the leader can choose **Use a school
meeting account** and the link is created for them. A clash with another meeting on the account
stops it.

**Invites and reminders.** Scheduling, moving or cancelling sends each member a portal notice and an
email with a calendar invite. Reminders follow the type's **Meeting reminders** (new types remind
24 and 1 hours before; no rows means no reminders).

**Calendar feed.** If the type ticks **Cohorts have a calendar feed**, members can **Subscribe** to
their cohort's meetings in their own calendar. Anyone holding the feed link can read the meetings and
their links, so share it with care.

**Attendance.** Once a meeting has started, the leader marks each member **Present**, **Absent** or
**Excused**. The leader and the cohort's mentors see everyone's attendance; members see their own.
It does not touch class attendance or grades. A graduation requirement of type **Cohort Meeting
Attendance** does read these marks; see [Chapel and Formation](chapel-and-formation.md).

## Reading plans

A **Reading Plan** is a list of readings with no dates. A cohort runs it and supplies the dates, so
one plan can serve many cohorts.

**Authoring.** Leaders create plans in the portal under **Reading Plans**; staff can also do it in
Desk. A plan's **Type** is *Bible* (each step a passage, which may cross chapters or books) or
*Other* (a reading, attachment or link). Any step can carry a **Message** with comments or
questions. Seminary ships a few **Standard** plans, such as *Romans in 10 days*. Standard plans are
read-only: **Duplicate** one to change it.

**Starting a plan.** From the **Library**, a leader presses **Start**, picks the cohort, the **Start
date** and the **Reading days**. Steps fall on the reading days in turn; tick every day for a daily
plan. **Skip public holidays** moves steps off holidays. A cohort can run several plans at once.

**Locked readings.** Once a cohort has started a plan, its readings can't be changed, but messages
still can. To change the readings, duplicate the plan.

**Progress.** Members **Mark as read** each step on their cohort's plan and can undo it. The leader
sees **Who has read what**. A member who falls behind gets one reminder, and not again until they
catch up and fall behind once more.

**Discuss** on a step opens a draft post about that reading. The member edits it, picks the channel
and posts; nothing posts on its own.

**Sharing.** **Export** saves a plan as a file another school can **Import**. It carries no cohort,
member or progress.
