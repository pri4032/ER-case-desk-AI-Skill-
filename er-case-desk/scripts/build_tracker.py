#!/usr/bin/env python3
"""Build an ER case tracker workbook (.xlsx).

  --demo   tracker filled with the made-up demo data in assets/demo (430 cases)
  --blank  empty tracker with the same tabs, drop-down lists, targets and outcome guide

Opens in Excel, or upload to Google Drive and save as a Google Sheet. Cases gets
formula columns for Days Open, Past Target and Consistency Tag.

Usage:
  python build_tracker.py --demo  -o ER_Case_Tracker_demo.xlsx
  python build_tracker.py --blank -o ER_Case_Tracker.xlsx [--outcome-guide my-guide.csv]
"""
import argparse, csv, os, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.join(HERE, "..", "assets", "demo")
TABS = [("Cases", "cases.csv"), ("Centres", "centres.csv"), ("Staff", "staff.csv"),
        ("Managers", "managers.csv"), ("Employees", "employees.csv"), ("Targets", "targets.csv"),
        ("Lists", "lists.csv"), ("Sign-offs", "sign-offs.csv"), ("Outcome Guide", "outcome-guide.csv")]
KEEP_IN_BLANK = {"Targets", "Lists", "Outcome Guide"}
DATE_COLS = {"Date Raised", "Triaged On", "Investigation Start", "Decision On", "Closed On",
             "Target Close Date", "Show Cause Sent On", "Reply Due", "Reply Received On",
             "Letter Sent On", "Last Reminder On", "Requested On", "Signed On"}
DROPDOWNS = {"Case Type": "A", "Sub Type": "B", "Severity": "C", "Status": "D", "Outcome": "E",
             "Shift": "F", "Cluster": "G", "Source": "H"}  # column on the Lists tab


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def typed(v, col):
    if v == "":
        return None
    if col in DATE_COLS:
        try:
            return dt.date.fromisoformat(v[:10])
        except ValueError:
            return v
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--blank", action="store_true")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--outcome-guide", help="CSV to use in place of the default outcome guide")
    ap.add_argument("--blank-rows", type=int, default=500, help="rows to pre-fill with formulas in a blank tracker")
    a = ap.parse_args()

    wb = Workbook()
    rd = wb.active
    rd.title = "Read me"
    rd.append(["ER Case Tracker" + (" (demo)" if a.demo else "")])
    rd.append(["Every person, centre, ID and case in the demo is made up." if a.demo else
               "Fill Centres, Staff, Managers and Employees first, then log cases."])
    rd.append([])
    for row in [
        ["Tab", "What it holds"],
        ["Cases", "One row per case. Days Open, Past Target and Consistency Tag are formulas."],
        ["Centres", "Sites with cluster, headcount, night shift and POSH set-up (ICC, training %)."],
        ["Staff", "HRBPs, ER partners (one per cluster), central ER, business heads and legal, keyed by email."],
        ["Managers / Employees", "The people cases point to."],
        ["Targets", "Target days to close by case type and severity. POSH uses 90 days."],
        ["Lists", "Drop-down values."],
        ["Sign-offs", "Approvals for decision letters: one row per approver, with Requested On and Signed On for approval times."],
        ["Outcome Guide", "Acceptable outcomes (semicolon-separated) for each sub type and severity; Serious = Y marks "
                          "sub types that should never be Low or end in counselling. Edit it to match your policy."],
    ]:
        rd.append(row)
    rd["A1"].font = Font(bold=True, size=14)
    rd["A4"].font = rd["B4"].font = Font(bold=True)
    rd.column_dimensions["A"].width, rd.column_dimensions["B"].width = 22, 110

    fill = PatternFill("solid", fgColor="1F3A5F")
    sheets = {}
    for tab, fname in TABS:
        rows = read_csv(os.path.join(DEMO, fname))
        if tab == "Outcome Guide" and a.outcome_guide:
            rows = read_csv(a.outcome_guide)
        if a.blank and tab not in KEEP_IN_BLANK:
            rows = rows[:1]
        hdr = rows[0]
        if tab == "Cases":
            hdr = hdr + ["Consistency Tag"]
        ws = wb.create_sheet(tab)
        ws.append(hdr)
        for r in rows[1:]:
            ws.append([typed(v, hdr[i]) for i, v in enumerate(r)])
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), fill
        ws.freeze_panes = "A2"
        for j, h in enumerate(hdr, 1):
            w = max([len(str(h))] + [len(str(r[j - 1])) for r in rows[1:150] if j - 1 < len(r)]) + 2
            ws.column_dimensions[L(j)].width = min(max(w, 10), 45)
        sheets[tab] = (ws, hdr, len(rows) - 1)

    ws, hdr, n = sheets["Cases"]
    ci = {h: L(i + 1) for i, h in enumerate(hdr)}
    last = max(n, a.blank_rows if a.blank else n) + 1
    for r in range(2, last + 1):
        B, R, S_, N, G, H, T = (ci[k] + str(r) for k in ("Date Raised", "Closed On", "Target Close Date",
                                                       "Status", "Sub Type", "Severity", "Outcome"))
        ws[ci["Days Open"] + str(r)] = f'=IF({B}="","",IF({R}<>"",{R}-{B},TODAY()-{B}))'
        ws[ci["Past Target"] + str(r)] = f'=IF({S_}="","",IF({R}<>"",IF({R}>{S_},"Y","N"),IF(TODAY()>{S_},"Y","N")))'
        ws[ci["Consistency Tag"] + str(r)] = (
            f'=IF({N}<>"Closed","",IFERROR(IF(ISNUMBER(SEARCH(";"&{T}&";",";"&'
            f'VLOOKUP({G}&"|"&{H},\'Outcome Guide\'!$A:$E,5,FALSE)&";")),"Consistent","Outlier"),"No guide"))')
        for col in DATE_COLS & set(ci):
            ws[ci[col] + str(r)].number_format = "yyyy-mm-dd"
    lists_n = sheets["Lists"][2] + 1
    for col, lcol in DROPDOWNS.items():
        if col in ci:
            dv = DataValidation(type="list", formula1=f"=Lists!${lcol}$2:${lcol}${lists_n}", allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{ci[col]}2:{ci[col]}{last}")
    wb.save(a.out)
    print(f"Wrote {a.out}: {n} cases" + (" (blank)" if a.blank else ""))


if __name__ == "__main__":
    main()
