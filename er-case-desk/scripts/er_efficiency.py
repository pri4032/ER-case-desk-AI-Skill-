#!/usr/bin/env python3
"""ER efficiency report: time spent at each stage, the show cause cycle, cases
stuck in a stage, and approval (sign-off) bottlenecks.

Reads a tracker workbook (.xlsx with Cases and optionally Sign-offs and Staff
tabs) or a folder of CSVs (cases.csv, sign-offs.csv, staff.csv). Writes a
Markdown summary and, with --xlsx, a workbook with every table.

Usage:
  python er_efficiency.py TRACKER.xlsx [--today 2026-12-18] [--signoff-sla 3] [--md report.md] [--xlsx report.xlsx]
  python er_efficiency.py path/to/csv-folder [...]

All times are calendar days. A slow stage or a slow approver is a prompt to
look at workload and process, never a finding against anyone.
"""
import argparse, datetime as dt, os, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from er_effectiveness import _date, _rows_from_csv, _rows_from_xlsx, s  # noqa: E402

STAGES = [
    ("Triage", "Date Raised", "Triaged On"),
    ("Wait to start investigation", "Triaged On", "Investigation Start"),
    ("Investigation to decision", "Investigation Start", "Decision On"),
    ("Decision to closure", "Decision On", "Closed On"),
]
CURRENT = {"Raised": 0, "Triaged": 1, "Investigating": 2, "Decision": 3}


def load(src):
    if os.path.isdir(src):
        get = lambda sheet, fname: _rows_from_csv(src, fname)
    else:
        get = lambda sheet, fname: _rows_from_xlsx(src, sheet)
    cases = get("Cases", "cases.csv")
    if not cases:
        sys.exit("Need a Cases table.")
    return cases, get("Sign-offs", "sign-offs.csv") or [], get("Staff", "staff.csv") or []


def days(a, b):
    return (b - a).days if a and b else None


def q(vals, p):
    v = sorted(x for x in vals if x is not None)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 1)


def fmt(x):
    if x is None:
        return "–"
    return str(int(x)) if float(x).is_integer() else f"{x:.1f}"


def pct(n, d):
    return f"{round(100 * n / d)}%" if d else "–"


def analyse(cases, signoffs, staff, today, sla):
    names = {s(r.get("Email")).lower(): s(r.get("Name")) for r in staff}
    nm = lambda e: names.get(s(e).lower()) or s(e)
    out = {}

    # 1. Stage times on cases that finished each stage
    stage_vals = {st[0]: [] for st in STAGES}
    total = []
    by_type = defaultdict(lambda: defaultdict(list))
    by_partner = defaultdict(lambda: defaultdict(list))
    for c in cases:
        d = {k: _date(c.get(k)) for k in ("Date Raised", "Triaged On", "Investigation Start", "Decision On", "Closed On")}
        for name, a, b in STAGES:
            x = days(d[a], d[b])
            if x is not None and x >= 0:
                stage_vals[name].append(x)
                by_type[s(c.get("Case Type"))][name].append(x)
                by_partner[s(c.get("ER Partner"))][name].append(x)
        t = days(d["Date Raised"], d["Closed On"])
        if t is not None:
            total.append(t)
            by_type[s(c.get("Case Type"))]["Total"].append(t)
            by_partner[s(c.get("ER Partner"))]["Total"].append(t)
    med_sum = sum(q(v, .5) or 0 for v in stage_vals.values()) or 1
    out["stages"] = [
        {"Stage": n, "Cases": len(v), "Median days": q(v, .5), "90th percentile": q(v, .9),
         "Share of median time": pct(q(v, .5) or 0, med_sum)}
        for n, v in stage_vals.items()]
    out["total"] = {"Cases": len(total), "Median days": q(total, .5), "90th percentile": q(total, .9)}
    out["bottleneck"] = max(out["stages"], key=lambda r: r["Median days"] or 0)["Stage"]
    out["by_type"] = [{"Case type": t, **{n: q(v.get(n, []), .5) for n, _, _ in STAGES}, "Total": q(v.get("Total", []), .5)}
                      for t, v in sorted(by_type.items())]
    out["by_partner"] = [{"ER partner": nm(p), **{n: q(v.get(n, []), .5) for n, _, _ in STAGES}, "Total": q(v.get("Total", []), .5)}
                         for p, v in sorted(by_partner.items(), key=lambda kv: nm(kv[0]))]

    # 2. Show cause cycle
    prep, reply, review, late, noreply, sc_n = [], [], [], 0, 0, 0
    waiting_reply = []
    for c in cases:
        sent = _date(c.get("Show Cause Sent On"))
        if not sent:
            continue
        sc_n += 1
        inv, rec, due, dec = (_date(c.get(k)) for k in ("Investigation Start", "Reply Received On", "Reply Due", "Decision On"))
        if inv and days(inv, sent) >= 0:
            prep.append(days(inv, sent))
        if rec:
            reply.append(days(sent, rec))
            if due and rec > due:
                late += 1
            if dec:
                review.append(days(rec, dec))
        elif dec:
            noreply += 1
        elif s(c.get("Status")) != "Closed":
            waiting_reply.append({"Case ID": s(c.get("Case ID")), "ER partner": nm(c.get("ER Partner")),
                                  "Notice sent": sent.isoformat(), "Reply due": due.isoformat() if due else "",
                                  "Days since notice": days(sent, today),
                                  "Reply overdue": "Yes" if due and today > due else "No"})
    replied = len(reply)
    out["show_cause"] = {"Notices": sc_n, "Allegation to notice (median days)": q(prep, .5),
                         "Employee reply (median days)": q(reply, .5),
                         "Replies after the due date": f"{late} of {replied} ({pct(late, replied)})",
                         "Decided with no reply": noreply,
                         "Reply to decision (median days)": q(review, .5)}
    out["waiting_reply"] = sorted(waiting_reply, key=lambda r: -r["Days since notice"])

    # 3. Open cases past the usual time for their current stage
    norm = {n: q(v, .9) for n, v in stage_vals.items()}
    type_norm = {(t, n): q(v[n], .9) for t, v in by_type.items() for n in v if n != "Total" and len(v[n]) >= 10}
    stuck = []
    for c in cases:
        st = s(c.get("Status"))
        if st not in CURRENT or st == "Closed":
            continue
        name, a, _ = STAGES[CURRENT[st]] if st != "Raised" else STAGES[0]
        since = _date(c.get(a))
        if not since:
            continue
        n = days(since, today)
        limit = type_norm.get((s(c.get("Case Type")), name), norm.get(name))
        if limit is not None and n > limit:
            stuck.append({"Case ID": s(c.get("Case ID")), "Case type": s(c.get("Case Type")), "Status": st,
                          "ER partner": nm(c.get("ER Partner")), "Stage": name, "Days in stage": n,
                          "Usual for this case type": limit})
    out["stuck"] = sorted(stuck, key=lambda r: -r["Days in stage"])

    # 4. Approvals
    reqcol = any(s(r.get("Requested On")) for r in signoffs)
    case_by_id = {s(c.get("Case ID")): c for c in cases}
    role_w, appr_w = defaultdict(list), defaultdict(list)
    role_stats = defaultdict(lambda: {"n": 0, "changes": 0, "pending": 0, "oldest": 0, "over": 0, "done": 0})
    appr_stats = defaultdict(lambda: {"n": 0, "changes": 0, "pending": 0, "oldest": 0, "over": 0, "done": 0, "role": ""})
    waiting_signoff = []
    for r in signoffs:
        case = case_by_id.get(s(r.get("Case ID")), {})
        req = _date(r.get("Requested On")) if reqcol else _date(case.get("Reply Received On"))
        signed = _date(r.get("Signed On"))
        dec = s(r.get("Decision"))
        role, appr = s(r.get("Role")) or "Other", s(r.get("Approver"))
        for st in (role_stats[role], appr_stats[appr]):
            st["n"] += 1
            st["changes"] += dec == "Changes needed"
        appr_stats[appr]["role"] = role
        if signed and dec:
            w = days(req, signed) if req else None
            if w is not None and w >= 0:
                role_w[role].append(w); appr_w[appr].append(w)
                for st in (role_stats[role], appr_stats[appr]):
                    st["done"] += 1
                    st["over"] += w > sla
        else:
            w = days(req, today) if req else None
            for st in (role_stats[role], appr_stats[appr]):
                st["pending"] += 1
                if w is not None:
                    st["oldest"] = max(st["oldest"], w)
            waiting_signoff.append({"Case ID": s(r.get("Case ID")), "ER partner": nm(case.get("ER Partner")),
                                    "Waiting on": nm(appr), "Role": role,
                                    "Requested on": req.isoformat() if req else "", "Days waiting": w})
    def rows(stats, waits, label, with_role=False):
        res = []
        for k, st in stats.items():
            row = {label: nm(k) if with_role else k}
            if with_role:
                row["Role"] = st["role"]
            row.update({"Sign-offs": st["n"], "Median days to sign": q(waits[k], .5),
                        "90th percentile": q(waits[k], .9), f"Over {sla} days": pct(st["over"], st["done"]),
                        "Changes asked": pct(st["changes"], st["n"]), "Pending now": st["pending"],
                        "Oldest pending (days)": st["oldest"] if st["pending"] else None})
            res.append(row)
        return sorted(res, key=lambda r: -(r["Median days to sign"] or 0))
    out["approval_by_role"] = rows(role_stats, role_w, "Role")
    appr_rows = [r for r in rows(appr_stats, appr_w, "Approver", True) if r["Sign-offs"] >= 5 or r["Pending now"]]
    out["approval_by_approver"] = [r for i, r in enumerate(appr_rows) if i < 10 or r["Pending now"]]
    out["waiting_signoff"] = sorted(waiting_signoff, key=lambda r: -(r["Days waiting"] or 0))
    out["requested_col"] = reqcol

    # Share of investigation-to-decision time spent waiting for sign-off
    case_wait = defaultdict(int)
    for r in signoffs:
        req = _date(r.get("Requested On")) if reqcol else _date(case_by_id.get(s(r.get("Case ID")), {}).get("Reply Received On"))
        signed = _date(r.get("Signed On"))
        if req and signed:
            case_wait[s(r.get("Case ID"))] = max(case_wait[s(r.get("Case ID"))], days(req, signed))
    share = []
    for cid, w in case_wait.items():
        c = case_by_id.get(cid, {})
        span = days(_date(c.get("Investigation Start")), _date(c.get("Decision On")))
        if span:
            share.append(w / span)
    out["signoff_share"] = round(100 * sum(share) / len(share)) if share else None
    out["signoff_cases"] = len(share)
    return out


def table(rows):
    if not rows:
        return "_None._\n"
    hdr = list(rows[0].keys())
    lines = ["| " + " | ".join(hdr) + " |", "| " + " | ".join("---" for _ in hdr) + " |"]
    for r in rows:
        lines.append("| " + " | ".join(fmt(v) if isinstance(v, (int, float)) or v is None else str(v) for v in r.values()) + " |")
    return "\n".join(lines) + "\n"


def markdown(o, today, sla):
    t = o["total"]
    slow_role = o["approval_by_role"][0] if o["approval_by_role"] else None
    md = [f"# ER efficiency report, {today.isoformat()}\n",
          f"Closed cases take a median of **{fmt(t['Median days'])} days** from raised to closed "
          f"(90th percentile {fmt(t['90th percentile'])}, {t['Cases']} cases). "
          f"The longest stage is **{o['bottleneck'].lower()}**."]
    if o["signoff_share"] is not None:
        md.append(f"On cases with sign-offs, waiting for approval takes about **{o['signoff_share']}%** of the time from investigation start to decision ({o['signoff_cases']} cases).")
    if slow_role:
        md.append(f"The slowest approver group is **{slow_role['Role']}**, at a median of {fmt(slow_role['Median days to sign'])} days to sign.")
    md.append(f"{len(o['stuck'])} open cases are past the usual time for their stage, and {len(o['waiting_signoff'])} sign-offs are pending.\n")
    md += ["## Time at each stage (all cases that finished the stage)\n", table(o["stages"]),
           "## Median days by case type\n", table(o["by_type"]),
           "## Median days by ER partner\n", table(o["by_partner"]),
           "## Show cause cycle\n", table([o["show_cause"]]),
           "## Waiting for a show cause reply\n", table(o["waiting_reply"]),
           "## Open cases past the usual time for their stage\n",
           "Usual = the 90th percentile for that stage and case type, across all cases that finished it.\n", table(o["stuck"]),
           f"## Approvals by role (target: signed within {sla} days)\n", table(o["approval_by_role"]),
           "## Approvals by approver (the 10 slowest, plus anyone with a sign-off pending)\n", table(o["approval_by_approver"]),
           "## Sign-offs pending now\n", table(o["waiting_signoff"])]
    if not o["requested_col"]:
        md.append("_The Sign-offs table has no Requested On column, so approval time is counted from the employee's reply date. Add Requested On for exact figures._\n")
    md.append("_All times are calendar days. Slow stages and slow approvers are prompts to look at workload and process, not findings against anyone._\n")
    return "\n".join(md)


def write_xlsx(path, o):
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for title, rows in [("Stages", o["stages"]), ("By case type", o["by_type"]), ("By ER partner", o["by_partner"]),
                        ("Show cause", [o["show_cause"]]), ("Waiting for reply", o["waiting_reply"]),
                        ("Stuck cases", o["stuck"]), ("Approvals by role", o["approval_by_role"]),
                        ("Approvals by approver", o["approval_by_approver"]), ("Sign-offs pending", o["waiting_signoff"])]:
        ws = wb.create_sheet(title)
        if not rows:
            ws.append(["None"])
            continue
        hdr = list(rows[0].keys())
        ws.append(hdr)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append([r[h] for h in hdr])
        for i, h in enumerate(hdr, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = max(12, len(h) + 2)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="tracker .xlsx, or a folder of CSVs")
    ap.add_argument("--today", help="report date, YYYY-MM-DD (default: today)")
    ap.add_argument("--signoff-sla", type=int, default=3, help="days an approver should take to sign (default 3)")
    ap.add_argument("--md", help="write the Markdown report here (default: print it)")
    ap.add_argument("--xlsx", help="also write a workbook with every table")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    o = analyse(*load(a.source), today, a.signoff_sla)
    md = markdown(o, today, a.signoff_sla)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
    else:
        print(md)
    if a.xlsx:
        write_xlsx(a.xlsx, o)


if __name__ == "__main__":
    main()
