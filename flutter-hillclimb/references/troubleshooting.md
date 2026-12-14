# When something goes wrong

## The script printed PENDING or "no verdict"

The reply was missing a piece, so nothing was decided. Nothing was lost and nothing needs redoing from scratch.

| Message | What to do |
| --- | --- |
| `no parseable JSON block` | Ask the same chat for the Output block verbatim, save the new reply, run the same `finish` again. |
| `missing criterion score: layout` | Same: re-ask with the same images. Never type the number yourself. |
| `score "x" is not a whole number 0-10` | Ask for whole numbers (7, not 7.5). |
| `a finding has no evidence` | Ask it to say which image and where. |
| `labels must be A, B or same` | The compare reply used words. Re-ask for the template's block. |
| `regression missing evidence — re-ask with the same images` | A regression entry was missing `worse_in`, `evidence`, or `what`. Nothing was decided and nothing was repaired for you. Re-ask with the same images and the Output block verbatim. |
| `the skeptic reply had no JSON block` | Re-ask the skeptic chat for the Output block verbatim, save the new reply, run the same `--skeptic` command again. |
| `skeptic evidence missing — re-ask with the same images` | A `confirmed`/`retracted` entry was missing `evidence`, `what`, or `why`. Nothing was decided. Re-ask with the same images. |

The fixed command to retry is the one `hillclimb next <run-dir>` prints.

## adb problems

| Symptom | Fix |
| --- | --- |
| `adb: command not found` | Install platform-tools and put it on PATH, or use the golden-test capture route in capture.md. |
| `no device/emulator authorised` | `adb devices`; on the phone accept "Allow USB debugging". |
| `--both needs two devices` | Attach exactly one emulator and one phone, or drop `--both`. |
| Screenshot is black or blank | The screen was off, or the app draws in a secure surface. Wake the device, reopen the screen. |
| Theme did not change | The app does not follow system brightness. Capture light and dark by toggling inside the app instead. |

## The climb looks wrong

| Symptom | Cause |
| --- | --- |
| Every round picks `same` and never moves | The criteria are too vague, or the reviewer cannot see the defect. Sharpen the criteria definitions, or make one change per round instead of five. |
| Two rounds in a row reverted | The rule stops the climb here on purpose. Report what lost and why, propose a different approach, wait for the user. |
| Reviewer answers `same` every time | Either the change is invisible or the captures differ in something other than the design (device, theme, content). Check the images before blaming the reviewer. |
| You want to change criteria mid-climb | Do not. Start a fresh run directory: earlier rounds are no longer comparable. |
