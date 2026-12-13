---
name: flutter-hillclimb
description: Improve one Flutter screen in reversible rounds, using screenshots judged by a separate chat session and tallied by a small local script. Use when the user wants to improve or polish a Flutter screen's design with screenshot-based reviews, compare before/after captures, or run a design hillclimb on a mobile app. Do not use for ordinary code refactors or backend work.
---

# Flutter UI hillclimb

A small loop, no council, no delegation, no extra model accounts:

1. You capture the screen from the emulator or a real phone.
2. A **separate chat session** — the user's other model window — sees only the images plus a brief and scores them.
3. The local script `scripts/hillclimb.py` tallies the reply, measures how much the same reviewer wobbles, compares before/after blindly, and prints keep or revert.
4. You keep the change or revert the commits. Never patch a losing change forward.

You do the building. You never produce a score.

## Setup (ask once, then work)

Ask for these together and wait for the answers before capturing or editing:

- The screen and the route that opens it. Exclusions. The complaint in the user's own words. Languages and target sizes. Which states matter (empty, loading, error, long text, RTL if the app ships Arabic).
- **Reviewer**: which model and window will judge. Emphasise: a fresh chat per pass, images only, no repository link, no mention of what changed.
- **Criteria**: propose 3–5 for this screen, each with a one-line meaning of success. Get agreement. Frozen for the whole climb.
- **Budget**: 4 rounds by default.

Then:

```sh
run=".hillclimb/<screen>"
python3 <skill-dir>/scripts/hillclimb.py plan "$run" --screen "<screen>" --criteria "clarity,layout,spacing" --rounds 4
```

Add `.hillclimb/` to `.gitignore`.

Before the first capture, send the reviewer **one** image and ask what it shows. If it cannot describe it, review is impossible: stop and offer the unscored route ([references/unscored.md](references/unscored.md)).

## The loop is three commands, and only one of them needs the user

Run the script; do not hand-build folders or copy files around. `start` plans (first time only), captures,
writes the prompt, and prints the single command that comes next.

Preferred: the `hc` wrapper in the skill folder, which knows the python path and the run dir.

```sh
hc preflight lib/features/<screen>/        # 0-token static Flutter UI check before capturing
hc start --screen "<screen>" --criteria "a,b,c" --themes light,dark   # first time only
hc start --scroll [N] [--stitch]           # exact 0px-overlap scroll + resized upload/ + auto-copy prompt
hc start --resume --scroll [N]             # continue scrolling from last saved position
hc start --fast                            # blind A/B compare only (saves 50% tokens on small tweaks)
hc start --api gemini                      # optional automated vision API (uses GEMINI_API_KEY)
hc start --label 0b                        # second pass, measures noise
hc finish <round> --clip                   # read reply straight from clipboard (or pass <reply-file>)
hc finish <round> --compare --clip [--fast]  # true blind A/B verdict -> pass or revert
hc settle "<decision>"                     # record a settled design decision so reviewer stops flagging it
hc next | hc status | hc logs
hc html [round] [--embed] [--open]         # before / after / diff heatmap in the browser
```

Use `hc logs` before reporting a round: it lists the score movement per round and every finding that is
still open. Use `hc html <round>` when showing the user before/after images; `--embed` makes one shareable
file, `--open` opens it.

Without the wrapper:

```sh
H="python3 <skill-dir>/scripts/hillclimb.py"; run=".hillclimb/<screen>"

# first time only: pass the screen and the agreed criteria, they are remembered after this
$H start "$run" --screen "<screen>" --criteria "clarity,layout,spacing"

# second pass on the same images - measures noise. Do this once per climb.
$H start "$run" --label 0b

# after each design change: capture + prompt again
$H start "$run"
```

Every `start` ends with **one** thing for the user: open a new chat with the listed images, paste the prompt
file, save the reply, then run the single `finish` line it printed. The script advances itself:
`finish` on a score writes the blind-comparison prompt, `finish --compare` prints keep or revert, and
`finish` on `0b` runs the noise calculation.

```sh
$H finish "$run" 1 reply-1.txt        # -> prints the next command
$H finish "$run" 1 --compare reply-1c.txt   # -> PASS (keep) or FAIL (revert)
$H next "$run"                        # stuck? prints the one command that comes next
$H status "$run"                      # where the climb stands
```

Do not ask the user to choose criteria keys per round, edit JSON, or assemble paths. The only questions
they answer are the ones at setup, and the only manual step per pass is carrying the reply back.

**Keep** only if the reviewer picked the new capture **and** no score fell by more than the noise.
`same` counts as revert, a tie counts as revert. **Revert** otherwise, never patch a losing change forward.
If separable fixes survive, recapture and judge them once as `<n>r`; if attribution is unclear, revert the round.

Capture rules that the script cannot check for you: same device type as the kept round, same content, no
private data, no clock or version clue that gives away which capture is newer, and inspect every image before
spending a reviewer pass. Read [references/capture.md](references/capture.md) when a platform needs a
different command, and [references/troubleshooting.md](references/troubleshooting.md) when a reply is refused.

## Stop, pause, finish

Stop when the reviewer's overall is **9+ with no high-severity findings**, or when the budget is spent (report and ask before extending).

**Pause after two consecutive rounds with nothing kept**, even if told to continue automatically. One reviewer holds one repeated opinion; two losses is that opinion settling. Say what you would try differently and wait.

Before reporting, run the behavior pass in [references/behavior-pass.md](references/behavior-pass.md): keyboard and focus, 320pt width, font scale 1.3, RTL, long strings, sheet and dialog placement. A still image cannot show any of those.

Report in [references/reporting.md](references/reporting.md) format: the reviewer's sentence first, the score table, the noise, the blind pick, what changed, what stays open. Name the reviewer and the device used.

## Rules that do not change

- You never write, guess, average or "sanity-check" a score.
- One reviewer identity for the climb; a different model or window means a fresh directory and a new double baseline.
- The reviewer sees images and the brief only: no code, no diff, no round number, no hint.
- Evidence folders are immutable per round; never overwrite `shots/<label>/`.
- Flutter-specific defaults unless the user says otherwise: Material 3, respect `MediaQuery.textScalerOf`, test at 320dp wide, dark theme is a first-class state not an afterthought.

## Files

| File | Holds |
| --- | --- |
| `scripts/hillclimb.py` | plan, capture, prompt, tally, noise, blind compare, diff. Standard library only. |
| `assets/score.md` | The scoring prompt the reviewer receives. |
| `assets/compare.md` | The blind A/B prompt. |
| `references/capture.md` | Flutter capture per platform: adb, iOS simulator, Flutter tests, golden tests. |
| `references/behavior-pass.md` | What screenshots cannot show. |
| `references/reporting.md` | Report shapes. |
| `references/unscored.md` | The no-reviewer route: a concrete Flutter design checklist. |
