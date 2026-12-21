DRAFT FOR SIGN-OFF. NOT SENT TO THE EMPLOYEE.

OUTCOME OF EMPLOYEE RELATIONS CASE (made-up demo template)

Date: <<TODAY()>>

Case reference: <<[Case ID]>>

To: <<[Case ID].[Employee ID].[Name]>>, Employee ID <<[Case ID].[Employee ID]>>

Centre: <<[Case ID].[Centre ID].[Centre Name]>>

<<If: [Case ID].[Outcome] <> "Termination">>We have completed our review of the matter in this case, including your reply dated <<[Case ID].[Reply Received On]>>.<<EndIf>>

<<If: [Case ID].[Outcome] <> "Termination">>Outcome: <<[Case ID].[Outcome]>><<EndIf>>

<<If: IN([Case ID].[Outcome], LIST("Written warning", "Final warning", "Substantiated: warning"))>>This warning will stay on your record for 12 months. A further breach during this time may lead to stronger action.<<EndIf>>

<<If: [Case ID].[Outcome] = "Substantiated: termination">>Your HR Business Partner will contact you separately about your last working day, final settlement and the return of company property.<<EndIf>>

<<If: [Case ID].[Outcome] = "Termination">>Subject: Termination of employment

A show cause notice was issued to you on <<[Case ID].[Show Cause Sent On]>>, setting out the following allegation of misconduct:

<<[Case ID].[Allegation]>>

This conduct breaches <<IF([Case ID].[Case Type] = "Attendance", "Section 6 (Attendance and Leave)", "Section 4 (Conduct at Work)")>> of the company's Code of Conduct.

<<IF(ISBLANK([Case ID].[Reply Received On]), CONCATENATE("No reply was received from you by the due date of ", TEXT([Case ID].[Reply Due], "DD MMM YYYY"), "."), CONCATENATE("We have reviewed your reply dated ", TEXT([Case ID].[Reply Received On], "DD MMM YYYY"), ", together with the findings of the investigation."))>> The allegation has been substantiated.

<<IF([Case ID].[Severity] = "High", "As this is gross misconduct, which the company treats with zero tolerance,", "As this behaviour has continued despite earlier coaching and warnings,")>> the company has decided to terminate your employment contract with effect from <<TEXT(TODAY(), "DDDD")>>, <<TODAY()>>. This will be your last working day.

One month's salary will be paid to you in lieu of notice as part of your full and final settlement, which will be processed in line with company policy. Please return all company property, including your ID card, laptop and access cards, to your HR Business Partner on your last working day.<<EndIf>>

<<If: IN([Case ID].[Outcome], LIST("No case to answer", "Not substantiated", "Not upheld"))>>No further action will be taken, and this matter is now closed.<<EndIf>>

If you disagree with this outcome, you may appeal in writing to Employee Relations within 7 days of the date of this letter.

For any questions, contact your HR Business Partner at <<[Case ID].[Assigned HRBP]>>.

Employee Relations
