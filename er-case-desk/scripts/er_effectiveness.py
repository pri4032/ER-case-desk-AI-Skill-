#!/usr/bin/env python3
"""ER effectiveness report: outcome consistency, review flags, outlier rate by
centre, and caseload / overdue by ER partner.

Reads a tracker workbook (.xlsx with Cases, Outcome Guide and optionally Centres
and Staff tabs) or a folder of CSVs (cases.csv, outcome-guide.csv, centres.csv,
staff.csv). Writes a Markdown summary and, with --xlsx, a workbook with the
tagged cases and every summary table.

Usage:
  python er_effectiveness.py TRACKER.xlsx [--today 2026-12-18] [--md report.md] [--xlsx report.xlsx]
  python er_effectiveness.py path/to/csv-folder [...]

Every flag means "worth a second look", never a finding against anyone.
"""
import argparse, csv, datetime as dt, os, sys
from collections import Counter, defaultdict

SERIOUS_LIGHT = {"Counselling", "Resolved informally"}
TERMINATIONS = {"Termination", "Substantiated: termination"}


def _date(v):
    if v in (None, ""):
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()[:10]
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def _rows_from_xlsx(path, sheet):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    if sheet not in wb.sheetnames:
        return None
    it = wb[sheet].iter_rows(values_only=True)
    hdr = [str(h).strip() if h is not None else "" for h in next(it)]
    out = []
    for r in it:
        if r is None or all(v in (None, "") for v in r):
            continue
        out.append({hdr[i]: r[i] for i in range(min(len(hdr), len(r))) if hdr[i]})
    return out


def _rows_from_csv(folder, name):
    p = os.path.join(folder, name)
    if not os.path.exists(p):
        return None
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def load(src):
    if os.path.isdir(src):
        get = lambda sheet, fname: _rows_from_csv(src, fname)
    else:
        get = lambda sheet, fname: _rows_from_xlsx(src, sheet)
    cases = get("Cases", "cases.csv")
    guide = get("Outcome Guide", "outcome-guide.csv")
    if not cases or not guide:
        sys.exit("Need a Cases table and an Outcome Guide table.")
    return cases, guide, get("Centres", "centres.csv") or [], get("Staff", "staff.csv") or []


def s(v):
    return "" if v is None else str(v).strip()


def analyse(cases, guide, centres, staff, today):
    g = {}
    for r in guide:
        key = s(r.get("Key")) or f"{s(r.get('Sub Type'))}|{s(r.get('Severity'))}"
        g[key] = {
            "ok": {o.strip() for o in s(r.get("Acceptable Outcomes")).split(";") if o.strip()},
            "serious": s(r.get("Serious")).upper() == "Y",
        }
    tagged = []
    for c in cases:
        status, outcome, sev = s(c.get("Status")), s(c.get("Outcome")), s(c.get("Severity"))
        key = f"{s(c.get('Sub Type'))}|{sev}"
        tag = flag = ""
        if status == "Closed":
            row = g.get(key)
            if row is None:
                tag = "No guide"
            else:
                tag = "Consistent" if outcome in row["ok"] else "Outlier"
            serious = bool(row and row["serious"])
            if serious and sev == "Low":
                flag = "Severity too low"
            elif serious and outcome in SERIOUS_LIGHT:
                flag = "Outcome too light"
            elif outcome == "No case to answer" and s(c.get("Investigation Start")):
                flag = "Wrong closure label"
            elif sev == "High" and outcome == "No case to answer":
                flag = "Severity and outcome mismatch"
            elif sev == "Low" and outcome in TERMINATIONS:
                flag = "Severity and outcome mismatch"
        target = _date(c.get("Target Close Date"))
        closed = _date(c.get("Closed On"))
        overdue = bool(target and ((closed and closed > target) or (not closed and today > target)))
        tagged.append({**c, "Consistency Tag": tag, "Review Flag": flag, "Overdue": "Y" if overdue else "N"})

    closed = [t for t in tagged if s(t.get("Status")) == "Closed"]
    summary = {
        "cases": len(tagged),
        "closed": len(closed),
        "open": len(tagged) - len(closed),
        "consistent": sum(t["Consistency Tag"] == "Consistent" for t in closed),
        "outliers": sum(t["Consistency Tag"] == "Outlier" for t in closed),
        "no_guide": sum(t["Consistency Tag"] == "No guide" for t in closed),
        "flags": Counter(t["Review Flag"] for t in closed if t["Review Flag"]),
    }

    names = {s(c.get("Centre ID")): s(c.get("Centre Name")) for c in centres}
    by_centre = defaultdict(lambda: [0, 0])
    for t in closed:
        b = by_centre[s(t.get("Centre ID"))]
        b[0] += 1
        b[1] += t["Consistency Tag"] == "Outlier"
    centre_rows = sorted(
        ({"Centre ID": k, "Centre": names.get(k, ""), "Closed": v[0], "Outliers": v[1],
          "Outlier rate": v[1] / v[0] if v[0] else 0.0} for k, v in by_centre.items()),
        key=lambda r: (-r["Outlier rate"], -r["Closed"]))

    staff_by_email = {s(p.get("Email")).lower(): p for p in staff}
    by_partner = defaultdict(lambda: {"Total": 0, "Open": 0, "Closed": 0, "Overdue": 0, "Outliers": 0, "Flags": 0})
    for t in tagged:
        b = by_partner[s(t.get("ER Partner")).lower()]
        b["Total"] += 1
        if s(t.get("Status")) == "Closed":
            b["Closed"] += 1
            b["Outliers"] += t["Consistency Tag"] == "Outlier"
            b["Flags"] += bool(t["Review Flag"])
        else:
            b["Open"] += 1
            b["Overdue"] += t["Overdue"] == "Y"
    partner_rows = []
    for email, b in by_partner.items():
        p = staff_by_email.get(email, {})
        partner_rows.append({
            "ER partner": s(p.get("Name")) or email or "(none)", "Cluster": s(p.get("Cluster")),
            **b,
            "Open %": b["Open"] / b["Total"] if b["Total"] else 0.0,
            "Overdue % of open": b["Overdue"] / b["Open"] if b["Open"] else 0.0,
            "Outlier rate": b["Outliers"] / b["Closed"] if b["Closed"] else 0.0,
        })
    partner_rows.sort(key=lambda r: (-r["Overdue % of open"], -r["Open"]))
    return tagged, summary, centre_rows, partner_rows


def pct(x):
    return f"{x * 100:.0f}%"


def markdown(summary, centre_rows, partner_rows, today, min_closed):
    s_ = summary
    rate = s_["outliers"] / s_["closed"] if s_["closed"] else 0
    lines = [
        f"# ER effectiveness report ({today:%d %b %Y})", "",
        f"{s_['cases']} cases: {s_['open']} open, {s_['closed']} closed. "
        f"Of the closed cases, {s_['consistent']} match the outcome guide and {s_['outliers']} are outliers ({pct(rate)}).",
    ]
    if s_["no_guide"]:
        lines.append(f"{s_['no_guide']} closed cases have no outcome-guide row for their sub type and severity.")
    lines += ["", "## Review flags", "", "| Flag | Cases |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in s_["flags"].most_common()] or ["| none | 0 |"]
    lines += ["", f"## Outlier rate by centre ({min_closed}+ closed cases)", "",
              "| Centre | Closed | Outliers | Rate |", "| --- | --- | --- | --- |"]
    lines += [f"| {r['Centre ID']} {r['Centre']} | {r['Closed']} | {r['Outliers']} | {pct(r['Outlier rate'])} |"
              for r in centre_rows if r["Closed"] >= min_closed][:15]
    lines += ["", "## Caseload by ER partner", "",
              "| ER partner | Cluster | Total | Open | Open % | Overdue | Overdue % of open | Outlier rate | Flags |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {r['ER partner']} | {r['Cluster']} | {r['Total']} | {r['Open']} | {pct(r['Open %'])} | "
              f"{r['Overdue']} | {pct(r['Overdue % of open'])} | {pct(r['Outlier rate'])} | {r['Flags']} |"
              for r in partner_rows]
    lines += ["", "Flags and outliers are prompts for review, not findings against anyone. "
              "Overdue counts compare target dates with the report date, so they change daily."]
    return "\n".join(lines) + "\n"


def write_xlsx(path, tagged, summary, centre_rows, partner_rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    for k in ("cases", "open", "closed", "consistent", "outliers", "no_guide"):
        ws.append([k.replace("_", " ").title(), summary[k]])
    ws.append([])
    ws.append(["Review flag", "Cases"])
    for k, v in summary["flags"].most_common():
        ws.append([k, v])

    def table(name, rows):
        t = wb.create_sheet(name)
        if not rows:
            return
        hdr = list(rows[0].keys())
        t.append(hdr)
        for c in t[1]:
            c.font = Font(bold=True)
        for r in rows:
            t.append([r.get(h) for h in hdr])
        for j, h in enumerate(hdr, 1):
            if "%" in h or "rate" in h.lower():
                for i in range(2, len(rows) + 2):
                    t.cell(i, j).number_format = "0%"
        t.freeze_panes = "A2"

    table("By centre", centre_rows)
    table("By ER partner", partner_rows)
    table("Tagged cases", [{k: v for k, v in r.items()} for r in tagged])
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="tracker .xlsx, or a folder of CSVs")
    ap.add_argument("--today", help="report date, YYYY-MM-DD (default: today)")
    ap.add_argument("--min-closed", type=int, default=5, help="minimum closed cases to rank a centre (default 5)")
    ap.add_argument("--md", help="write the Markdown report here (default: print it)")
    ap.add_argument("--xlsx", help="also write a workbook with tagged cases and summary tables")
    a = ap.parse_args()
    today = _date(a.today) if a.today else dt.date.today()
    tagged, summary, centre_rows, partner_rows = analyse(*load(a.source), today)
    md = markdown(summary, centre_rows, partner_rows, today, a.min_closed)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
    else:
        print(md)
    if a.xlsx:
        write_xlsx(a.xlsx, tagged, summary, centre_rows, partner_rows)


if __name__ == "__main__":
    main()
