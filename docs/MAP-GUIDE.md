> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

> Historical guide to the first scan. Use windows/Explore-Battles.cmd for the expanded map and see BATTLE.md for the latest counts.

# SMT I | English v1.1 function map

## Start here

No game data is bundled. This map targets English v1.1 and does not need the Japanese image.

- **windows/Map-Functions.cmd** generates the map and opens it in your browser. It only needs Python 3.10 or newer.
- **windows/Test-Dispatch.cmd** tests the new movie and battle routines. It requires the compiler setup used for the first milestone.
- **Check-English.cmd** runs the original twelve checks. Six short helpers match exactly with the original local tools.
- **Compare-Archives.cmd** is optional and needs both images.

If you keep the English disc elsewhere, open a terminal in this folder and run `python tools/function_map.py "D:\Discs" --test`. Leave out `--test` to skip compilation. Open `build/SMT1-Function-Map.html` after it finishes. The two CSVs in the same directory contain candidate starts and direct call sites. Address columns are hexadecimal. Import those as text in spreadsheet software.

## Three places to look

1. Select **Battle**. The callback at **8003022C** is registered by an address store at 8003058C. That explains why a valid callback can show zero direct calls. It calls 8003102C and 80029398, checks a 16-bit field at offset 5BB2 and sets bit 0x20 at offset 8 when that field is zero. This is the one-shot battle scene request. See BATTLE.md. The diagnostic text provides the label. The escape callback begins at 80032D08.
2. Search **80046FF0**. The selector checks the movie ID, chooses a path and parameters, then calls 800461A0. The seven resolved sites below cover the seven valid movie IDs. An out-of-range ID returns -1 without entering playback.
3. Choose **OV6** in the module filter. The references at 80118C84 through 80118D94 point to input control labels. Use the module ID together with the address. Each of the eight blocks appears to occupy the same memory slot at different times.

| ID | Stream | Caller module | Call site |
| --- | --- | --- | --- |
| 0 | ATLUS.STR | OV7 | 8011800C |
| 1 | OP01.STR | OV7 | 801181CC |
| 2 | OP02_A.STR | OV7 | 8011820C |
| 3 | G_OVER00.STR | Main | 80014858 |
| 4 | TERMINAL.STR | OV3 | 801187A8 |
| 5 | KONGO.STR | Main | 8005B4CC |
| 6 | END00.STR | OV7 | 8011B420 |

## What the tests establish

The two C files use test linker scripts to place their code and resolve external symbols. The interpreter runs both the original and rebuilt machine code. At the boundary of each external call it records arguments and supplies a controlled return value. It compares both versions with expected calls, writes and, for movies, return values. Playback and the internals of the two battle helpers are outside the test. The battle test can change the global pointer between calls to check that the callback reloads it.

The first run passed 192 movie cases and 72 battle cases. Both functions produce different bytes. They are behavioral reconstructions. The separate leaf test covers 71,509 cases. No full game build or emulator session is implied.

## How the scan works

The archive loader reads a pointer to 80117790 from 80010308. The request function handles the first eight indices specially. In each block, subtracting candidate stack frame offsets from absolute call targets independently gives the same leading placement, 80117790. This is strong static evidence. A runtime trace is still needed to verify timing and residency.

The scanner searches bounded code regions. It includes direct call destinations, reviewed entries and plausible stack frames immediately following a return and its delay slot. Some targets can be library helpers, internal entry points or data mistaken for code. Indirect calls, tail jumps and many callbacks are absent. A call into the shared slot from Main stays unassigned. English-specific targets outside these windows also stay unresolved. Treat the 3,266 candidates as a working index.

| Region | Candidate starts | Direct targets | What led to the label |
| --- | ---: | ---: | --- |
| Main | 2,417 | 1,854 | Entry, field map, encounter, archive, movie and save references |
| OV0 | 201 | 173 | Alignment, stats and settings labels |
| OV1 | 82 | 62 | Command list and party headings |
| OV2 | 129 | 117 | Level and result text. Exact role unknown |
| OV3 | 19 | 8 | Calls the terminal movie |
| OV4 | 220 | 154 | Cost and condition text |
| OV5 | 72 | 43 | No confirmed role |
| OV6 | 46 | 40 | Symbol, cursor and finish controls |
| OV7 | 80 | 44 | Intro, ending and credits references |

The 46 reviewed entries include twelve helpers from the first milestone. The scan found 11,583 direct call sites. Of those, 95 enter the shared slot from Main and 16 go outside the mapped regions. These figures are not whole-game progress.
