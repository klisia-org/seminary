# People and Student Records

Every person the school deals with is one **Person** record. This page covers what hangs off it:
tax identifiers, the agreements and documents people owe, duplicates, deceased people, and the
records a student can see, withhold and question.

## One Person behind every role

A student, an applicant, an instructor, an alumnus, a donor or a partner contact is the same
**Person** if it's the same human being. Names, contact details, addresses, communication
preferences and documents live on the Person, and each role record (Student, Instructor, Alumni
Profile…) points to it. Change an address once and every role sees it. Persons are created for you
when someone applies, is added as a student or instructor, or is imported; see
[Communication](communication.md#person) for what a Person holds.

## Tax identifiers

People and partner organizations have one **Tax ID** field. Which document it holds depends on the
country: the person's nationality first, then their mailing country (for an organization, its
country). For a country the system knows, the field shows the right label and mask, for example
Brazil's CPF for a person and CNPJ for an organization, and checks the number when you leave the
field and again on save. Numbers are stored as digits and shown with their usual punctuation.

For a country it doesn't know yet, the field takes any text, so nobody is blocked. A number already
on file that doesn't pass only gives a warning; a new or edited one must be valid.

## Agreements and required documents

Students and instructors can be required to sign agreements (an honor code, a doctrinal statement,
a ministry covenant) and provide documents (a diploma, an ID, proof of address).

**What's required** is a list of rules: on each program's **Enrollment Requirements**, and in
Seminary Settings under **Instructor Requirements**. Each rule has:

- **Kind**: *Agreement* (with its **Agreement Template**) or *Document* (with its **Document Type**);
- **Blocking**: an unmet blocking row stops a student enrolling in courses themselves, shows as a
  warning in Bulk Course Enrollment, and warns when the instructor is put on a section. It never
  stops an enrollment or an instructor being created. A non-blocking row only sends reminders;
- **Due In (Days)** and **Instructions**;
- **Renewal**: *Not needed*, *Every Academic Term* or *Every Academic Year*;
- **Ask on Application** (programs only): ask for it on the application form.

**Who owes what.** Each person gets a **Person Requirement** row per rule: students when their
program enrollment is submitted, instructors when they become active (and daily, so a rule added
later reaches every active instructor). A renewing rule adds a new row each term or year, and the
old rows stay as history. A row is *Pending*, *Submitted*, *Satisfied* or *Waived*; its status
follows the document or agreement that satisfies it. Staff can waive a row with a reason. A program
change later doesn't change existing enrollments; the program has a button to add missing rows to
its active students.

**Documents.** **Document Type** is your list: each type says whether it **Needs Review**, which
file types it accepts and how long it stays valid (**Valid For (Months)**). People upload in the
portal under **Requirements**. A type that needs review waits for staff to accept or reject it on
Desk; a rejected document asks the person to upload it again. An accepted, unexpired document of the
right type satisfies every row that asks for that type, whatever it was uploaded for.

**Agreements.** An **Agreement Template** has a **Title**, a **Body** that can fill in the person's,
program's and school's details, and an optional **Countersign Role**. Saving a body someone has
already signed makes a new version, so each signature points to the exact text signed. The person
reads it in the portal, ticks that they agree, types their name and may draw a signature. The signed
agreement is kept as a PDF with the signer's details and a fingerprint of the text, and is never
changed. With a countersign role, someone holding it countersigns on Desk; the agreement is complete
only then. This is a simple electronic signature recorded inside the system.

People are told when rows open, on the due date, and when a document is rejected.

## Duplicate people

Every day the system looks for people who may be the same: the same email or phone, the same name
and date of birth, or the same name and postcode. Partner organizations pair on tax ID, email, or the
same name and city. A key shared by many records, such as an office phone, proposes nothing.

Each pair appears as a **Possible Duplicate**. Open it and choose **Not the Same** (it won't be
proposed again) or **Compare and Merge**. Merging keeps one Person and moves everything linked to the
other onto it. You're asked only where both records fill a field differently. Contact addresses are
combined, and the stricter consent wins: an opt-out on either holds. If both people have logins, you
pick the one that survives, and the other is disabled.

The registrar merges people; organization pairs are the registrar's only. A merge is refused while
both people hold a record there can only be one of (for example, both are students); resolve that
first. **A merge can't be undone.** Each one is recorded in the **Record Merge Log**.

## Deceased people

Set **Deceased On** on the Person. Their login is disabled at once, and nothing is sent to them on
any channel, emergencies included; each message that would have gone is logged as cancelled with
the reason.

## Student records and privacy

**Directory information.** Each student has a **Directory Information** table: name, program,
dates of attendance, degrees and honors, photograph, email and participation, each *Released* or
*Withheld*, with who recorded it and when. Students withhold an item from their portal
**Preferences**; the registrar can do it for them on the Student form. A withheld item doesn't
appear anywhere outside the staff: the alumni directory, community pages, website pages and widgets,
or transcript verification.

**Records Release.** Before sending a student's records outside the school, record the release: the
recipient, the record types, the **Purpose**, **Valid From** and **Valid Until**, the **Basis** (the
student's consent, or another basis your site offers) and the signed consent. The student sees
their releases on the portal.

**Disclosure Log.** Each time records leave the school, a row records the recipient, the basis, the
records, the date and who sent them. Official transcripts, recommendation letters, partner reviews
and exports that leave the site write their rows themselves; add a row by hand from the Student form
for anything else. Rows can't be edited or deleted. Students read their own log.

**Record requests.** On **My Records** in the portal, a student sees their releases and disclosures
and can ask to **inspect** a record or **correct** one. The registrar answers by the **Answer Due**
date (45 days), with a **Decision** (*Granted*, *Amended* or *Refused*) and an answer. A student who
disagrees can ask for a hearing, noted on the request.

**Personal data.** A person can download the personal data the site holds about them; Frappe's
personal data download covers their Person, Student and application records.
