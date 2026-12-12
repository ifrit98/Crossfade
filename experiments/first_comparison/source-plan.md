# Choosing the first two records

**December 12, 2026 · Proposed for E0 · No observation or rule approved**

Can a colleague reuse the engineer's judgment about **whether a measured spread is distinguishable from the measurement response**? First ask the engineer to explain their ordinary reading of an acoustic record. If they care about a different quantity, preserve that question and revisit the candidates.

Bring the [original brief](../../docs/two-domain-comparison-brief.pdf) and [decision sheet](../../output/pdf/comparison-decision.pdf). The [evidence review](../../reports/Comparing%20acoustic%20and%20HF%20delay%20profiles.md) explains where the analogy can fail. Use this page to screen sources. Record the actual decision in a dated, access-controlled copy of the [charter](charter.md).

## Choose what the comparison could establish

| If the engineer wants to… | Source choice | What can be concluded |
| --- | --- | --- |
| Check whether a colleague can reproduce and explain an existing reading | **Retrospective.** Use an authorized, documented A and a published B with a traceable reference. Record prior exposure and any shared processing. | Whether the implementation and interpretation agree with that method on those records. A recomputation using the same samples and method checks consistency. |
| Test whether a judgment fixed on A survives an unseen B | **Held-out.** Obtain an authorized B unseen by the analyst, with a native interpretation recorded independently before the candidate runs. Prefer an existing eligible observation. | Whether the rule agrees with the specified check on this case. Blinding limits exposure. The check's independence still depends on shared inputs, methods and assumptions. |
| Explain the physical source of each arrival or work in a different regime | **Revise or defer.** Specify the physical evidence needed, replace one or both cases, or change the question. | Width alone cannot distinguish sources. A room-acoustics and indoor-radio pair would answer a different question. |

**Recommendation.** If reproducing a familiar reading has value, start with a retrospective check after the source checks below. If the purpose is to test a new prediction, keep the public HF products for preparation and reserve a different, unexposed B. Decide before looking at candidate answers. Nothing here requires a new collection campaign.

## Screen the proposed pair

The December 12 check covered public descriptions, Zenodo file listings and catalog license labels only. No observations were downloaded. All three records list CC BY 4.0. Record the selected version's terms, attribution, intended use, storage and sharing decision with the source owner. Project approval and the effective `data_use` label remain open.

| | A · Purple, SPACE'08 | B · Pameungpeuk–Bandung |
| --- | --- | --- |
| Engineer's first decision | Does a moored, shallow-water channel answer the acoustic question? Can an expert supply a trusted native profile or approve its derivation? | Does an 87 km near-vertical ionospheric path during quiet conditions represent the intended HF case? |
| Provider evidence | [Zenodo 21287414](https://zenodo.org/api/records/21287414), release 1.0. [Purple](https://uwa-channels.github.io/channels/purple/) includes `purple_1.mat` through `purple_15.mat`. They contain estimated complex channel responses. | [Zenodo 7552900](https://zenodo.org/records/7552900) lists `PowerDelayProfile_21122021.xlsx` for December 21, 2021. [Zenodo 7619093](https://zenodo.org/api/records/7619093) lists `PDP_15_21Dec2021.xlsx` for December 15–21. Both include derived results. |
| Identify one observation | Record the file, system, link, receiver, time interval, run or transmission and shared source. The five receiving systems repeat across three groups of files. | Record station pair, date, time basis, sounding, frequency, sheet, row or range, and shared raw capture. Treat December 21 as potential overlap across releases until identifiers establish otherwise. |
| Check the native view | Match the [MAT dimensions](https://uwa-channels.github.io/docs/file_specifications/) to the reader. MATLAB lists delay, receiver, time. Python `h5py` presents these axes in reverse order. Verify `params.fs_delay` and `params.fs_time` separately, time origin, tracking fields and normalization. | Inspect the workbook schema before using a row. Check whether it gives peak lists, full bins or summaries. Verify delay origin and units, power scale, bin widths if needed, missing values and any peak selection. The capture sample rate does not specify the profile grid. |
| Establish a reference | Have the practitioner record how they would read A, including what they trust about drift correction, band limits and averaging. Receiver performance on replay does not validate the width. | The custodian must match the native reading to the exact sounding and document its basis. The day record labels some examples 11:30 local time and the RMS product 13:30. A common filename date alone cannot establish a match. |
| Stop or revise if… | Only an unapproved derivation is available. Prefer a trusted supplied profile or separately justify and test the derivation before relying on it. | The observation cannot be matched, only an unattributed plot is available, or the selected study requires an unseen answer that has been revealed. |

To recheck the inventory, open the three Zenodo API records [21287414](https://zenodo.org/api/records/21287414), [7552900](https://zenodo.org/api/records/7552900) and [7619093](https://zenodo.org/api/records/7619093). Compare the record DOI, publication date, license identifier and file names with the candidate. The provider lists the day workbook at 37,651 bytes and the week workbook at 138,491 bytes. These are catalog values. Actual file integrity remains unchecked.

The [catalog matching exercise](rehearsal-checks.md#2-can-the-public-sources-be-matched) records which proposed matches remain unresolved and what the custodian would need to establish.

## What to request from each contributor

Ask for a **schema and provenance description first**. Use opaque locators for restricted records. Keep B's answer and the expected control outcome with the custodian.

1. **Source owner.** Supply the approved use, access route, version, source and parent IDs, session and instrument grouping, known overlap and conditions covered. After permission, record the selected file's checksum and compare it to the provider's identifier where available. Complete the [data manifest](../../build_pack/templates/data_manifest.md) before a run consumes it.
2. **Domain contributor.** Describe the probe, bandwidth, timing and synchronization, delay sign and origin, sample spacing, averaging interval, window, masks and treatment of noise and missing bins. Identify whether the weights are energy per bin, density per unit delay, decibels, complex samples or something else. State which transformations are defensible and what detail each loses.
3. **Signals Engineer.** Supply the ordinary baseline, effective resolving power and its basis, uncertainty and its interpretation, conditions for withholding judgment and an observation that would overturn the proposed interpretation. Name the judgment or work step worth reusing on B. Leave unsupported values open.
4. **Reference custodian.** Record who has seen what, when and in which version. Keep the target reading, uncertainty, method, shared dependencies and expected control behavior in a restricted record. Give the analyst only the permitted inputs and the reference locator. If a public product bundles answers with inputs, prepare an approved, traceable subset before handoff.

## Freeze or stop

Discuss a misleading case such as a late tail that appears only under one defensible noise treatment. Ask whether the engineer would still call the spread resolved and why. A changed view of A counts as the same observation. Decide how to assess agreement, a comparable conflict and insufficient evidence before seeing B's reference. A confidently wrong control can contradict the claim. Missing calibration can leave it inconclusive. Neither result follows from replay success alone.

- **Proceed** when the charter identifies an authorized pair, the study type, reference custody, a frozen rule with justified limits, the control and a way to observe reuse. E1 begins with the smallest test of the agreed input convention. The current [case parser](ingest.py) accepts synthetic fixtures only.
- **Revise** when a different quantity, case, reference method or derivation would make the question answerable. Record who will supply the missing evidence.
- **Defer** when access, interpretation or a credible check remains unresolved. Continue the [synthetic handoff](README.md#signals-engineer-handoff) separately.

After E0, preserve native and derived records separately. Seal predictions and retain the digest before releasing references. Require a second engineer's verified replay before evaluation. A failed replay or unintended exposure invalidates the planned blind evaluation. Record any retrospective follow-up separately. See the [build sequence](../../docs/superpowers/plans/2026-12-09-two-domain-comparison.md#build-sequence) for exit evidence.
