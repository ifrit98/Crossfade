# Crossfade | Signals Engineer review

## Which judgment carries from A to B?

Think about switching between sonar and HF radio. Which parts of a propagation analysis can you reuse, and what would you check again before trusting the same interpretation?

Try two synthetic examples. Each has two delay profiles, A and B. A third run reuses A's samples at a different declared resolution. No real measurements or sign-off needed.

## How Crossfade works

1. **Keep the source.** Crossfade starts with supplied profiles. A local store preserves delays, weights, units and processing history. Each result links back to its samples.
2. **Measure each profile.** The workbench computes root-mean-square width about the weighted mean delay in milliseconds. A rule compares the width's uncertainty interval with the declared resolution.
3. **Replay locally.** Your machine checks the sealed inputs and predictions against separate checksums. It repeats each example's three runs in its own fresh store. You decide what the results mean.

## Your review

- **Start with your delivery.** Open the extracted ZIP's `README.md` or the container's `launchers/REVIEW.md`. Follow that guide through replay. Leave project pages and meeting materials closed.
- **Pause before evaluation.** Once both replays verify, read both `blind.md` reports. They show predictions and withhold the key. Follow one original-samples link in each. In `review/reply/review-record.md`, note what you would infer, what you would withhold and why. Mention any answers you saw earlier.
- **Then evaluate.** For a container, request the evaluation folder now. Follow the guide to compare your reading with the arithmetic key. Keep your first notes. Add what changed, what carried over to B and what took extra work or help.

## What to send back

Return only the three files in `review/reply/` through the agreed channel. The helper sends nothing.

- `review-record.md`
- `default-verification.json`
- `adversarial-verification.json`

**Blocked?** Stop and keep the folder. Send the step, first error, OS and processor. Remove private paths and secrets. A blocker alone is useful.
