> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# SMT I for PlayStation | Dungeon encounters

## Start here

Double-click **windows/Explore-Battles.cmd** to read the English v1.1 disc and open the explorer. The generated HTML works offline without Python or a disc. Use the Battle explorer tab to experiment and the Function map tab to inspect the evidence. The project is an analysis tool, not a playable build.

Try row 0. ID 113 occupies three slots and always appears in a pair on this path. Click ID 242 to see a variable group. Six of its eight size rolls produce one enemy. One roll gives two and one gives three. In the meter panel, set the meter to 1,000. Exactly 100 of 256 inputs pass the final check. Turning on the modifier changes that to 150. A check can also be skipped altogether.

**windows/Test-Encounters.cmd** compiles the new C code and compares it with the verified disc. **windows/Test-Dispatch.cmd** covers the two earlier callbacks. **Check-English.cmd** runs the twelve small helper comparisons. See FIRST-MATCHES.md for compiler details. The map only needs Python 3.10 or newer. To use another disc folder, run these commands from the project directory, omitting --compare if you only have the English image.

```powershell
python tools/battle_map.py "D:\Discs" --compare
python tools/test_encounters.py "D:\Discs"
```

The explorer, CSVs and temporary compiler outputs go in build. Keep that directory private. The source package omits all disc images, extracted files, generated tables and compiler output. Your existing GitHub README can stay as it is.

## What changed

The expanded map has 97 reviewed entries among 3,267 candidate starts. The older windows/Map-Functions.cmd reproduces the smaller scan. The new source file is src/encounters.c. See tools/battle_index.py for each original address and exclusive end. Hexadecimal addresses below use the original module placement. The test linker uses separate synthetic addresses to leave room for different compiler output.

### 1. Movement and the request

800303C0 handles a completed step. Following other checks, 800304D8 updates the meter. Two calls to 8003036C check a tile result, the first for a diagnostic and the second for the decision. Results 11 and 13 skip the encounter check. A successful check stores 1 at field +0x5BB2. For an orthogonal step, 8002D6C4 compares movement direction with facing. Result 1 clears the field immediately. Otherwise 80031370 sets up a turn and 80030B50 can clear it when the turn finishes. The same field is used in other contexts, so its broader meaning is still open.

8003058C installs 8003022C. That callback updates field motion and objects, then sets bit 0x20 at field +8 when +0x5BB2 is zero. The earlier label for 8003102C was too broad. It handles motion and prints an encounter diagnostic. The actual meter decision is at 8004F154.

800446FC calls 8002F7A0 to consume the bit. A return of 1 selects scene 1 at 800447B0. The 16-byte row at 80011010 points to DATA.BIN block 0, entry 80117DA4 and monitor 80044D0C. This connects the resident dungeon code to OV0. The overlay load address 80117790 is inferred from static calls and loader data.

### 2. Trigger formulas

The area routines index 4 by 4 cells with 32 cells per row. Let R be the area rate and P the low seven bits of its parameter. The positive scale is 10 + floor((P + 5) / 4). The divisor byte used in the step increment is 3 in the initial English executable.

- With flag 248 clear, a qualifying step adds floor((R + scale) / divisor) and clamps the meter to 0 through 2,550. Flag 255 resets it in the step update. The suppression check can hold the meter. Otherwise a zero rate resets it.
- The dungeon check at 8004F154 in mode 1 passes when 10 times the random byte is strictly less than the adjusted meter. At 2,550 without the modifier, byte 255 still fails.
- With flag 248 set, 8004EF50 uses the adjusted rate plus scale times the low four random bits. A sum of 255 or more passes. This path skips the normal step increment.
- Both rules can multiply their respective input by 1.5, rounding down for nonnegative values. The helper checks a direction opposite to facing. Its in-game meaning is unverified. Flag 255 or suppression can block the final draw. 8004EEFC checks row zero with a threshold from party slot zero, even when the caller supplies another row.
- The percentages assume uniform inputs. They describe individual checks after the gates pass. They cannot predict the next fight or a distance between battles.

### 3. Formation and battle states

8003A6DC reads the row number from the second byte of a region cell, adding 9 with flag 47 in area types 10 and 31. Its second output uses a separate weighted lookup. The row table at 800A91D4 spans 896 bytes before a different table at 800A9554. It contains 56 rows of 16 slots and 182 distinct IDs. Which rows each map actually reaches is still unverified.

The ordinary path at OV0 80118B38 calls 8004AEA4 and 8004AF6C. The first uses the low four bits to select a slot. The second uses the high nibble of byte 14 in a 26-byte record. Codes 8 through 15 give a count of code minus 7 without another draw. Other codes add one of eight offsets, from -3 to +3 with 0 twice, then clamp to 1 through 8.

8004BED8 initializes a 124-byte combatant slot. The single-group loop starts at 16. When the workspace enables two groups, a second loop starts at 20 with its own ID and count. The two-group inputs and scripted encounters need separate investigation. The per-ID counter at party +0x1338 + 4 times ID is incremented for IDs below 255 and capped at 999 on normal inputs.

801189EC dispatches five setup states. State 4 installs 80118F8C and clears the phase at task data +0x1000. The next table at 801177EC has 17 entries. Trace the writes to that phase and the substate at +0x1002 next. Follow the calls at 80119290 through 801192F0 before naming commands. To check this in a debugger, observe the first write to the request bit, scene 1, and the selected ID at task data +0x100C on the same dungeon step.

## Evidence and boundaries

The new suite compares 30 original routines with relocated C builds in 50,617 paired cases. It checks integer results, non-stack writes and external call records. It covers all 256 byte values in all 56 selection rows and every observed ID in all eight size branches and all eight slot positions. The test CPU implements a small MIPS subset including delay slots. It supplies controlled random draws, position, tile result, secondary region output, facing modifier, memory clearing and stat helpers. Tests use valid input domains, including moving cardinal steps for relative direction. These are isolated checks with some integrated calls. Rendering, live battle flow, final derived stats and English names remain unverified.

All 30 reviewed ranges, encounter rows, the record region and group offsets match between the two original versions. The surrounding overlay differs. That comparison is distinct from comparing our C build to the game. No new byte-perfect matches are claimed. Across all three suites there are 44 C reconstructions and six exact helper matches. These counts do not measure game completion.
