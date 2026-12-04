# Admissions

How people apply to a program, what the application asks, what it costs, and how
applications are reviewed, decided and turned into students. Each program's own
admissions settings are on its **Application** tab (see [Programs](program.md)).

## Timed or continuous admissions

**Enrollment Mode** controls how applicants get in:

- **Timed** — applications are accepted only during published
  [Term Admission](enrollment.md) windows.
- **Continuous** — applicants may apply any time; the public "Apply" button tags
  them to the current Academic Term.

## The application form

The public "Apply" button opens the application form, which creates a Student
Applicant. There is one form for every program. It always asks for the
applicant's name, contact details, address and personal details. The rest
depends on the program.

**Application questions.** Desk → **Application Question** holds the questions
your school asks, shared by every program. Each has an answer type (short text,
long text, a choice, yes/no, date, number, phone or email), optional help text
and a **group heading** such as *Church* or *Employment*. The form shows
questions with the same heading together. A new site starts with the questions
the form used to ask; edit, deactivate or add to them.

**Used For** says where a question can be chosen: *Application* (the
application form), *Reference* (what referees answer) or *Feedback* (feedback
activities in courses, which instructors build). Each list offers only its own
questions, so a referee question never turns up on the application form.

On the program's **Application** tab, the **Application Questions** table lists
the questions this program asks, in order. Tick **Required** on the ones an
applicant must answer. A certificate can ask three questions and an MDiv twenty.

Three entries in the list are tables, not questions: **Your education**,
**Emergency contacts** and **References**. Add them to a program to show that
table on its form. **Required** then means at least one row.

- Education rows are copied to the person's **Person Education** records, so a
  graduate who applies again finds them there.
- Emergency contacts are copied to the person.
- References stay on the application. Each referee is emailed a link (see
  below).

## References

When an application is submitted, each referee named on it gets an email with a
link. The link opens a page where the referee answers the program's
**Reference Questions**, writes or attaches a letter, or declines. Referees
don't need an account. Each applicant chooses whether to waive the right to
read the reference. **Applicants Waive Access by Default** in Seminary
Settings ticks that box for them.

- **References Required** on the program's Application tab sets how many must
  arrive before the application goes to review. Left at 0, one is needed when
  the References table is required.
- **Reference Questions** lists what referees answer, from the same question
  pool. A program with none asks only for a letter. New sites link a short
  pastoral set to programs that require references.
- Referees are reminded after **Remind Referees After (Days)**, twice at most.
  The link expires after **Reference Links Expire After (Days)**. The applicant
  is told when a referee declines or doesn't answer in time. They can then
  name another referee, or correct the email, from their application page.
  That page shows each reference's status, never what it says.
- On a **Reference Request**, a registrar can **Send Link Again**, **Record
  Received** for a letter that came by post or email, or **Waive** a reference
  with a reason. A waived reference counts as received.
- Reviewers see the references on their **Application Review**.

The form shows each question as it reads when the applicant applies, and the
application keeps that wording. Editing a question later does not change old
answers. A question someone has answered can't be deleted; untick **Active**
instead.

**Documents and agreements.** On the program's **Enrollment Requirements**, tick
**Ask on Application** on a document to ask for it on the form, or on an
agreement to have the applicant sign it there. A doctrinal statement is an
agreement like any other: the applicant reads it, ticks *I agree*, types their
name and signs. The signed agreement then also counts for their enrollment.

**Ethnic groups.** The form's ethnic group list is yours: Desk → **Ethnic
Group**. A new site starts with six groups. Replace them with the categories you
report, set their **Display Order**, and untick **Is Active** on one you no
longer offer; values people already chose are kept. The answer is sensitive:
only staff with access to sensitive personal details see it.

Don't edit the built-in `student-applicant` Web Form in Desk. It is re-synced
from the app on every update.

## The application fee

If your school charges an application fee, it is raised by your billing setup
when the application is submitted. An application isn't complete until the fee
is paid or waived. Three things can lower it, and they never add up: when more
than one applies, the largest discount wins. The application shows the discount
in **Fee Discount** and where it came from in **Discount From**. 100% means no
fee is charged at all.

- **Discount windows.** On the program's Application tab, **Discount Windows**
  holds date ranges with a **Label** (for example *Early application*) and a
  **Discount**. The date the application was made picks the window. Windows
  can't overlap. While a window is open, the program page says so next to
  Apply.
- **Fee codes.** Desk → **Application Fee Code** holds a **Code**, its
  **Discount**, the **Programs** it covers (blank for every program), **Valid
  From** and **Valid To**, and an optional **Maximum Uses**. **Uses** counts
  the applications that carry the code; you never type it. Use **Notes** to say
  who the code is for, such as partner churches. Applicants type the code on the
  form; an unknown, expired or used-up code is refused with a plain message, so
  they can fix it before applying.
- **Waiver requests.** Tick **Accept Fee Waiver Requests** on a program to let
  its applicants tick **Request a fee waiver** and say why. It is off by
  default. While a request is open, the application isn't complete and the
  payment page says the request is under review. The chair of the program's
  Admissions Unit, a registrar or a Seminary Manager decides it on the
  application with **Fee Waiver → Approve** (all of the fee, or the percent you
  enter) or **Fee Waiver → Decline**, and must say why. The decision records
  who decided and when, and the applicant is told; a declined request comes with
  the pay link. A fee already paid can't be waived, since that would be a
  refund.

As soon as the fee is paid or fully credited, review starts; you don't have to
wait for the daily check.

## Reviewing and deciding applications

An application is reviewed once it is **complete**: its required answers, the
documents and agreements its form asks for, and any application fee are all in.
Until then it stays *Applied*, and the applicant's form says what is missing.
**Check and Start Review** checks again at once; otherwise a daily check does.

The program's **Admission Mode** decides what happens next:

- **Automatic** — a complete application is admitted at once. Use it for open
  courses that admit everyone who applies.
- **Reviewed** — the application goes *In Review*, and each reviewer gets an
  **Application Review** and a to-do. Who reviews is set by the program's
  **Admissions Unit**, shown on the Application tab for Reviewed programs:
  - with an Admissions Unit, its active members and its chair review;
  - without one, or if the unit has no members with a user account, the
    **Program Director** reviews, or the registrars when there is no director.

An Admissions Unit is an **Academic Unit** of type **Program Admissions**.
Several programs can share one, for example one unit for all master's programs.
It is separate from the program's **Academic Unit** (its Program Committee),
which oversees the program and has no part in admissions.

A reviewer opens the review, chooses a recommendation (*Admit*, *Admit with
conditions*, *Waitlist* or *Decline*), adds comments and, if the program has a
review rubric, scores each criterion. **Submit Review** records it. A reviewer
with a conflict of interest uses **Recuse** and says what the conflict is. The
other reviews of the same application are shown only after a reviewer has
submitted or recused, so nobody reads the others first.

To give the program a review rubric, use **Edit Review Rubric** on the program
form. It uses the school's rubric scale, like an assignment rubric. Once someone
has scored on it, editing makes a new version.

The decision is an **Admission Decision**: **Decide** on the application opens
one. The Admissions Unit's chair, the program director, a registrar or a
Seminary Manager submits it. It
counts the reviews for you; a decision that goes against most of them needs a
rationale. *Admit with conditions* records the conditions, which are copied to
the program enrollment and shown to the applicant. Tick **Conditions Include
Leveling** to have the registrars plan leveling courses.

The application's status follows the decision and can't be set by hand:
*Approved*, *Waitlisted* or *Rejected*, then *Admitted* once **Enroll** makes
the student. **Withdraw** closes an application the applicant no longer wants.
To change a decision, cancel it and amend it; the earlier one is kept. The
applicant is emailed the outcome and can see their status and any conditions on
their application page, never the reviews.

## Returning students

A student keeps one record across programs and readmissions. The application
form asks guests whether they have studied with you before:

- **Sign in** — they apply from their account. The application uses their
  account's email and fills in their details, and admission adds the new
  program to the record they already have.
- **I can't use my old email** — a short form sends the registrars a to-do with
  their name, birth date, old and new email, phone and program. Confirm who they
  are, change the email on their Person and User, and send them a password
  reset, so they can sign in and apply.

When the applicant already has a student record, the application shows it with
their programs and the standing they had when they applied. If they were
**dismissed** or **suspended**, the application is marked **Readmission
Review**:

- it is reviewed even when the program admits automatically;
- reviewers see the active holds and their reasons;
- admitting needs a rationale that says what has changed since.

Admitting lifts their disciplinary and academic holds, and their standing
returns to Good Standing once the new program enrollment is submitted.
Cancelling the decision puts the holds back. Financial and administrative
holds stay.
