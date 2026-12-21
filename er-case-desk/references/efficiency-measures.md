# ER efficiency measures

All times are calendar days. Medians are used because a few long cases (often POSH) would pull an average up.

## Stages

| Stage | From | To |
| --- | --- | --- |
| Triage | Date Raised | Triaged On |
| Wait to start investigation | Triaged On | Investigation Start |
| Investigation to decision | Investigation Start | Decision On |
| Decision to closure | Decision On | Closed On |
| Total | Date Raised | Closed On |

A stage counts for a case once both dates exist. Share of median time = the stage's median divided by the sum of the four medians. The stage with the largest median is the bottleneck.

## Show cause cycle (disciplinary cases)

- Allegation to notice: Investigation Start to Show Cause Sent On.
- Employee reply: Show Cause Sent On to Reply Received On. Late when Reply Received On is after Reply Due (5 working days after the notice).
- Decided with no reply: Decision On is set and Reply Received On is blank.
- Reply to decision: Reply Received On to Decision On. This includes the time spent waiting for sign-off.

## Stuck cases

An open case is stuck when the days since it entered its current stage are more than the 90th percentile for that stage among cases of the same type (or all cases, when a type has fewer than 10). Current stage by status: Raised = triage, Triaged = wait to start investigation, Investigating = investigation to decision, Decision = decision to closure.

## Approvals

- One Sign-offs row per approver per request. When an approver asks for changes, that row is marked Changes needed and the next request is a new row.
- Days to sign = Signed On minus Requested On, for rows with a decision.
- Over target = share of signed rows that took longer than the sign-off target (`--signoff-sla`, default 3 days).
- Changes asked = share of rows marked Changes needed. A high rate can mean unclear drafts as much as a strict approver.
- Pending = rows with no decision yet; days waiting counts to the report date.
- Sign-off share of the decision stage = for each case with sign-offs, the longest approval wait divided by Investigation Start to Decision On, averaged.

## Reading the results

- A long wait to start the investigation usually means too many open cases per ER partner.
- A long reply-to-decision gap with a high sign-off share points to approvals, not investigators. Check whether every case needs every approver (for example, legal review only for High severity or termination).
- A long decision-to-closure stage often means letters going out late.
- Compare ER partners only within the same mix of case types.
