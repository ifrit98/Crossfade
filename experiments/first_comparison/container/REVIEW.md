# Crossfade · Replay two synthetic examples

Start with **replay**. Stop to record what you think before you run **evaluate**. Keep meeting materials and answer keys closed until then. If you have seen them, note that in your reply.

A and B are delay profiles. Each assigns weight to delays. The root-mean-square width describes spread around the weighted mean in milliseconds. A third case uses the same samples as A with a different declared resolution. The question is which judgments you can carry from A to B.

## Before you start

This is a container rehearsal. Confirm your host with the sender. Use approved installations of Docker running **local Linux containers** with `linux/amd64` support, Python **3.11 or newer** and either PowerShell or a POSIX shell. The helper uses Python’s standard library to check the image before it loads. All calculations use the supplied image. No checkout, package installation or registry login is required.

Use a fresh local folder Docker can share. Choose a path without commas, double quotes or line breaks. Keep the original files as received, including the unexpanded `image.tar`. Get **launchers** and **retained** from the sender through a trusted route independent of the packet. If either is missing or untrusted, stop and contact the sender.

```text
your-folder/
  launchers/   REVIEW.md  host.py  review.ps1  review.sh
  retained/    runtime.json  retained-sha256.txt
  packet/
    image.tar
    bundles/
      default/       predictions.json  predictions.sha256
      adversarial/   predictions.json  predictions.sha256
```

Run commands from `your-folder`. Use one column throughout. Check that Docker reports a running server and the selected Python is recent enough. PowerShell tries `py -3`, then `python3`, then `python` in order of availability.

| Step | PowerShell | POSIX shell |
| --- | --- | --- |
| Check Docker | `docker version` | `docker version` |
| Check Python | `py -3 --version` or the available command above | `python3 --version` |
| Replay | `.\launchers\review.ps1 replay` | `sh launchers/review.sh replay` |

## Pause after replay

Wait for **Both replays verified**. The helper loads the image locally, runs offline and writes a new `review/` directory. It sends nothing.

1. Read `review/default/blind.md` and `review/adversarial/blind.md`. Open an original-samples link in each. Keep the directories together so the links work.
2. Write your first impressions in `review/reply/review-record.md` and save as UTF-8. Which inference would you withhold? What did you have to check again on B?
3. Leave the other files untouched. You may close the terminal and return to the same folder later.

## Evaluate after taking notes

Get the matching `evaluation/` folder from the sender and put it beside `review/`. Leave `synthetic.yaml` and `adversarial.yaml` unchanged inside it. Run the command for your shell.

| PowerShell | POSIX shell |
| --- | --- |
| `.\launchers\review.ps1 evaluate` | `sh launchers/review.sh evaluate` |

Wait for **Evaluation complete**. Compare each `comparison.md` with its `blind.md`. Open `review/adversarial/walkthrough.html` in a browser. Finish the notes without rewriting your first impressions. Record setup, rework, help needed and time only if observed.

Return only the three files in **review/reply/** through your agreed channel. These are `review-record.md`, `default-verification.json` and `adversarial-verification.json`. Keep the image, reports and stores local.

## If blocked

Stop at the first error. Preserve the folder. Share the step, command, first relevant error, OS, CPU and any failed `review/<example>/replay/verification.json`. Redact private paths, credentials and unrelated data.

- For Docker, architecture, file sharing, Python or script-policy errors, ask the sender or local support about an approved setup. Select a local Docker socket or Windows named pipe. The helper refuses remote contexts, linked inputs and duplicate fields in the runtime manifest.
- For missing files, changed checksums, runtime differences or mismatched keys, ask the sender to verify the release. Never regenerate checksums or edit evidence to continue.
- If replay succeeded, resume with evaluation. A failed replay or partial evaluation needs a fresh folder after the cause is addressed. Keep the failed attempt. A blocker report is useful on its own.
