# Class Meetings: Rooms, Online Links and Recordings

A course section's meetings are the rows of its **Meeting Dates** table. Each row is one class,
with its own date and times, and it can have its own room, its own online link and its own
attendance. This page covers what a single meeting can hold, the school's own meeting accounts,
and recorded classes.

## One meeting, its own room or link

On each meeting row:

- **Room** overrides the section's room for that meeting only. Leave it blank to use the
  section's room.
- **Online** marks the meeting as held online, with no room. It's left out of room
  double-booking.
- **Web Meeting Link** is that meeting's join link. Blank uses the section's **Web Meeting Link**.

So a hybrid course can meet in different rooms through the term, or move one session online,
without a second section.

A few rules keep the calendar honest:

- **Times are required wherever a room is.** A section with a room, or any meeting with a room,
  must have its from and to times; otherwise neither room clashes nor student schedule clashes
  could be checked. A meeting can't end before it starts.
- **Double-booking reads the room actually used.** Two meetings clash when they use the same room
  (their own or the section's) at overlapping times. Online meetings never clash.
- **Capacity.** The section's own room must hold the class, as before. A smaller room set on one
  meeting only gives a warning, so it never blocks a save or unseats anyone.

Students see each meeting's room, or a **Join Online** link, on their course calendar, and the
calendar feed carries the same place and link. Only students on that section's roster can see its
join link.

**Attendance is per meeting.** A section that meets twice in a day has two classes, each with its
own attendance; the attendance page and check-in show the time so you can tell them apart.

## School meeting accounts

When your site has an app that connects a meeting service, such as Zoom, the school can create its
online classes on its own licensed accounts instead of pasting links.

**Set up the accounts.** Desk → **Web Meeting Account**, one per licence:

- **Label**, a name staff recognise (*Zoom licence 1*);
- **Provider**, the meeting service;
- **Host**, the service's user the meetings are created under, such as the licensed Zoom user's
  email;
- **Max Concurrent**, how many of its meetings may overlap (a Zoom licence runs one, or two with
  the right add-on);
- **Enabled**.

The service's credentials are kept by the app that connects it, once for the school.

**Use them on a section.** Tick **School Meetings** on the section, or **School Meeting** on a
single meeting row. Each such meeting is then created on a free account, and its **Web Meeting
Link** is filled in for you and can't be edited.

- An account works like a room: a meeting gets an enabled account that has room at that time.
  When none does, the save is refused and names the sections in the way.
- Changing a meeting's time updates it on the service; deleting or cancelling the meeting deletes
  it there. This happens in the background. If it fails, the row's **Meeting Status** says
  *Failed*, with the error, and the previous link stays.
- An instructor of record who is a user on the account is made an alternative host. Otherwise the
  **Host Key** lets the section's instructors claim host in the meeting; students never see it.

Untick **School Meetings** to go back to pasted links; those meetings are never managed or
recorded by the system.

## Recorded classes

**Record School Meetings** on a section says whether its school meetings are recorded: *Record*,
*Do not record*, or blank to follow the meeting service's default. The recording is kept by the
meeting service. The portal calendar and the calendar feed tell students that a class is
recorded.

After each school meeting, the system asks the meeting service who joined and, for a recorded
class, for the recording. The answer is kept as a **Class Meeting Report**: *Waiting* until the
recording is ready (for up to 48 hours), then *Done*, or *Failed* with the reason. It lists each
participant with when they joined and left, their time in the meeting, and the student they were
matched to, by email or by a name unique on the roster.

- **The recording.** The **Recording Link** and its **Passcode** appear on the portal calendar for
  students on the section's roster.
- **Suggested attendance.** The attendance sheet suggests who was present from the report. **Mark
  the … students seen in the online meeting present** marks only those who stayed at least the
  share of the meeting set in Seminary Settings (**Suggested attendance: least share of the
  meeting**, 50% by default). Nothing is recorded until you mark it.
