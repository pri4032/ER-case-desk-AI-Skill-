# Outcome consistency and review flags

The question: do similar cases end with similar outcomes, and is anyone closing serious cases too lightly? Treat every result as a prompt for review, never as a finding against a person.

## Consistency Tag (closed cases only)

Look up the case's `Sub Type|Severity` in the Outcome Guide.

- **Consistent:** the Outcome is in that row's Acceptable Outcomes.
- **Outlier:** it isn't.
- **No guide:** no row for that sub type and severity.

The default guide (`assets/demo/outcome-guide.csv`) follows a common progressive-discipline pattern:

- Attendance and lower-level misconduct: Low allows counselling or a written warning; Medium allows a written or final warning only; High allows a final warning or termination. Termination at Medium is an outlier.
- Serious misconduct (substance at work, fraud or falsification, data or security breach): no counselling at any level; termination allowed from Medium.
- Grievances: Upheld, Partly upheld, Not upheld, plus Resolved informally below High.
- POSH: Substantiated: warning, Settled by conciliation, Not substantiated, plus Substantiated: termination at High.
- Performance: Improved and closed, Extended, Role change, Counselling at Low; termination at High and for a PIP extension from Medium.
- Not substantiated is allowed in every misconduct, attendance and POSH row. No case to answer is allowed below High for attendance and lower-level misconduct.

Every organisation should edit the guide to match its own policy and standing orders.

## Review flags (first match wins)

| Flag | Rule |
| --- | --- |
| Severity too low | Serious sub type (Serious = Y in the guide) logged as Low |
| Outcome too light | Serious sub type closed with Counselling or Resolved informally |
| Wrong closure label | Closed as No case to answer after an investigation started. If evidence fell short, the right label is Not substantiated |
| Severity and outcome mismatch | High closed as No case to answer, or Low ending in termination |

Serious = Y by default for Substance at work, Fraud or falsification, Data or security breach, Physical and Quid pro quo.

## Measures

- **Outlier rate by centre** = outliers / closed cases. Rank only centres with 5 or more closed cases, so one or two cases can't show 100%.
- **Caseload by ER partner:** total, open, open % of total, overdue (open and past target date), overdue % of open, outlier rate, flags.
- Overdue counts compare target dates with the report date, so they change daily.
