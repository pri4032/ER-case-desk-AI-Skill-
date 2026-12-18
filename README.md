# ER Case Desk: an AI skill for employee relations case management

A skill for Claude (and other agents that read the Agent Skills format) that helps HR and employee relations teams run cases consistently and check that similar cases end with similar outcomes.

Ask it things like:

- "Set up an ER case tracker for our three sites."
- "Here's our case export. Are our disciplinary outcomes consistent across centres?"
- "Which ER partner has the most overdue cases?"
- "Where do our cases slow down, and which approvals hold them up?"
- "Draft a show cause notice for case ER-26-0397."
- "Help me build this as an AppSheet app."

Everything bundled is made up: 30 centres, 430 cases, 442 employees, placeholder emails ending in example.com. Nothing comes from any real employer.

## What it does

| Job | How |
| --- | --- |
| Build a tracker | `scripts/build_tracker.py` writes an Excel workbook (also opens in Google Sheets) with demo data or blank, including formulas for days open, past target and outcome consistency |
| ER effectiveness report | `scripts/er_effectiveness.py` tags every closed case Consistent or Outlier against an outcome guide, raises review flags, ranks centres by outlier rate and shows caseload, open % and overdue % by ER partner |
| ER efficiency report | `scripts/er_efficiency.py` shows time spent at each stage, the show cause cycle, open cases stuck in a stage and approval bottlenecks by role and approver |
| Draft case documents | Allegation writing guide, show cause notice, decision letter and sign-off draft in `assets/letters/` |
| Build the app | Click-by-click Google AppSheet setup in `references/appsheet-setup.md` |

Sample report on the demo data:

```
430 cases: 33 open, 397 closed. Of the closed cases, 293 match the outcome guide and 104 are outliers (26%).

| Flag                          | Cases |
| Severity too low              | 11    |
| Wrong closure label           | 10    |
| Outcome too light             | 8     |
| Severity and outcome mismatch | 7     |
```

And the efficiency report:

```
Closed cases take a median of 16 days from raised to closed. The longest stage is investigation to decision.
On cases with sign-offs, waiting for approval takes about 25% of the time from investigation start to decision.
The slowest approver group is Legal: 44% of its sign-offs take more than 3 days.
```

## About the letter templates

The letter templates here are examples only and have not been reviewed by a lawyer. Use your own organisation's approved templates where you have them. If you're looking for a starting point, the [TAAS Partners HR Policy Library](https://taaspartners.com/hr-policy-library) has free Word templates for Indian HR policies, such as a code of conduct and a PoSH policy. Have anything you use reviewed by your legal team before it goes to an employee.

## Install

**Claude apps (claude.ai, desktop):** zip the `er-case-desk` folder, then upload the zip under Settings, Capabilities, Skills.

**Claude Code:** copy the `er-case-desk` folder into `~/.claude/skills/` (or `.claude/skills/` in a project).

**Run the scripts yourself:** Python 3.9+ with `openpyxl` (`pip install openpyxl`).

```bash
cd er-case-desk
python scripts/build_tracker.py --demo -o ER_Case_Tracker_demo.xlsx
python scripts/er_effectiveness.py ER_Case_Tracker_demo.xlsx --md report.md --xlsx report.xlsx
python scripts/er_efficiency.py ER_Case_Tracker_demo.xlsx --md efficiency.md --xlsx efficiency.xlsx
```

Full sample reports on the demo data are in `examples/sample-report.md` and `examples/sample-efficiency-report.md`.

## Folder layout

```
er-case-desk/
  SKILL.md                      instructions the agent reads
  scripts/build_tracker.py      builds the workbook
  scripts/er_effectiveness.py   consistency, flags, centre and partner tables
  scripts/er_efficiency.py      stage times, show cause cycle, stuck cases, approval bottlenecks
  references/data-model.md      every tab, column and value
  references/efficiency-measures.md  how each efficiency measure is worked out
  references/case-workflow.md   status flow, show cause, sign-off, letters, POSH
  references/consistency-rules.md  outcome guide logic, flags and measures
  references/appsheet-setup.md  the no-code app, step by step
  assets/demo/                  made-up data as CSV, including the outcome guide
  assets/letters/               letter templates and allegation guide
examples/sample-report.md       report on the demo data
examples/sample-efficiency-report.md  efficiency report on the demo data
```

## Making it yours

Edit `assets/demo/outcome-guide.csv` to match your discipline policy: one row per sub type and severity, acceptable outcomes separated by semicolons. The consistency check and the report follow it.

Before using any of this for real cases, have your legal and HR policy teams review the letter wording, the outcome guide and where case data is stored. Flags and outliers are prompts for review, not findings against anyone.

## Related

A no-code version you can set up by hand in Google AppSheet is in the companion repository.

## License

MIT. See `LICENSE`.
