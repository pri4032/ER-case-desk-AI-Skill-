# ER Case Tracker: AppSheet setup guide

This guide turns the Google Sheet **ER Case Tracker (demo)** into a working ER case app in about an hour. Everything in the sheet is made up: 30 centres, 430 cases, placeholder emails ending in example.com. Nothing comes from any real employer.

The app shows four things an ER head cares about: a clean intake form, a status flow every case follows, access that matches the operating model (frontline HRBP, cluster ER partner, central ER), and dashboards on ageing, hotspots, consistency of outcomes and POSH.

**Before you start:** build the workbook with `scripts/build_tracker.py --demo`, upload it to Google Drive, open it with Google Sheets, choose File, then Save as Google Sheets, and name the copy **ER Case Tracker (demo)**. The same data is in `assets/demo` as CSV files.

## 1. What is in the sheet

| Tab | What it holds | Key column |
| --- | --- | --- |
| Cases | One row per case, with stage dates, outcome, Days Open and Past Target | Case ID |
| Centres | 30 centres with cluster, headcount, night shift, ICC set-up, POSH training % | Centre ID |
| Staff | 24 HRBPs, 5 ER partners (one per cluster), 2 central ER | Email |
| Managers | 81 made-up people managers | Manager ID |
| Employees | 442 made-up employees with shift and manager | Employee ID |
| Targets | Target days to close by case type and severity | (reference only) |
| Lists | Values for every drop-down | (reference only) |
| Sign-offs | Approvals for decision letters, empty to start (used in 8c) | Sign-off ID |
| Outcome Guide | Acceptable outcomes for each sub type and severity (used in 8d) | Key |

Patterns built into the data, so the dashboards have something to find:

- Three hotspot centres (Hyderabad One, Coimbatore One, Gurugram Two) with far more cases per 1,000 people and slower closures.
- One centre (Nagpur One) that closes attendance cases with a final warning or termination far more often than the rest: 89% against 21%.
- Night-shift staff raise grievances more often than day staff: 51% of night-shift cases against 24%.
- A few POSH cases running past the 90-day inquiry limit, and five centres (Pune Two, Mumbai One, Coimbatore One, Kolkata Two, Dallas One) without a constituted ICC.

## 2. Create the app

1. Open the sheet on a computer.
2. From the Extensions menu choose AppSheet, then Create an app. AppSheet opens in a new tab and builds a first version from the Cases tab.
3. Rename the app **ER Case Desk (demo)**.
4. In Data, add the other tabs as tables: Centres, Staff, Managers, Employees, Lists. Skip Read me and Targets.

## 3. Set up the columns

In Data, open each table's columns and set these. Anything not listed can stay as AppSheet guessed it.

### Cases

| Column | Type | Setting |
| --- | --- | --- |
| Case ID | Text, Key | Initial value: `"ER-26-" & RIGHT("0000" & (COUNT(Cases[Case ID]) + 1), 4)` |
| Date Raised | Date | Initial value: `TODAY()` |
| Centre ID | Ref to Centres | Required |
| Cluster | Text | App formula: `[Centre ID].[Cluster]` |
| Shift | Enum | Values Day, Evening, Night |
| Case Type | Enum | Values from the Lists tab |
| Sub Type | Enum | Valid If: `SWITCH([Case Type], "Misconduct", LIST("Policy breach","Data or security breach","Fraud or falsification","Abusive behaviour","Substance at work"), "Attendance", LIST("Unauthorised absence","Habitual lateness","Shift no-show","Abandonment"), "POSH", LIST("Verbal","Physical","Digital or online","Quid pro quo"), "Grievance", LIST("Manager behaviour","Pay or rating","Transport or safety","Shift allocation","Workload"), LIST("PIP","Quality failures","Productivity shortfall","PIP extension"))` |
| Severity | Enum | Initial value: `IFS([Case Type] = "POSH", "High", IN([Sub Type], LIST("Physical", "Fraud or falsification", "Data or security breach", "Substance at work", "Transport or safety")), "High", IN([Sub Type], LIST("Abusive behaviour", "Manager behaviour", "Policy breach", "Abandonment", "Habitual lateness", "PIP extension")), "Medium", TRUE, "Low")`. Editable If: `[Case Type] <> "POSH"`. See Default severity by sub type, below this table. |
| Employee ID | Ref to Employees | Valid If: `SELECT(Employees[Employee ID], [Centre ID] = [_THISROW].[Centre ID])` |
| Manager ID | Ref to Managers | Initial value: `[Employee ID].[Manager ID]` |
| Assigned HRBP | Ref to Staff | Initial value: `ANY(SELECT(Staff[Email], AND([Role] = "HRBP", IN([_THISROW].[Centre ID], SPLIT([Centre ID], ",")))))` |
| ER Partner | Ref to Staff | Initial value: `ANY(SELECT(Staff[Email], AND([Role] = "ER Partner", [Cluster] = [_THISROW].[Cluster])))` |
| Status | Enum | Values Raised, Triaged, Investigating, Decision, Closed. Initial value `"Raised"`. Editable If: `FALSE` (the buttons in step 4 move it) |
| Triaged On, Investigation Start, Decision On, Closed On | Date | Editable If: `FALSE` |
| Target Close Date | Date | App formula: `[Date Raised] + IFS([Case Type] = "POSH", 90, [Severity] = "High", 21, [Severity] = "Medium", 30, TRUE, 15)` |
| Outcome | Enum | Show If: `IN([Status], LIST("Investigating", "Decision", "Closed"))` Valid If, so the list has choices: `LIST("Counselling", "Extended", "Final warning", "Improved and closed", "No case to answer", "Not substantiated", "Not upheld", "Partly upheld", "Resolved informally", "Role change", "Settled by conciliation", "Substantiated: termination", "Substantiated: warning", "Termination", "Upheld", "Written warning")` |
| Days Open, Past Target | (sheet formulas) | Leave as they are. AppSheet treats them as read-only. The virtual columns below give live values inside the app |

**Default severity by sub type.** When someone picks a sub type on the New Case form, Severity fills in by itself. They can still change it, except for POSH, which stays High.

- High: every POSH case, plus Physical, Fraud or falsification, Data or security breach, Substance at work, and Transport or safety.
- Medium: Abusive behaviour, Manager behaviour, Policy breach, Abandonment, Habitual lateness, and PIP extension.
- Low: every other sub type, such as Unauthorised absence, Shift no-show, PIP, Quality failures, Productivity shortfall, Shift allocation, Pay or rating, and Workload.

To set it up: in AppSheet, open Data, then the Cases table, then the Severity column. Paste the formula from the Severity row above into Initial value, keep Editable If as it is, and click Save. Keep Sub Type above Severity on the New Case form, so the default appears once the sub type is picked. Cases that come in by email start with severity blank, so the ER partner picks it at triage. Severity also sets the target close date, so a changed default changes how long each case has.

Add these virtual columns to Cases:

- **Days Live** (Number): `HOUR(IF(ISNOTBLANK([Closed On]), [Closed On], TODAY()) - [Date Raised]) / 24`
- **Overdue** (Yes/No): `IF(ISNOTBLANK([Closed On]), [Closed On] > [Target Close Date], TODAY() > [Target Close Date])`
- **Age Bucket** (Text): `IFS([Days Live] <= 15, "0-15 days", [Days Live] <= 30, "16-30 days", [Days Live] <= 60, "31-60 days", TRUE, "60+ days")`
- **Severe Outcome** (Yes/No): `IN([Outcome], LIST("Final warning", "Termination", "Substantiated: termination"))`

### Centres

Add these virtual columns. Each one counts the centre's cases straight from Cases, so it works whether or not AppSheet has added a Related Cases list:

- **Case Count**: `COUNT(SELECT(Cases[Case ID], [Centre ID] = [_THISROW].[Centre ID]))`
- **Cases per 1,000** (Decimal): `COUNT(SELECT(Cases[Case ID], [Centre ID] = [_THISROW].[Centre ID])) * 1000.0 / [Headcount]`
- **Open POSH**: `COUNT(SELECT(Cases[Case ID], AND([Centre ID] = [_THISROW].[Centre ID], [Case Type] = "POSH", [Status] <> "Closed")))`
- **Attendance Severe %** (Decimal): `COUNT(SELECT(Cases[Case ID], AND([Centre ID] = [_THISROW].[Centre ID], [Case Type] = "Attendance", [Status] = "Closed", [Severe Outcome]))) * 100.0 / MAX(LIST(1, COUNT(SELECT(Cases[Case ID], AND([Centre ID] = [_THISROW].[Centre ID], [Case Type] = "Attendance", [Status] = "Closed")))))`

### Staff

Make **Email** the key and **Name** the label, so every Ref to Staff shows a name.

## 4. The status flow: raised, triaged, investigating, decision, closed

Cases move only through buttons, so every case has dated stages and nobody skips a step. In Actions, add four actions on Cases, each of the type that sets the values of some columns in this row:

| Button | Shows when | Sets |
| --- | --- | --- |
| Triage | `[Status] = "Raised"` | Status = "Triaged", Triaged On = TODAY() |
| Start investigation | `[Status] = "Triaged"` | Status = "Investigating", Investigation Start = TODAY() |
| Record decision | `AND([Status] = "Investigating", ISNOTBLANK([Outcome]))` | Status = "Decision", Decision On = TODAY() |
| Close case | `[Status] = "Decision"` | Status = "Closed", Closed On = TODAY() |

Set each action to show as a prominent button on the case's detail view. Record decision appears only once the outcome is filled in, so no case is closed without one.

## 5. Who sees what

In Security, turn on sign-in and choose Google as the sign-in provider. Then add a security filter on **Cases**:

```
OR(
  LOOKUP(USEREMAIL(), "Staff", "Email", "Role") = "Central ER",
  AND(
    LOOKUP(USEREMAIL(), "Staff", "Email", "Role") = "ER Partner",
    [Cluster] = LOOKUP(USEREMAIL(), "Staff", "Email", "Cluster")
  ),
  AND(
    LOOKUP(USEREMAIL(), "Staff", "Email", "Role") = "HRBP",
    OR(
      [Assigned HRBP] = USEREMAIL(),
      AND(
        IN([Centre ID], SPLIT(LOOKUP(USEREMAIL(), "Staff", "Email", "Centre ID"), ",")),
        ISNOTBLANK([Case Type])
      )
    ),
    [Case Type] <> "POSH"
  )
)
```

That gives:

- **Frontline HRBPs:** their own centre or centres only, no POSH cases, and no case until it has a case type, so an untriaged emailed complaint stays with the ER partner. They always see cases assigned to them, POSH aside, including ones they emailed in themselves. POSH sits with the ICC and ER partner, which keeps complaints confidential. Delete the last condition if you want HRBPs to see POSH too.
- **ER partners:** every centre in their cluster.
- **Central ER:** everything.

Use the same idea on **Employees** so an HRBP only sees their centre's people: `OR(LOOKUP(USEREMAIL(), "Staff", "Email", "Role") <> "HRBP", IN([Centre ID], SPLIT(LOOKUP(USEREMAIL(), "Staff", "Email", "Centre ID"), ",")))`

**To demo it without real accounts:** the AppSheet editor has a Preview app as box above the phone preview. Type `hrbp01@example.com`, then `erp.north@example.com`, then `er.lead@example.com` and watch the case list shrink and grow. To try it on your own phone, put your Gmail address in place of `er.lead@example.com` in the Staff tab.

## 6. Slices

In Data, add these slices on Cases:

| Slice | Row filter |
| --- | --- |
| Open Cases | `[Status] <> "Closed"` |
| Overdue Open | `AND([Status] <> "Closed", [Overdue])` |
| High Severity Open | `AND([Status] <> "Closed", [Severity] = "High")` |
| POSH Cases | `[Case Type] = "POSH"` |
| Closed Attendance | `AND([Case Type] = "Attendance", [Status] = "Closed")` |
| Closed Cases | `[Status] = "Closed"` |
| My Queue | `AND([Status] <> "Closed", OR([Assigned HRBP] = USEREMAIL(), [ER Partner] = USEREMAIL()))` |

## 7. Views and the dashboard

| View | Type | Data | Settings |
| --- | --- | --- | --- |
| My Queue | Deck | My Queue slice | Group by Status, sort by Target Close Date |
| New Case | Form | Cases | Columns in order: Centre, Employee, Case Type, Sub Type, Severity, Source, Summary |
| Ageing | Chart (histogram, Group aggregate COUNT) | Open Cases | Group by Age Bucket |
| Hotspots | Table | Centres | Sort by Cases per 1,000, highest first. Show Centre, Cluster, Headcount, Case Count, Cases per 1,000 |
| Consistency | Table | Centres | Sort by Attendance Severe %, highest first. Nagpur One should sit at the top |
| Like-for-like | Table | Closed Cases slice | Group by Case Type, then Sub Type, then Severity, then Centre ID, then Outcome. Show Case ID, Centre ID, Severity, Outcome, Closed On. Each heading shows a count, so you can see how centres closed the same kind of case |
| POSH by Centre | Chart (histogram, Group aggregate COUNT) | POSH Cases | Group by Centre ID |
| Overdue | Table | Overdue Open | Sort by Days Live, highest first |
| ER Dashboard | Dashboard |  | Add Ageing, Hotspots, POSH by Centre and Overdue |

### 7b. Extra views: case type by centre, weekly trend, status by week

AppSheet can’t draw a fitted trend line, but a weekly bar chart shows whether volume is going up or down. Save after each view.

**POSH or attendance cases by centre**

1. For POSH, use the POSH Cases slice you made in step 6. No new slice is needed.
2. For attendance, go to Data > Slices > New slice and add Attendance Cases, with Row filter condition `[Case Type]="Attendance"`. The Closed Attendance slice from step 6 holds only closed cases, so it would leave out open ones. Repeat for any other case type you want on its own.
3. Go to Views > New view. Name it POSH by centre, set For this data to POSH cases, and View type to Chart.
4. Choose histogram, set Chart columns to Centre ID and Group aggregate to COUNT.
5. Repeat for Attendance cases.

**Cases by week, as a trend**

1. Go to Data > Cases > Add virtual column. Name it Week Start, set the type to Date, and use this formula. It gives the Monday of the week the case was raised.

```
[Date Raised] - MOD(WEEKDAY([Date Raised]) + 5, 7)
```

2. Go to Views > New view. Name it Weekly trend, set For this data to Cases and View type to Chart.
3. Set Chart type to histogram (not col series, which only offers number columns), set Chart columns to Week Start and Group aggregate to COUNT. Each bar is one week, so the bar heights show the trend.
4. For a weekly trend of one case type, point the same chart at the POSH cases or Attendance cases slice.

**Status by week**

1. Go to Views > New view. Name it Status by week, set For this data to Cases and View type to Table.
2. Under Group by, add Week Start, then Status. Set Week Start to descending so the latest week is on top.
3. Each week heading and each status heading under it shows a count, for example week of 7 Dec: Raised 4, Under investigation 2.

**Put them on the dashboard**

Open the ER Dashboard view and add the new views to its list, so central ER sees them in one place. For polished charts later, such as status stacked by week with a fitted trend line, Looker Studio is free and reads the same Google Sheet.

Add two format rules on Cases: red text when `[Overdue]`, and a purple tag when `[Case Type] = "POSH"`.

## 8. Automations

In Automation, create three bots. Every email goes to addresses in the Staff tab, so while those stay at example.com nothing reaches a real inbox. Put your own address in one Staff row when you want to see an email arrive.

**New case alert**

- Event: data change on Cases, adds only. Condition: `TRUE`, so every case raised in the app sends it, whatever its severity.
- Task: send an email to `[ER Partner]`. In CC, paste `IF(OR([Case Type] = "POSH", ISBLANK([Assigned HRBP])), "", [Assigned HRBP])`, so the HRBP is copied on every case except POSH.
- Subject: `New case <<[Case ID]>> at <<[Centre ID].[Centre Name]>>`
- Body: severity, case type, sub type, date raised, target close date and a link to the case. For POSH, leave out the summary, so the email carries no details of the complaint.

**POSH emails follow the access rules.** Frontline HRBPs can't see POSH cases in the app (step 5), so no email should copy them on one either. Every bot here leaves the HRBP out of POSH emails. If you add a bot of your own, use the same `IF([Case Type] = "POSH", ...)` pattern for its To and CC. If a case is raised under another type and changed to POSH at triage, the HRBP will already have had the new case alert, which carries no complaint details. From then on they get nothing more about it.

**Reminder when a case passes its target date**

- Event: scheduled, every day at 9 AM, for each row in Cases.
- Filter: `AND([Status] <> "Closed", [Target Close Date] = TODAY() - 1)` so each case gets one reminder the day after it goes past target.
- Task: email the address in To: `IF(OR([Case Type] = "POSH", ISBLANK([Assigned HRBP])), [ER Partner], [Assigned HRBP])`, with CC: `IF(OR([Case Type] = "POSH", ISBLANK([Assigned HRBP])), "", [ER Partner])`, so a POSH case, or one with no HRBP yet, reminds only the ER partner. Body: `<<[Case ID]>> passed its target date yesterday. Current stage: <<[Status]>>.`

**Weekly ER summary**

- Event: scheduled, every Monday at 9 AM, no row loop.
- Task: email the central ER addresses with:
  - Open cases: `<<COUNT(SELECT(Cases[Case ID], [Status] <> "Closed"))>>`
  - Past target: `<<COUNT(SELECT(Cases[Case ID], AND([Status] <> "Closed", [Overdue])))>>`
  - New last week: `<<COUNT(SELECT(Cases[Case ID], AND([Date Raised] >= TODAY() - 7, [Date Raised] < TODAY())))>>`
  - Open POSH: `<<COUNT(SELECT(Cases[Case ID], AND([Case Type] = "POSH", [Status] <> "Closed")))>>`

## 8b. Employee complaints by email

An employee writes to the ER mailbox, and the email becomes a case in Cases within 10 minutes, with Source = Employee and Status = Raised. A small Google Apps Script attached to the sheet does this for free. For the demo, the ER mailbox is a Gmail label in your own account.

**Before you start:** in AppSheet, add Employee as a third value in the Source column, next to Manager and HRBP. Make its Initial value `IF(IN(USEREMAIL(), Staff[Email]), "HRBP", "Manager")`, so cases raised in the app fill Source in by themselves. The Employees tab also has an Email column now, with made-up addresses, so the script can tell who wrote in. Open the Employees table in AppSheet and choose Regenerate schema so the app picks it up. To test the routing, put a second address of your own in one employee's Email cell and send the complaint from it.

**1. Set up the mailbox in Gmail**

1. In Gmail, create a label called `ER-Intake`.
2. Create a filter for mail `whose subject contains ER case. For the demo, complaints come to your own Gmail from any other address, with ER case in the subject`.
3. Set the filter to apply the label `ER-Intake`.

**2. Add the script to the sheet**

1. Open the sheet and choose Extensions, then Apps Script.
2. Delete what is in the editor, paste the script below, and click Save.

```javascript
// ER Case Tracker (demo): turns emails under one Gmail label into new cases.
const INTAKE_LABEL = 'ER-Intake'; // label on complaint emails
const DONE_LABEL = 'ER-Logged';   // added once a case is created

function logEmailCases() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return; // another run is already logging
  const sheet = SpreadsheetApp.getActive().getSheetByName('Cases');
  const done = GmailApp.getUserLabelByName(DONE_LABEL) || GmailApp.createLabel(DONE_LABEL);
  const threads = GmailApp.search('label:' + INTAKE_LABEL + ' -label:' + DONE_LABEL, 0, 20);
  threads.forEach(function (thread) {
    const msg = thread.getMessages()[0];
    const ids = sheet.getRange(2, 1, Math.max(sheet.getLastRow() - 1, 1), 1).getValues().flat();
    const last = ids.reduce(function (m, id) {
      const n = parseInt(String(id).replace('ER-26-', ''), 10);
      return isNaN(n) ? m : Math.max(m, n);
    }, 0);
    const caseId = 'ER-26-' + ('0000' + (last + 1)).slice(-4);
    const tz = 'Asia/Kolkata';
    const raised = Utilities.formatDate(new Date(), tz, 'yyyy-MM-dd');
    const target = Utilities.formatDate(new Date(Date.now() + 15 * 864e5), tz, 'yyyy-MM-dd');
    const text = msg.getPlainBody().replace(/\s+/g, ' ').trim().slice(0, 800);
    const summary = 'From: ' + msg.getFrom() + ' | Subject: ' + msg.getSubject() + ' | ' + text;
    const row = sheet.getLastRow() + 1;
    const r = findSender(msg.getFrom());
    addNamedEmployee(r, msg.getSubject() + ' ' + msg.getPlainBody());
    const values = [caseId, raised, r.centre, r.cluster, r.shift, '', '', '', r.source, r.empId, r.managerId, r.hrbp, r.erPartner,
      'Raised', '', '', '', '', target, '', 'N', 'N', summary];
    sheet.getRange(row, 1, 1, values.length).setValues([values]);
    sheet.getRange(row, 24).setFormula('=IF(R' + row + '<>"",R' + row + '-B' + row + ',TODAY()-B' + row + ')');
    sheet.getRange(row, 25).setFormula('=IF(R' + row + '<>"",IF(R' + row + '>S' + row + ',"Y","N"),IF(TODAY()>S' + row + ',"Y","N"))');
    sendAlert(caseId, r);
    thread.addLabel(done);
  });
}

// Finds the sender among the HRBPs in Staff, then in Employees,
// and works out the centre, cluster and ER partner. Returns blanks if neither has the address.
function findSender(from) {
  const address = (from.match(/<([^>]+)>/) || [null, from])[1].trim().toLowerCase();
  const staff = sheetRows('Staff');
  const hr = staff.find(function (s) {
    return s['Role'] === 'HRBP' && String(s['Email']).toLowerCase() === address;
  });
  if (hr) {
    const centres = String(hr['Centre ID']).split(',').map(function (c) { return c.trim(); }).filter(String);
    const erpH = staff.find(function (s) {
      return s['Role'] === 'ER Partner' && s['Cluster'] === hr['Cluster'];
    }) || {};
    return { source: 'HRBP', hrbp: hr['Email'], empId: '', managerId: '',
      centre: centres.length === 1 ? centres[0] : '', cluster: hr['Cluster'] || '', shift: '',
      erPartner: erpH['Email'] || '' };
  }
  const emp = sheetRows('Employees').find(function (e) {
    return String(e['Email']).toLowerCase() === address;
  });
  if (!emp) return { source: 'Employee', hrbp: '', empId: '', managerId: '', centre: '', cluster: '', shift: '', erPartner: '' };
  const centre = sheetRows('Centres').find(function (c) { return c['Centre ID'] === emp['Centre ID']; }) || {};
  const erp = sheetRows('Staff').find(function (s) {
    return s['Role'] === 'ER Partner' && s['Cluster'] === centre['Cluster'];
  }) || {};
  return { source: 'Employee', hrbp: '', empId: emp['Employee ID'], managerId: emp['Manager ID'], centre: emp['Centre ID'],
    cluster: centre['Cluster'] || '', shift: emp['Shift'], erPartner: erp['Email'] || '' };
}

// Emails the ER partner with central ER (and an HRBP sender) in cc, or central ER if there is no ER partner.
// It names the case and centre only, with nothing from the complaint.
function sendAlert(caseId, r) {
  const central = sheetRows('Staff')
    .filter(function (s) { return s['Role'] === 'Central ER' && s['Email']; })
    .map(function (s) { return s['Email']; }).join(',');
  const to = r.erPartner || central;
  if (!to) return;
  const where = r.source === 'HRBP' ? ' from an HRBP'
    : (r.centre ? ' from centre ' + r.centre : ' from someone not in the employee list');
  const cc = [r.erPartner ? central : '', r.hrbp].filter(String).join(',');
  const options = cc ? { cc: cc } : {};
  MailApp.sendEmail(to, 'New emailed ER case ' + caseId,
    'A complaint came in by email' + where + ' and was logged as ' + caseId +
    '. Open the app to triage it: add the case type, severity and HRBP.', options);
}

// If the email names an employee ID such as E00010, fills in that employee's
// centre, cluster, shift, manager and ER partner.
function addNamedEmployee(r, text) {
  const m = text.match(/\bE\d{5}\b/i);
  if (!m) return;
  const emp = sheetRows('Employees').find(function (e) { return e['Employee ID'] === m[0].toUpperCase(); });
  if (!emp) return;
  const centre = sheetRows('Centres').find(function (c) { return c['Centre ID'] === emp['Centre ID']; }) || {};
  const erp = sheetRows('Staff').find(function (s) {
    return s['Role'] === 'ER Partner' && s['Cluster'] === centre['Cluster'];
  }) || {};
  r.empId = emp['Employee ID'];
  r.managerId = emp['Manager ID'];
  r.centre = emp['Centre ID'];
  r.cluster = centre['Cluster'] || r.cluster;
  r.shift = emp['Shift'];
  if (erp['Email']) r.erPartner = erp['Email'];
}

// Reads a tab into rows keyed by column name.
function sheetRows(name) {
  const data = SpreadsheetApp.getActive().getSheetByName(name).getDataRange().getValues();
  return data.slice(1).map(function (row) {
    const o = {};
    data[0].forEach(function (h, i) { o[h] = row[i]; });
    return o;
  });
}

function startWatching() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('logEmailCases').timeBased().everyMinutes(10).create();
}
```

**3. Turn it on**

1. In the function list at the top of the editor, pick `startWatching` and click Run.
2. Google asks for permission to read your Gmail, send email as you and edit the sheet. Choose your account. If it says Google hasn't verified the app, click Advanced, then go to the project. This is normal for a script you wrote yourself.
3. From now on the script checks the label every 10 minutes. To test it straight away, pick `logEmailCases` and click Run.

**4. Test it**

1. From any `other account, send an email to your Gmail with ER case in the subject`.
2. Run `logEmailCases`, or wait up to 10 minutes.
3. A new row appears in Cases. In AppSheet, click Sync and the case shows as Raised.

**How it behaves in the app**

- If the sender's address is in Employees, the case comes in with the employee, centre, cluster and ER partner filled in. Case type, severity and HRBP start blank. The ER partner fills them in at triage, and the Target Close Date recalculates when the case is saved in the app. If the email names an employee ID such as E00010, the case takes that employee’s details instead. If neither gives an employee, the centre starts blank too and central ER triages it. If the sender is an HRBP in the Staff tab, Source becomes HRBP and the case is assigned to them, the centre fills in when they cover only one, and their cluster's ER partner gets the alert with them in cc.
- Frontline HRBPs can't see the case until it has a case type, because the step 5 filter hides untriaged cases from them. That keeps a complaint that might be POSH away from them until the ER partner has looked at it.
- The summary holds the sender's address and the first 800 characters of the email.
- Each emailed case sends a short alert to the ER partner for the sender's cluster, with central ER in cc. If the sender isn't in Employees, central ER gets it alone. It gives the case ID and centre only, never the complaint text, because an untriaged complaint could be POSH. The New case alert bot doesn't fire for these rows, since the script writes to the sheet, not the app. Alerts to example.com addresses bounce back to your inbox, so put your own address in a Staff row to see one arrive.
- To stop it, open Apps Script, go to Triggers (the clock icon) and delete the trigger.

## 8c. Show cause, sign-off and letters

This adds the paperwork that sits inside Investigating and Decision: the show cause notice, a reminder before the reply is due, sign-off on the response, and the decision letter. Each step records its own date, so you can later see how long employees take to reply and how long sign-offs take. POSH cases stay out of this flow, because the ICC runs its own notices and timelines.

### 1. New columns and the Sign-offs tab

A workbook built with `scripts/build_tracker.py` already has these columns and the Sign-offs tab, with no data in the new columns. You only need to set them up in AppSheet as below.

These are already in the sheet.

- **Cases, columns Z to AD:** Allegation, Show Cause Sent On, Reply Due, Reply Received On, Letter Sent On.
- **New Sign-offs tab:** Sign-off ID, Case ID, Approver, Role, Decision, Signed On, Comment.

In AppSheet, open Data, then Cases, and click Regenerate schema. Set the types:

| Column | Type and settings |
| --- | --- |
| Allegation | LongText. The ER partner writes what the employee is accused of, exactly as it will appear in the show cause notice. Follow Writing the Allegation, below this table. To show ER partners a link to the allegation template in the form, add a virtual column named **Allegation guide** of type Show with Category Url. Put the link in its App formula as `HYPERLINK("<template link>", "Open the allegation template")`, set its Show? to `AND(CONTEXT("ViewType") = "Form", IN(LOOKUP(USEREMAIL(), "Staff", "Email", "Role"), LIST("ER Partner", "Central ER")))`, and place it just above Allegation in the form’s column order. Editable If, so only ER can write it and it locks once the notice goes: `AND(IN(LOOKUP(USEREMAIL(), "Staff", "Email", "Role"), LIST("ER Partner", "Central ER")), ISBLANK([Show Cause Sent On]))` |
| Show Cause Sent On, Reply Due, Reply Received On, Letter Sent On | Date. Keep Editable on, because a button can only set a column that is editable. To stop people typing in them, set Show? to `CONTEXT("ViewType") <> "Form"`, so they show on the case but not in the edit form. |

**Writing the Allegation**

The Allegation is the charge that the rest of the process rests on. The reply, any enquiry and the decision can only deal with what it says. A vague or prejudged charge is the most common reason a disciplinary decision is set aside. Write it so that:

- It states facts, not conclusions: what happened, with the date, time and place. Write “did not report for the 22:00 shift on 3, 4 and 5 March 2026”, not “is habitually absent” or “showed gross negligence”.
- It names the rule that would be breached if the facts are proved, such as a clause of the Code of Conduct, the attendance policy or the certified standing orders.
- It is written as alleged, never as proven, and names no penalty.
- Each charge is a separate, numbered point when there is more than one.
- It covers only what the investigation found evidence for. Anything left out can’t be used in the decision later.
- It leaves out the complainant’s and witnesses’ names where naming them could expose them, and any other employee’s personal details.
- It uses plain words the employee will understand.

Example: “It is alleged that you did not report for your scheduled 22:00 to 07:00 shift at Gurugram Two on 3, 4 and 5 March 2026, and did not inform your team leader or apply for leave. If proved, this would breach clause 4.2 (Attendance and leave) of the Code of Conduct.”

This follows common practice in India for natural justice and standing orders. Have Legal approve the notice wording before real use.

Then add the Sign-offs tab as a table: in Data, click the + next to the Data heading, choose Google Sheets, pick your tracker sheet, then pick the Sign-offs tab and click Add to app. Set its columns:

| Column | Type and settings |
| --- | --- |
| Sign-off ID | Text, Key on, Initial value UNIQUEID(), Show off |
| Case ID | Ref to Cases, with Is a part of turned on. This adds a Related Sign-offs list on each case. |
| Approver | Ref to Staff |
| Role | Enum: ER Partner, HRBP, Business head, Legal |
| Decision | Enum: Approved, Changes needed. Editable If, so only the named approver can sign: `[Approver].[Email] = USEREMAIL()` |
| Signed On | DateTime. Keep Editable on, because the Approve and Ask for changes buttons set it. Set Show? to `CONTEXT("ViewType") <> "Form"` so nobody types in it. |
| Comment | LongText |

Add a security filter on **Sign-offs**: click Security (the shield icon on the left), open Security filters, click Sign-offs and paste the formula below. Then click Save. People then see only the sign-offs on cases they can already see, and an approver always sees their own.

```
OR(
  [Approver].[Email] = USEREMAIL(),
  IN([Case ID], Cases[Case ID])
)
```

### 2. New buttons

In Actions, add these, each of the type that sets the values of some columns in this row.

| Button | Table | Shows when | Sets |
| --- | --- | --- | --- |
| Send show cause | Cases | AND(\[Status\] = “Investigating”, \[Case Type\] <> “POSH”, ISNOTBLANK(\[Allegation\]), ISBLANK(\[Show Cause Sent On\])) | Show Cause Sent On = TODAY(), Reply Due = WORKDAY(TODAY(), 5) |
| Record reply | Cases | AND(ISNOTBLANK(\[Show Cause Sent On\]), ISBLANK(\[Reply Received On\])) | Reply Received On = TODAY() |
| Approve | Sign-offs | AND(\[Approver\].\[Email\] = USEREMAIL(), ISBLANK(\[Decision\])) | Decision = “Approved”, Signed On = NOW() |
| Ask for changes | Sign-offs | AND(\[Approver\].\[Email\] = USEREMAIL(), ISBLANK(\[Decision\])) | Decision = “Changes needed”, Signed On = NOW() |
| Mark letter sent | Cases | Optional: the Decision letter bot sets this itself (step 4) | Letter Sent On = TODAY() |

**Send reminder**, so the ER partner can chase a reply whenever they choose, on top of the automatic one:

1. In the tracker sheet’s Cases tab, add a column header **Last Reminder On** after Letter Sent On. In AppSheet, open Data > Cases and click Regenerate schema. Set the new column to DateTime, keep Editable on, and set Show? to `CONTEXT("ViewType") <> "Form"`.
2. In Actions, add **Send reminder** on Cases, of the type that sets the values of some columns in this row. Set Last Reminder On = `NOW()`. Under Behavior, turn on Needs confirmation, and in “Only if this condition is true” paste: `AND(ISNOTBLANK([Show Cause Sent On]), ISBLANK([Reply Received On]))`
3. Add the Manual reminder bot in step 4 below, which sends the email each time the button is pressed.

For POSH cases, add no Sign-offs rows: the decision follows the ICC report, and a sign-off row would email the approver about the case. If you want the app to stop it, set the Sign-offs table's Case ID column Valid If to `[Case ID].[Case Type] <> "POSH"`.

Then change when the Record Decision button from step 4 shows, so a case reaches Decision only after everyone added has approved. Go to Actions > Cases > Record Decision, open Behavior, and replace what is in “Only if this condition is true” with:

`AND([Status] = "Investigating", ISNOTBLANK([Outcome]), OR([Case Type] = "POSH", AND(COUNT([Related Sign-offs]) > 0, COUNT(SELECT([Related Sign-offs][Sign-off ID], [Decision] <> "Approved")) = 0)))`

### 3. Letter templates

The `assets/letters` folder has three templates: show cause letter, decision letter, and decision letter DRAFT for sign-off. Paste each one into a new Google Doc, so AppSheet can use it. Each has fields such as <<\[Case ID\]>> and <<\[Allegation\]>> that AppSheet fills in. The decision letter shows a different paragraph for a warning, a termination and no action. The DRAFT copy is the same letter marked as a draft, for approvers; its fields start with \[Case ID\]. because it is sent from the Sign-offs table. If you change the decision letter’s wording, make the same change in the DRAFT copy. Edit the wording freely, but keep the parts in double angle brackets as they are.

These templates are examples and have not been legally reviewed. You can use your own approved letters instead: copy their wording into a Google Doc and add the same fields. For free Indian HR policy templates, see the [TAAS Partners HR Policy Library](https://taaspartners.com/hr-policy-library).

### 4. Four more bots

Add these in Automation next to the three from step 8.

**Show cause letter**

- Event: data change on Cases, updates only. Condition: AND(ISNOTBLANK(\[Show Cause Sent On\]), ISBLANK(\[\_THISROW\_BEFORE\].\[Show Cause Sent On\]))
- Task: send an email to \[Employee ID\].\[Email\], with \[ER Partner\] in cc. Subject: Show cause notice, <<\[Case ID\]>>.
- Under Attachment, pick the show cause letter template and set the content type to PDF. For Email body, paste the text below this list.

```
Dear <<[Employee ID].[Name]>>,

Please find attached a show cause notice for case <<[Case ID]>>, issued on <<[Show Cause Sent On]>>.

Please read it carefully and send your written reply to <<[ER Partner].[Name]>> at <<[ER Partner].[Email]>> by <<[Reply Due]>>. If no reply is received by then, the matter may be decided on the information available.

If you have any questions about this process, or need more time to reply, please contact <<[ER Partner].[Name]>> before the due date.

This notice is confidential. Please keep it and the matter it concerns private.

Regards,
Employee Relations
(demo)
```

**Reply reminder**

- Event: scheduled, every day at 9 AM, for each row in Cases.
- Filter: AND(ISNOTBLANK(\[Show Cause Sent On\]), ISBLANK(\[Reply Received On\]), \[Reply Due\] = TODAY() + 1)
- Task: send an email to \[Employee ID\].\[Email\], with \[ER Partner\] in cc. Subject: Reminder: reply to show cause notice <<\[Case ID\]>> due <<\[Reply Due\]>>. For Email body, paste the text below this list.

```
Dear <<[Employee ID].[Name]>>,

This is a reminder that your written reply to the show cause notice for case <<[Case ID]>>, issued on <<[Show Cause Sent On]>>, is due by <<[Reply Due]>>.

Please send your reply to <<[ER Partner].[Name]>> at <<[ER Partner].[Email]>>. If no reply is received by then, the matter may be decided on the information available.

If you need more time to reply, please contact <<[ER Partner].[Name]>> before the due date.

This matter is confidential. Please keep it private.

Regards,
Employee Relations
(demo)
```

**No reply received**

- Event: scheduled, every day at 9 AM, for each row in Cases.
- Filter: AND(ISNOTBLANK(\[Show Cause Sent On\]), ISBLANK(\[Reply Received On\]), \[Reply Due\] = TODAY() - 1)
- Task: send an email to \[ER Partner\].\[Email\] only. Subject: No reply received: show cause notice <<\[Case ID\]>>. For Email body, paste the text below this list.

```
Hi <<[ER Partner].[Name]>>,

No reply has been recorded for the show cause notice on case <<[Case ID]>>. The notice went to <<[Employee ID].[Name]>> (<<[Employee ID]>>) at <<[Centre ID].[Centre Name]>> on <<[Show Cause Sent On]>>, and the reply was due by <<[Reply Due]>>.

Next steps:
- If a reply did come in, open the case, press Record reply and note the main points in Summary.
- If not, check whether the employee asked for more time or was on leave before you decide to go ahead on the information available.

Open the case: <<LINKTOROW([Case ID], "Cases_Detail")>>

This is an automated message from the ER Case Tracker (demo).
```

**Manual reminder** (sent by the Send reminder button)

- Event: data change on Cases, updates only. Condition: `AND(ISNOTBLANK([Last Reminder On]), [Last Reminder On] <> [_THISROW_BEFORE].[Last Reminder On])`
- Task: send an email to \[Employee ID\].\[Email\], with \[ER Partner\] in cc. Subject: Reminder: reply to show cause notice <<\[Case ID\]>>. For Email body, paste the text below this list.

```
Dear <<[Employee ID].[Name]>>,

We have not yet received your written reply to the show cause notice for case <<[Case ID]>>, issued on <<[Show Cause Sent On]>>. The reply date given in the notice is <<[Reply Due]>>.

Please send your reply to <<[ER Partner].[Name]>> at <<[ER Partner].[Email]>> as soon as you can. If no reply is received, the matter may be decided on the information available.

If you need more time or have any difficulty replying, please contact <<[ER Partner].[Name]>>.

This matter is confidential. Please keep it private.

Regards,
Employee Relations
(demo)
```

**Sign-off request**

- Event: data change on Sign-offs, adds only.
- Task: send an email to \[Approver\].\[Email\]. Subject: Sign-off needed: case <<\[Case ID\]>>. Under Attachment, pick the decision letter DRAFT for sign-off template and set the content type to PDF, so each approver reviews the exact letter that will go out. For Email body, paste the text below this list. It leaves the summary and the employee’s reply out on purpose, so they stay inside the app.

```
Hi <<[Approver].[Name]>>,

Your sign-off is needed on case <<[Case ID]>>, as <<[Role]>>. You are signing off both the outcome and the decision letter.

Case type: <<[Case ID].[Case Type]>>
Centre: <<[Case ID].[Centre ID]>>
Proposed outcome: <<[Case ID].[Outcome]>>
ER partner: <<[Case ID].[ER Partner].[Name]>>

The draft decision letter is attached. It has not been sent to the employee.

Please open the case and read the investigation summary and the employee's reply, then read the attached letter. Under Sign-offs, open your row and press Approve if you agree with both, or Ask for changes. If you ask for changes, add a short note in Comment saying whether it is the outcome or the letter wording, so the ER partner knows what to look at.

Open the case: <<LINKTOROW([Case ID], "Cases_Detail")>>

This case is confidential. Please don't forward this email or the attachment.

This is an automated message from the ER Case Tracker (demo).
```

**Decision letter**

- Event: data change on Cases, updates only. Condition: AND(\[Status\] = “Decision”, \[\_THISROW\_BEFORE\].\[Status\] <> “Decision”, \[Case Type\] <> “POSH”)
- Step 1: send an email to \[Employee ID\].\[Email\], with \[ER Partner\] and \[Assigned HRBP\] in cc, and the decision letter template attached as a PDF. Subject: Outcome of case <<\[Case ID\]>>. For Email body, paste the text below this list.
- Step 2: below Step 1, click + Add a step and name it Mark letter sent. For the step type pick Run a data action, then Set row values. Click Add, choose the column Letter Sent On and set its value to TODAY(). The step runs right after the email goes and fills in the date on the same case. Letter Sent On must keep Editable on (Data > Columns > Cases), or the step can’t write to it. With this, you don’t need the separate Mark letter sent action in the table above; if you already made it, you can delete it or leave it.

```
Dear <<[Employee ID].[Name]>>,

Please find attached a letter setting out the outcome of case <<[Case ID]>>, following the show cause notice issued on <<[Show Cause Sent On]>> and your reply.

Please read the letter carefully. If you disagree with the outcome, you may appeal in writing to Employee Relations within 7 days of the date of the letter.

If you have any questions, please contact <<[ER Partner].[Name]>> at <<[ER Partner].[Email]>>.

This letter is confidential. Please keep it and the matter it concerns private.

Regards,
Employee Relations
(demo)
```

The employee addresses in the Employees tab are made up, so letters bounce. To see one arrive, put a second address of your own in one employee’s Email cell and run that case through.

### 5. How a case runs now

1. Start investigation, as before.
2. The ER partner writes the Allegation and presses Send show cause. The employee gets the notice as a PDF, with a reply date five working days away.
3. The day before the reply is due, the employee gets a reminder. If nothing comes, the ER partner hears the day after.
4. When the reply comes in, the ER partner presses Record reply and notes the main points in Summary.
5. The ER partner picks the Outcome, then adds a sign-off row for each approver, such as the HRBP and the business head. Each one gets an email, opens the case and presses Approve or Ask for changes.
6. Once everyone has approved, Record decision appears. Pressing it sends the decision letter and fills in Letter Sent On.
7. Close case, as before.

### 6. What this lets you measure

Add these virtual columns to Cases to see where time goes:

| Virtual column | App formula |
| --- | --- |
| Days to reply | IF(ISBLANK(\[Reply Received On\]), “”, HOUR(\[Reply Received On\] - \[Show Cause Sent On\]) / 24) |
| Days in sign-off | IF(ISBLANK(\[Decision On\]), “”, HOUR(\[Decision On\] - \[Reply Received On\]) / 24) |
| Days to letter | IF(ISBLANK(\[Letter Sent On\]), “”, HOUR(\[Letter Sent On\] - \[Decision On\]) / 24) |

The dates also sit in the sheet, so your AI tool can work out the same gaps by centre, case type or ER partner.

## 8d. ER Effectiveness dashboard

This checks whether closed cases ended with an outcome that fits their sub type and severity, and flags patterns worth a second look. It answers two questions: are centres consistent, and are any ER partners closing serious cases too lightly? Treat every flag as “for review”, not as a finding against anyone.

### Step by step in AppSheet

Work in this order, because each part uses the one before it. The formulas are in the numbered parts below; copy them from there.

**A. Add the Outcome Guide table**

1. In the left bar, click **Data**, then the **+** next to Tables, then **Add table**.
2. Pick the **ER Case Tracker (demo)** sheet, then the **Outcome Guide** tab.
3. When it asks what users can do, choose **Read-only**.
4. Open the table’s columns. Tick **KEY** on Key and **LABEL** on Sub Type only. Every column shows these tick boxes, but each one is ticked on a single column: leave KEY and LABEL unticked on all the others. Set every column’s Type to Text (check Acceptable Outcomes: AppSheet sometimes makes it a list) and the other tick boxes as they are.
5. If AppSheet creates a view for this table, set that view’s Position to **ref**.

**B. Add two virtual columns to Cases**

1. In **Data**, click **Cases** to open its columns.
2. Click **Add virtual column**.
3. Column name: **Consistency Tag**. Paste the Consistency Tag formula from part 2 into App formula. Set Type to **Text**. Click Done.
4. Click **Add virtual column** again. Name it **Review Flag**, paste the Review Flag formula, set Type to **Text** and click Done.
5. Save, then open any closed case in the preview. Consistency Tag should read Consistent or Outlier.

**C. Add three virtual columns to Centres**

1. In **Data**, click **Centres**, then **Add virtual column**.
2. Add **Closed Cases** (Type Number), then **Outliers** (Number), then **Outlier Rate** (Percent), in that order, with the formulas from part 3.
3. Save.

**D. Add three slices**

1. In **Data**, click the **+** next to **Cases** and choose **Add slice**.
2. Name it **Flagged cases**. Row filter condition: `ISNOTBLANK([Review Flag])`. Leave the columns as they are.
3. Add one more slice on Cases called **Closed cases**, with the condition `[Status] = "Closed"`. Skip this if you already have it.
4. Click the **+** next to **Centres**, choose **Add slice**, name it **Centres with 5+ closed** and use `[Closed Cases] >= 5`.

**E. Build the four views**

For each one, click **Views** in the left bar, then **+**, then **Create a new view**.

1. **Outliers by Centre:** For this data, Centres with 5+ closed. View type **chart**. Chart type **Column series**. Chart columns: **Outlier Rate**. Position **ref**.
2. **Consistency by Centre:** For this data, Closed cases. View type **table**. Under Group by, click Add and pick **Centre ID**, then **Consistency Tag**, then **Sub Type**. Set Group aggregate to **COUNT**. Under Column order, keep Case ID, Severity, Outcome and ER Partner. Position **ref**.
3. **Flags by ER Partner:** For this data, Flagged cases. View type **chart**. Chart type **Bar**. Chart columns: **ER Partner**. Position **ref**.
4. **Flagged Cases:** For this data, Flagged cases. View type **table**. Group by **Review Flag**, aggregate **COUNT**. Show Case ID, Centre ID, Sub Type, Severity, Outcome and ER Partner. Position **ref**.

**F. Put them on one dashboard**

1. Click **Views**, then **+**, then **Create a new view**. Name it **ER Effectiveness**.
2. View type **dashboard**. Position **menu**.
3. Under View entries, click Add and pick the four views from step E.
4. Turn on **Use tabs in mobile view**, so each chart gets a full screen on a phone.
5. Drag it under ER Dashboard in the menu order.

**G. Add the two colour rules**

1. Open **Format rules** (in the Views panel; in the older editor it is under UX). Click **+**.
2. For this data, Cases. Condition `[Consistency Tag] = "Outlier"`. Format these columns: Consistency Tag. Text colour **orange**.
3. Add a second rule on Cases. Condition `ISNOTBLANK([Review Flag])`. Format these columns: Review Flag. Text colour **red**.
4. Save the app.

**H. Check it**

1. In the preview, open **ER Effectiveness**. With the demo data, Bogota One should have the highest outlier rate, followed by Indore One.
2. Use **Preview app as** with erp.south@example.com. You should see only South cases and South’s flags.

**I. Add open and closed cases by ER partner**

This shows each ER partner’s caseload: how many cases they hold and what share is still open.

1. In Data, open the **Staff** table and add seven virtual columns. Click **+ Add virtual column** for each and paste the formula.
   - **Total Cases** (Type Number): `COUNT(SELECT(Cases[Case ID], [ER Partner] = [_THISROW].[Email]))`
   - **Open Cases** (Type Number): `COUNT(SELECT(Cases[Case ID], AND([ER Partner] = [_THISROW].[Email], [Status] <> "Closed")))`
   - **Closed Cases** (Type Number): `COUNT(SELECT(Cases[Case ID], AND([ER Partner] = [_THISROW].[Email], [Status] = "Closed")))`
   - **Open %** (Type Percent): `IF([Total Cases] = 0, 0, DECIMAL([Open Cases]) / [Total Cases])`
   - **Closed %** (Type Percent): `IF([Total Cases] = 0, 0, DECIMAL([Closed Cases]) / [Total Cases])`
   - **Overdue Cases** (Type Number), open cases past their target close date: `COUNT(SELECT(Cases[Case ID], AND([ER Partner] = [_THISROW].[Email], [Status] <> "Closed", [Overdue])))`
   - **Overdue %** (Type Percent), the share of open cases that are overdue: `IF([Open Cases] = 0, 0, DECIMAL([Overdue Cases]) / [Open Cases])`
2. Add the counts first and the two percentages last, because the percentages read the counts. Set Open %, Closed % and Overdue % to Type Percent, not Number: a Number column rounds 0.10 down to 0.
3. In Data, click **+** next to Staff, choose **Add slice**, name it **ER partners**, and set Row filter to `AND([Role] = "ER Partner", OR(LOOKUP(USEREMAIL(), "Staff", "Email", "Role") = "Central ER", [Email] = USEREMAIL()))`. Central ER sees every ER partner, and each ER partner sees only their own row.
4. In Views, click **+**, then **Create a new view**. Name it **Caseload by ER Partner**, For this data **ER partners**, View type **table**, Position **ref**. Under Column order pick Name, Cluster, Total Cases, Open Cases, Open %, Closed %, Overdue Cases, Overdue %. Sort by Overdue % descending.
5. Open the **ER Effectiveness** dashboard view and add **Caseload by ER Partner** to its view entries. Save.
6. Check it: on the demo data, the open cases are South 13, North 7, West 6, East 4 and International 3. On 18 December 2026 the overdue cases were South 5 (38%), North 2 (29%), East 1 (25%), West 1 (17%) and International 0. Overdue counts change daily, because they compare target dates with today.

### 1. Add the Outcome Guide table

The sheet now has an **Outcome Guide** tab with one row for each sub type and severity. Its columns are Key (sub type and severity joined by a bar, such as Substance at work|Low), Case Type, Sub Type, Severity, Acceptable Outcomes (separated by semicolons, no spaces) and Serious (Y or N).

To change what counts as consistent, edit Acceptable Outcomes on that tab. Keep the outcome names exactly as they are in the Outcome list.

In AppSheet, open Data, add the **Outcome Guide** table, make **Key** the key column and set the table to read-only.

### 2. Two virtual columns on Cases

**Consistency Tag** (Text). Consistent means the outcome is on the guide’s list for that sub type and severity, Outlier means it isn’t:

```
IF([Status] <> "Closed", "",
  IF(ISBLANK(LOOKUP(CONCATENATE([_THISROW].[Sub Type], "|", [_THISROW].[Severity]), "Outcome Guide", "Key", "Acceptable Outcomes")), "No guide",
    IF(CONTAINS(CONCATENATE(";", TEXT(LOOKUP(CONCATENATE([_THISROW].[Sub Type], "|", [_THISROW].[Severity]), "Outcome Guide", "Key", "Acceptable Outcomes")), ";"), CONCATENATE(";", [Outcome], ";")),
      "Consistent", "Outlier")))
```

**Review Flag** (Text). It names the pattern a reviewer should look at, and stays blank when nothing stands out:

```
IF([Status] <> "Closed", "",
  IFS(
    AND(LOOKUP(CONCATENATE([_THISROW].[Sub Type], "|", [_THISROW].[Severity]), "Outcome Guide", "Key", "Serious") = "Y", [Severity] = "Low"), "Severity too low",
    AND(LOOKUP(CONCATENATE([_THISROW].[Sub Type], "|", [_THISROW].[Severity]), "Outcome Guide", "Key", "Serious") = "Y", IN([Outcome], LIST("Counselling", "Resolved informally"))), "Outcome too light",
    AND([Outcome] = "No case to answer", ISNOTBLANK([Investigation Start])), "Wrong closure label",
    AND([Severity] = "High", [Outcome] = "No case to answer"), "Severity and outcome mismatch",
    AND([Severity] = "Low", IN([Outcome], LIST("Termination", "Substantiated: termination"))), "Severity and outcome mismatch"
  ))
```

What each flag means:

- **Severity too low:** a serious sub type (substance at work, fraud, data breach, physical or quid pro quo harassment) logged as Low.
- **Outcome too light:** a serious sub type closed with counselling or an informal resolution. Settlement by conciliation in a POSH case is the complainant’s choice, so it is never flagged.
- **Wrong closure label:** an investigation was started but the case closed as No case to answer. If the evidence fell short, the right label is Not substantiated.
- **Severity and outcome mismatch:** a High case closed as No case to answer, or a Low case that ended in termination.

### 3. Three virtual columns on Centres

- **Closed Cases** (Number): `COUNT(SELECT(Cases[Case ID], AND([Centre ID] = [_THISROW].[Centre ID], [Status] = "Closed")))`
- **Outliers** (Number): `COUNT(SELECT(Cases[Case ID], AND([Centre ID] = [_THISROW].[Centre ID], [Consistency Tag] = "Outlier")))`
- **Outlier Rate** (Percent): `IF([Closed Cases] = 0, 0, DECIMAL([Outliers]) / [Closed Cases])`

### 4. Two slices

- **Flagged cases** on Cases: `ISNOTBLANK([Review Flag])`
- **Centres with 5+ closed** on Centres: `[Closed Cases] >= 5`. This keeps a centre with one or two cases from showing a 100% outlier rate.

### 5. Views and the dashboard

Set the Position of the first four views to **ref**, so they show only inside the dashboard.

1. **Outliers by Centre:** a chart on the Centres with 5+ closed slice. Chart type Column series, chart column Outlier Rate, label Centre Name.
2. **Consistency by Centre:** a table on Cases, grouped by Centre ID, then Consistency Tag, then Sub Type. Show Case ID, Severity, Outcome and ER Partner. Add a filter for closed cases, or build it on a Closed cases slice.
3. **Flags by ER Partner:** a chart on the Flagged cases slice. Chart type Bar, chart column ER Partner.
4. **Flagged Cases:** a table on the Flagged cases slice, grouped by Review Flag. Show Case ID, Centre ID, Sub Type, Severity, Outcome and ER Partner.
5. **ER Effectiveness:** a dashboard that holds the four views above. Put it in the menu, after ER Dashboard.

### 6. Format rules

- `[Consistency Tag] = "Outlier"`: Consistency Tag in orange.
- `ISNOTBLANK([Review Flag])`: Review Flag in red.

Since ER partners only see their own cluster, each partner sees their own outliers and flags, while Central ER sees every centre.

## 9. A three-minute walkthrough

1. Open the app as an HRBP and raise a new case from the form. The HRBP, ER partner, target date and case ID fill themselves in.
2. Switch to the ER partner and show the new case alert email, then move the case through Triage and Start investigation.
3. Switch to central ER and open the dashboard: the ageing chart, the three hotspot centres, and POSH by centre.
4. Open Consistency and point to Nagpur One closing attendance cases with final warnings far more often than other centres. That is the conversation about a common discipline guide.
5. Close on the weekly summary: one email a month-end ER review can run from.

## 10. Before you share it

- Keep the sheet and the app private while you build. To show it to someone, share your screen rather than the app link.
- Keep the name and labels saying demo, so nobody mistakes the data for real cases.
- AppSheet is free to build and test with a few users. It asks for a paid plan only when you deploy an app to a wider team, which a demo does not need.

## Optional: analytics in Looker Studio

AppSheet runs the process (intake, status flow, access, alerts). Looker Studio is free, reads the same Google Sheet and draws the analysis AppSheet can’t: real trend lines, status stacked by week and an outcome heatmap. Reports start private, so keep this one private like the sheet.

**Connect the sheet (5 minutes)**

1. Go to lookerstudio.google.com, signed in to the account that owns the sheet, and click Blank report.
2. Under Add data, pick Google Sheets, choose the tracker sheet, pick the Cases tab, keep “Use first row as headers” ticked and click Add.
3. Click Resource > Manage added data sources > Edit. Check that Date Raised and Closed On show as Date. If one shows as Text, change it to Date (YYYYMMDD) and click Done.

**Page controls (filters for the whole page)**

4. Add a Date range control, then drop-down list controls for Case Type, Cluster and Centre ID. Every chart on the page then filters together.

**Chart 1: weekly trend with a trend line**

5. Add a chart > Time series. Dimension: Date Raised. Click the calendar icon beside it and set the type to ISO Year Week. Metric: Record Count.
6. Optional: Breakdown dimension Case Type, for one line per type.
7. Style tab > Series #1 > Trendline: Linear.

**Chart 2: status by week**

8. Add a chart > Stacked column. Dimension: Date Raised as ISO Year Week. Breakdown dimension: Status. Metric: Record Count.

**Chart 3: case type by centre**

9. Add a chart > Stacked bar. Dimension: Centre ID. Breakdown dimension: Case Type. Metric: Record Count. Sort by Record Count, descending. Picking POSH or Attendance in the Case Type control turns this into POSH by centre or attendance by centre.

**Chart 4: how centres handle similar cases**

10. Add a chart > Pivot table with heatmap. Row dimension: Centre ID. Column dimension: Outcome. Metric: Record Count.
11. In the chart’s Setup, under Filter, add a filter: Include, Status, Equal to, Closed.
12. Add drop-down list controls for Sub Type and Severity. Pick, for example, Shift no-show and Medium, and the heatmap shows which centres give harsher outcomes for the same kind of case.

**Tips**

- New cases appear when the report refreshes, usually within 15 minutes. To see them now, click the three dots at the top right and choose Refresh data.
- Rename the report ER Case Analytics (demo). Show it next to the AppSheet app: the app handles the cases, the report shows the patterns.
