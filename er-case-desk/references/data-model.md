# Data model

One workbook (Excel or Google Sheets), nine tabs. Column names matter: the scripts and the AppSheet setup read them by name.

## Cases (one row per case, key: Case ID)

| Column | Meaning |
| --- | --- |
| Case ID | `ER-26-0001` style: prefix, two-digit year, four-digit number |
| Date Raised | Date the case was logged |
| Centre ID | Ref to Centres |
| Cluster | Copied from the centre; drives which ER partner owns the case |
| Shift | Day, Evening, Night |
| Case Type | Misconduct, Attendance, POSH, Grievance, Performance |
| Sub Type | Depends on Case Type (see below) |
| Severity | Low, Medium, High. POSH is always High |
| Source | Manager, Employee, HRBP, Ethics line, Quality audit, Listening session |
| Employee ID, Manager ID | Refs to Employees and Managers |
| Assigned HRBP, ER Partner | Staff emails |
| Status | Raised, Triaged, Investigating, Decision, Closed |
| Triaged On, Investigation Start, Decision On, Closed On | Stage dates, set when the status moves |
| Target Close Date | Date Raised + target days (Targets tab) |
| Outcome | See the outcome list below |
| Appeal Raised, External Escalation | Y or N |
| Summary | Short description. Keep complainant and witness names out |
| Days Open, Past Target | Formulas |
| Allegation | The charge, word for word as it goes in the show cause notice |
| Show Cause Sent On, Reply Due, Reply Received On, Letter Sent On, Last Reminder On | Show cause and letter dates |

**Sub types by case type**

- Misconduct: Policy breach, Data or security breach, Fraud or falsification, Abusive behaviour, Substance at work
- Attendance: Unauthorised absence, Habitual lateness, Shift no-show, Abandonment (absconding)
- POSH: Verbal, Physical, Digital or online, Quid pro quo
- Grievance: Manager behaviour, Pay or rating, Transport or safety, Shift allocation, Workload
- Performance: PIP, PIP extension, Quality failures, Productivity shortfall

**Outcomes:** Counselling, Written warning, Final warning, Termination, No case to answer, Not substantiated, Upheld, Partly upheld, Not upheld, Resolved informally, Settled by conciliation, Substantiated: warning, Substantiated: termination, Improved and closed, Extended, Role change.

**Default severity:** High for every POSH case and for Physical, Fraud or falsification, Data or security breach, Substance at work, Transport or safety. Medium for Abusive behaviour, Manager behaviour, Policy breach, Abandonment, Habitual lateness, PIP extension. Low for the rest. The ER partner can change it at triage, except POSH.

**Target days to close:** POSH 90 (the inquiry limit under India's POSH Act). Otherwise Low 15, Medium 30, High 21. High is shorter than Medium on purpose: serious cases get priority.

## Other tabs

| Tab | Key | Columns |
| --- | --- | --- |
| Centres | Centre ID | Centre Name, City, Cluster, Headcount, Night Shift, ICC Constituted, ICC External Member, POSH Training % |
| Staff | Email | Staff ID, Name, Role (HRBP, ER Partner, Central ER, Business head, Legal), Cluster, Centre ID (comma-separated for an HRBP covering several) |
| Managers | Manager ID | Name, Email, Centre ID, Level, ER Training Done |
| Employees | Employee ID | Name, Centre ID, Manager ID, Role, Shift, Gender, Date of Joining, Employment Type, Email |
| Targets | (none) | Case Type, Severity, Target Days |
| Lists | (none) | One column per drop-down |
| Sign-offs | Sign-off ID | Case ID, Approver, Role, Requested On, Decision (Approved, Changes needed, blank while pending), Signed On, Comment. A request that comes back after Changes needed is a new row. |
| Outcome Guide | Key | Key (`Sub Type|Severity`), Case Type, Sub Type, Severity, Acceptable Outcomes (semicolon-separated, no spaces), Serious (Y/N) |

## Access model

- Frontline HRBP: cases at their own centres, never POSH, and only once a case type is set.
- ER partner: every case in their cluster.
- Central ER: everything.
- Emails follow the access model. A recipient who can't see a case in the app gets no email about it, so POSH alerts and reminders never go to or copy the HRBP.
