# Checks before the independent replay

**For the sender.** These checks reveal the results. Give the engineer the [overview](reviewer/overview.md) and [staged delivery](send-review.md#before-sending) instead. The December 12 arithmetic and catalog checks leave the [reviewer's own observations](reviewer/review-record.md) and the [Signals Engineer's decision](charter.md) open.

## 1. Could exact replay repeat a calculation error?

Yes. The production operation computes squared deviations about the weighted mean. A [separate calculation in the tests](../../tests/test_comparison_checks.py) reads the original YAML numbers as exact fractions, converts native delays to milliseconds, then computes variance from the raw second moment. For a density, multiply by the bin width in its native time unit before weighting.

With delay $t_i$ and bin mass $w_i$, the check uses $m = \sum w_i t_i / \sum w_i$ and $v = \sum w_i t_i^2 / \sum w_i - m^2$. Compare $m$ to the sealed mean and $v$ to the square of the nonnegative sealed RMS width. These examples have exactly representable answers. That property does not establish a tolerance for real measurements.

| Constructed inputs | A · mean, variance | B · mean, variance | Control · mean, variance |
| --- | --- | --- | --- |
| [Default](cases.yaml) | 1 ms, 1 ms² | 3 ms, 9 ms² | 1 ms, 1 ms² |
| [Adversarial](adversarial/cases.yaml) | 2 ms, 1 ms² | 2 ms, 1 ms² | 2 ms, 1 ms² |

Both controls reuse A. In temporary copies, adding 2 ms to all delays increases each mean by 2 ms without changing its width. Doubling every weight leaves both statistics unchanged. The fixture readings stay the same in both checks. The tests also retain the [seconds and milliseconds check](../../tests/test_first_comparison.py) as separate coverage. No transformed cases are added to the reviewer packet.

## 2. Can the public sources be matched?

**No unique profile-to-reference match can be established from the catalog alone.** The checks below concern the [candidate pair](source-plan.md). No observation files were retrieved. Keep each deposit and file separately addressable, and group possible shared observations for analysis until the custodian resolves their identities.

| Proposed match | What the public descriptions establish | Disposition and missing evidence |
| --- | --- | --- |
| [December 21 workbook](https://zenodo.org/records/7552900) against [December 15–21 workbook](https://zenodo.org/api/records/7619093) | The week includes the day. Different filenames and byte sizes identify different files. | **Possible overlap.** Group the December 21 entries for this station pair together pending a match by source session, sounding ID, time basis, frequency and capture lineage. Neither count them twice nor discard one as a confirmed duplicate. |
| December 21 correlation example against the day record's RMS plot | The [provider](https://zenodo.org/records/7552900) describes examples at 11:30 local time and an RMS product at 13:30. The workbook covers a day. | **Withhold the join.** A shared date cannot link either example to a particular workbook row. Ask the custodian to confirm the clock convention, capture, frequency, profile row, reference version and processing chain. |
| [Purple receiver files](https://uwa-channels.github.io/channels/purple/) against each other or a derived profile | Three groups repeat the five receiving systems. The [MAT specification](https://uwa-channels.github.io/docs/file_specifications/) describes an estimated channel with receiver and time axes. | **Independence unresolved.** Preserve experiment, transmission, receiver, interval and parent IDs. Mark alternate views of one observation as dependent. Confirm how to derive a profile and obtain its native reading. |

The deposits list CC BY 4.0. The source owner still needs to document the intended use and access decision in the [manifest](../../build_pack/templates/data_manifest.md). The domain contributors need to establish weighting, effective resolution, masks, processing and uncertainty for the selected cases. Unknown values stay open. Even an exact identity match cannot turn a width calculated from the same profile into an independent measurement.

## 3. What can each participant see?

For the synthetic exercise, all code and keys are public. The staged handoff tests the order of operations. Real blindness would require separate access control and a record of prior exposure.

| Role | Before release | At or after release |
| --- | --- | --- |
| Producer | Approved inputs, task, rule and execution store. Keep the source revision, original prediction digests and sealed bundles. | Check the returned digests and attempt IDs against the original runs. Preserve discrepancies. |
| Reviewer | Follow the supplied [ZIP guide](reviewer/README.md) with separate checksums or [container guide](container/REVIEW.md) with separate launchers and retained evidence. Record first readings from both `blind.md` files. | Evaluate with the matching keys. Return the notes and both verification files. Keep the local stores and full reports together. |
| Reference custodian | Hold B's reading, the expected control outcome, method, uncertainty, input identities, versions and exposure record separately. | After verified replay and recorded first impressions, release the matching version. Record who received it and when. |

The synthetic helper checks both bundle digests. The [report command](report.py) validates the replay and the reference's case identities and checks the declared exposure flag. It cannot detect that somebody read a public answer in advance.

### Failure rehearsal

Each fault was exercised on a temporary copy. A rejected evaluation produces no scientific verdict. Keep a record of the failure even if the command stops before writing a file.

| Exercise | Evidence to keep | Recovery |
| --- | --- | --- |
| No key supplied | Verified replay, blind report and first reading. The comparison is inconclusive without references. | This is the intended pause. Continue after both replays verify and the custodian releases the matching key. |
| Replace only B's reading with the other fixture's B entry | Report error naming B and a different input. No evaluated report is written. | Check the observation and reference identities. If predictions stayed sealed and no protected answer was exposed, retry evaluation with the correct version. Otherwise review the exposure first. |
| Declare reference exposure during execution | Exposure error from the report command and no evaluated report. Record who saw what and when, outside the execution store. | The blind attempt is invalid. Use a fresh, unexposed case for another blind attempt or explicitly scope a retrospective exercise. Rerunning the same exposed case cannot restore blindness. |
| Change prediction bytes, with or without replacing the adjacent checksum | The direct replay command records a digest error in `verification.json`, `verified: false` and no worker attempts. The packet helper can stop earlier with a terminal error. | Preserve the failed copy. Recover the original bundle against the separately retained seal and replay in a fresh directory. If the original cannot be verified, investigate and restart from trusted inputs. Never bless the changed file with a replacement digest. |

For an operational failure, retain the revision, stage, relevant digest, redacted error and any attempt IDs. The reviewer can report a blocker without releasing a key. A comparable disagreement after valid release is a scientific question for the engineer.

## Reproduce the checks

After [locked setup](../../README.md#running-the-w0-workbench), run from the repository root.

```sh
.venv/bin/python -m pytest -q tests/test_comparison_checks.py tests/test_first_comparison.py tests/test_adversarial_comparison.py tests/test_sender.py
```

To exercise the [reviewer helper](reviewer/review.sh) as CI does, use a checkout of the commit you want to test on macOS or Linux with `shasum` available. The helper refuses staged or unstaged edits to tracked files, including documentation. The first command after setup lists any such changes and stops before generating examples. Run the [packet test](../../tests/test_reviewer_packet.sh) separately from pytest.

```sh
(
    set -eu
    git diff --exit-code --stat HEAD --
    work="$(mktemp -d)"
    sh experiments/first_comparison/rehearse.sh "$work/default"
    sh experiments/first_comparison/rehearse.sh "$work/adversarial" adversarial
    sh tests/test_reviewer_packet.sh "$PWD" "$work/default" "$work/adversarial"
)
```

Expect a zero exit status. The test deliberately triggers checksum, missing-file and overwrite errors. It also checks that both blind reports are inconclusive, the default example is supported after evaluation and the adversarial example stays inconclusive. Its final step checks the generated reply against the saved bundles and original checksums. Expect a match for both predictions and six replay links.

These local tests use temporary directories. They leave the original packet untouched. Use the [sender checklist](send-review.md) for a human review.
