# Crossfade · Start the independent replay

**Can you reproduce a colleague’s calculations and tell when to trust the same judgment on a second measurement?** Try two synthetic examples. No real data or scientific sign-off is involved.

**Setup → replay → take notes → evaluate → return three files.** A blocker report is useful too. Save the project README, meeting materials and public answer keys until after your first reading. If you already saw them, mention it and continue.

## What you are looking at

- A and B are **delay profiles**. Each assigns weights to delays. Root-mean-square (RMS) width measures spread around the weighted mean in milliseconds.
- The **counterexample** reuses A’s samples with a different declared measurement resolution.
- **Replay** checks the sealed calculations. **Evaluation** compares readings with a separate answer key. Some interpretations may remain open even after replay succeeds.

## 1. Check the packet

Extract the ZIP. Put the separately received checksum file **beside** the extracted folder as shown. Never regenerate it from the packet.

```text
your-folder/
  retained-sha256.txt
  crossfade-review/
    README.md  review.sh  review-record.md
    revision.txt  platform.txt  default/  adversarial/
```

Run each block from `crossfade-review`. On macOS, type `cd` and a space in Terminal, drag the folder into it and press Return. You can restart Terminal between steps.

```sh
cat platform.txt
uname -sm
git --version
uv --version
command -v shasum
```

**First two lines must match.** If they differ, stop and send both to the producer. `Darwin arm64` means native Apple silicon macOS. Check for [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/) versions and a path to `shasum`. Use approved installations.

## 2. Prepare the source once

This downloads the published commit in `revision.txt`, Python and locked packages. A detached checkout is expected. Leave the source unchanged.

```sh
git clone https://github.com/ifrit98/Crossfade.git Crossfade &&
git -C Crossfade switch --detach "$(cat revision.txt)" &&
(cd Crossfade && uv sync --locked --managed-python --extra dev &&
    .venv/bin/python -m pip check)
```

Continue only when the dependency check passes. The remaining steps run offline. The `review.sh` helper verifies both digests and writes results to a new `review/` folder.

## 3. Replay, then pause

```sh
sh review.sh replay
```

Wait for **Both replays verified**. Open the following files in a text editor. A Markdown preview makes the tables easier to read.

- `review/default/blind.md`
- `review/adversarial/blind.md`
- `review/reply/review-record.md`

**Write your first impressions in the third file now.** What would you carry over from A to B? Which inference would you withhold, and why? In each report, follow one original-samples link under Evidence. A partial answer can still include the requested width. The report explains any omitted normalization. The reference columns are intentionally empty or unavailable at this step.

## 4. Evaluate after taking notes

```sh
sh review.sh evaluate
```

Wait for **Evaluation complete**. Compare `comparison.md` with `blind.md` in each example's folder. Open `review/adversarial/walkthrough.html` in a browser. Keep its folder intact for the evidence links. Which explanation held up? What could the summary alone never tell you?

## 5. Return only the reply

Finish `review/reply/review-record.md` without rewriting your first reading. Each verification file should say `"verified": true` and show original and replayed IDs for A, B and the counterexample. Return the three files inside **review/reply/** to the person who sent the packet through your agreed channel. The helper sends nothing. Keep the checkout, stores and reports local.

## If something stops

| Symptom | What to do |
| --- | --- |
| Missing file, tool or clone access | Check your folder against step 1. Check the tool versions and network access. Keep the first error. |
| Wrong revision, source edits or software difference | Keep the failed attempt. Check `revision.txt`, platform and the locked setup. Ask for a matching packet if the platform differs. |
| Missing, repeated or different checksum | Stop. Ask the producer to verify the packet and separately supplied digest file. Never edit either to force a match. |
| Replay failed or no verification appeared | Do not evaluate. Look in `review/default/replay/verification.json` and `review/adversarial/replay/verification.json`. An early failure may leave no file. |
| Existing review or evaluation | Resume at the next unfinished step after a successful run. If a new attempt is needed, keep this folder and extract a fresh copy under a different parent with the same separate checksum file. |

If blocked, send the step, command, first relevant error, platform and any available failed verification file. Use the blank [review record](review-record.md) if no reply folder exists. Redact secrets, personal paths and unrelated data. No need to finish the science questions to report a problem.
