---
name: er-case-desk
description: Employee relations (ER) case management for HR teams. Use when someone asks to set up an ER or disciplinary case tracker, analyse ER case data for outcome consistency, outliers, review flags, ageing or overdue cases, time spent at each stage or approval bottlenecks, draft an allegation, show cause notice or decision letter, or build an ER case app in Google AppSheet. Works from Excel, Google Sheets or CSV exports.
---

# ER Case Desk

Helps an HR or employee relations team run cases the same way every time, check that similar cases end with similar outcomes, and see where cases slow down. Five jobs:

1. **Build a tracker:** an Excel workbook (also works in Google Sheets) with cases, centres, staff, targets, drop-downs and an outcome guide.
2. **ER effectiveness report:** from any case file, tag closed cases Consistent or Outlier, raise review flags, rank centres by outlier rate, and show caseload and overdue cases by ER partner.
3. **ER efficiency report:** time spent at each stage, the show cause cycle, open cases stuck in a stage, and approval bottlenecks by role and approver.
4. **Draft case documents:** allegation, show cause notice, decision letter.
5. **Build the app:** step-by-step Google AppSheet setup.

All bundled data is made up. Never mix real case data into the demo files, and never put real case details into anything public.

## 1. Build a tracker

```bash
python scripts/build_tracker.py --demo  -o ER_Case_Tracker_demo.xlsx   # 430 made-up cases
python scripts/build_tracker.py --blank -o ER_Case_Tracker.xlsx        # empty, ready for real use
```

Add `--outcome-guide my-guide.csv` to use the organisation's own guide. Cases gets formula columns for Days Open, Past Target and Consistency Tag, and drop-downs from the Lists tab. Read `references/data-model.md` for every column and value. Before building a blank tracker, ask whether the case types, sub types, severities and targets fit the organisation; edit `assets/demo/lists.csv`, `targets.csv` and `outcome-guide.csv` copies to match.

## 2. ER effectiveness report

```bash
python scripts/er_effectiveness.py TRACKER.xlsx --today YYYY-MM-DD --md report.md --xlsx report.xlsx
python scripts/er_effectiveness.py path/to/csv-folder   # cases.csv, outcome-guide.csv, centres.csv, staff.csv
```

It needs a Cases table and an Outcome Guide; Centres and Staff add names. If the user's file has different column names, map them to the names in `references/data-model.md` first (copy, rename, then run). If they have no outcome guide, start from `assets/demo/outcome-guide.csv`, show it to them, and ask which rows to change before you run the report, because the guide decides what counts as an outlier.

When you present the results:

- Lead with the overall outlier rate and the one or two patterns that stand out.
- Say plainly that flags and outliers are prompts for review, not findings against any ER partner or centre.
- Rank centres only when they have at least 5 closed cases.
- Overdue counts depend on the report date; state it.

`references/consistency-rules.md` explains every tag, flag and measure.

## 3. ER efficiency report

```bash
python scripts/er_efficiency.py TRACKER.xlsx --md efficiency.md --xlsx efficiency.xlsx
python scripts/er_efficiency.py path/to/csv-folder --today 2026-12-18 --signoff-sla 3   # cases.csv, sign-offs.csv, staff.csv
```

It needs a Cases table with the stage dates (Date Raised, Triaged On, Investigation Start, Decision On, Closed On). Show cause dates and a Sign-offs table add the rest. What it measures:

- **Time at each stage:** median and 90th percentile days for triage, waiting to start the investigation, investigation to decision, and decision to closure, with each stage's share of the total. The longest stage is the bottleneck. Also by case type and by ER partner.
- **Show cause cycle:** days from investigation start to notice, employee reply time, replies after the due date, cases decided with no reply, and reply to decision. Lists open notices still waiting for a reply.
- **Stuck cases:** open cases that have been in their current stage longer than the 90th percentile for that stage and case type, so POSH is compared with POSH.
- **Approval bottlenecks:** for each approver role and each approver, median days to sign (Signed On minus Requested On), the share over the sign-off target (default 3 days), how often they ask for changes, what's pending now and the oldest wait. Also the share of investigation-to-decision time spent waiting for sign-off, and every sign-off pending now.

If Sign-offs has no Requested On column, approval time is counted from the employee's reply date and the report says so; suggest adding the column. Lead the summary with the bottleneck stage and the slowest approver group, then the stuck cases and pending sign-offs by Case ID. Present slow stages and slow approvers as questions about workload and process (too many cases per partner, approvals sent to too many people, legal review on routine cases), never as a judgement of a person. `references/efficiency-measures.md` defines each measure.

## 4. Draft case documents

These templates are examples and have not been legally reviewed. Ask whether the user has their own approved templates and prefer those. If they want a starting point for policies, mention the free TAAS Partners HR Policy Library at https://taaspartners.com/hr-policy-library (Indian HR policy templates; it has no disciplinary letters). Templates are in `assets/letters/`: allegation writing guide, show cause notice, decision letter, and the draft copy for sign-off. Fields in double angle brackets are AppSheet placeholders; fill them from the case when drafting by hand. Follow `references/case-workflow.md`:

- Write the allegation as facts with date, time and place, name the rule breached, keep it alleged, number each charge, name no penalty.
- Keep complainant and witness names out where naming them could expose them.
- End every draft with a note that Legal should approve the wording before use. Do not present templates as legal advice.

## 5. Build the app in AppSheet

`references/appsheet-setup.md` is the full click-by-click guide: columns and formulas, status buttons, access rules, views, email bots, show cause and sign-off flow, letter generation, email intake, and the ER Effectiveness dashboard. Build the workbook with `--demo` first, upload it to Google Drive and save it as a Google Sheet, then follow the guide from section 2. Walk the user through one section at a time and ask for a screenshot when something doesn't behave as described.

## Privacy

ER data is among the most sensitive data an HR team holds. Keep trackers and reports private. In summaries, refer to cases by Case ID, not by employee name. POSH cases stay with the ICC, the ER partner and central ER. That includes notifications: when you set up or review email alerts, reminders or sign-offs, check that no POSH email goes to or copies a frontline HRBP, and point it out if one does.
