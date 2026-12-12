# First comparison charter worksheet

**Status — open for the Signals Engineer.** The executable [fixture rule](charter.yaml) exercises the reporting path. Complete the design with the engineer before a real comparison. Use opaque locators for private records.

## Freeze the design before viewing the target reading

| Decision | Record before execution |
| --- | --- |
| Claim and direction | In the engineer's words, what interpretation of A might carry to B? What observation would change their mind? |
| Native cases | For A and B, record an authorized source locator, independent observation ID, domain, method and measurement conditions. Record permissions and shared inputs. Capture A’s ordinary reading here so the engineer can explain the rule. |
| Misleading case | Identify the limitation the rule should recognize. Name any common observation and parent record. |
| Shared quantity | Specify the quantity, units, admissible transformations, supported inputs, sample rate, window, mask and effective resolution. What detail does the quantity lose? Which alternative explanations remain plausible? |
| Decision rule | Supply domain-grounded bounds, resolution and uncertainty treatment, abstention conditions, and the criterion for each reference type. |
| Custody and timing | Name the custodian, approved readers, reference versions and release condition. Record the date, reviewers and any prior exposure. If the analyst knows B’s answer, label the study retrospective. |
| Productivity | Identify the judgment or processing step a colleague should be able to reuse on B and how to observe any savings. |

## Custodian’s separate record

Before the candidate runs, the custodian records B’s native reading and the expected control outcome in a separate evaluation file. For each reference, record the basis, uncertainty, reference type, and any processing it shares with the candidate. Keep the file outside the execution store and prediction bundle.

## Record the handoff and decision

1. Retain the prediction digest and the frozen design together. A second engineer records the replay command, software revision, attempt IDs and discrepancies. Ask what they reused on B, what required domain-specific work and how much time or clarification they needed.
2. After successful verification, the custodian records the release date and reference version. Record the scoped finding with reasons and any remaining ambiguity. A failed replay or leaked reference requires a new engineering review before scoring.
3. The Signals Engineer decides whether to repeat on independent records, change the quantity or conditions, or close the hypothesis.

Scientific sign-off, numerical bounds, reference versions and the engineer's native readings are open.
