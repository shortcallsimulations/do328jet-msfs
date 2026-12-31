# QRH checklist source format (.qrh)

Plain UTF-8 text. One file per chapter. Leading whitespace is ignored. Blank lines are ignored.
Lines starting with `//` are comments (use them for anything you could not resolve: `// TODO: ...`).

## Chapter and procedure headers

```
# CHAPTER elec | Electric
## L or R AC VOLT FAIL
@id: elec-ac-volt-fail
@cas: L AC VOLT FAIL; R AC VOLT FAIL
@alert: C
@sub: IN FLIGHT
@page: 3-1
```

- `# CHAPTER <chapter-id> | <Chapter title>` — once, first line of the file.
- `## <TITLE>` — starts a procedure. Title exactly as printed in the QRH (keep "L or R", "BATT 1 or BATT 2", etc.).
- `@id:` — unique, lowercase kebab-case, prefixed with the chapter id (`elec-...`). Required.
- `@cas:` — optional. The CAS / warning-panel messages this procedure answers, separated by `;`, each spelled EXACTLY as in
  `cas_texts.txt` (the sim's message list). Only list messages that exist in that file; if the QRH name differs slightly
  (e.g. QRH "BAT 1 FAIL" vs sim "BATT 1 FAIL") use the sim spelling. If no sim message matches, leave it out and add
  `// CAS? <QRH name>` so it can be reviewed.
- `@alert:` — optional: `W` (red warning), `C` (amber caution), `S` (status) when the QRH names the alert type.
- `@sub:` — optional subtitle printed under the title (e.g. `IN FLIGHT`, `ON GROUND`, `Approach and Landing`).
- `@page:` — the QRH page label where the procedure starts, ASCII hyphen (`3-1`, `14`, `CL 3`).

## Body lines

| Syntax | Meaning |
|---|---|
| `1. Challenge \| Response` | numbered step with a response (the dotted leader in the QRH becomes ` \| `) |
| `- Challenge \| Response` | un-numbered step (QRH shows a dash) |
| `1. Text` | numbered step without a response (e.g. `4. Land at the nearest suitable airport`) |
| `- Text` | un-numbered step without response |
| `* Text` | timing / plain instruction line, not a step (e.g. `* After 10 sec:`, `* At safe altitude:`, `* Wait to see if smoke source is eliminated – if not:`) |
| `? Text` | branch condition (the QRH's square bullet ■, often extracted as `"`), e.g. `? In case of ENGINE FIRE:` |
| `?? Text` | condition nested inside a branch (e.g. `If ENG FIRE (WARNING) still persists – after 30 sec:` when it sits inside a `?` branch) |
| `NOTE: text` | note |
| `CAUTION: text` | caution box |
| `WARNING: text` | warning box |
| `END` | the QRH's END marker |
| `TH: a \| b \| c` | table header row (bus equipment lists etc.) |
| `T: a \| b \| c` | table row |
| `TABLE: title` | starts a table (followed by TH/T rows) |

Rules:
- Merge wrapped lines: a response or text that the QRH wraps over several lines becomes ONE line.
- A third `|` field is the crew assignment, used in the NORMAL checklist only: `- Start selectors | OFF | F`.
- Keep step numbers as printed (the QRH restarts numbering inside branches — keep that).
- Cross references: when a step says to apply another procedure, append `[[Exact Title Of That Procedure]]` at the end of the
  line, e.g. `3. SINGLE ENGINE OPERATION procedure | Apply [[SINGLE ENGINE OPERATION]]`.
- Plain conditions that are NOT marked with the square bullet in the QRH (e.g. `If all other electrical indications are normal:`)
  are `*` lines, not `?` branches. Use `?` only where the QRH prints the square bullet (mutually exclusive alternatives).
- Text fidelity: copy challenge / response wording, values, limits, speeds, page refs exactly. Normalise only: typographic
  quotes to plain `"`, dotted leaders removed, `cont'd` / `Cont'd next page` markers dropped, page headers/footers dropped.
  NOTES and CAUTIONS may be tightened slightly but must keep every operational fact and number.
- `INTENTIONALLY LEFT BLANK` pages and tables of contents produce nothing.
- Figures/diagrams you cannot express: add `// FIGURE: short description` at that point.
