> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# Shin Megami Tensei I • PlayStation combat

English v1.1 is the primary target. The Japanese disc is a reference. No disc files are modified. This is an investigation of individual routines. A playable build, language switching and a whole-game progress report remain future work.

## Start here

Open the generated SMT1-Combat-Lab.html in your browser. It works offline. Try these examples before changing the other controls.

1. Change **Front row** to **Back row**. Your party member loses eight initiative points and the enemy goes first.
2. In **Accuracy**, change the roll from 50 to 49. A roll exactly on the threshold passes.
3. In **Damage**, change Physical to Magic. The example changes from 27 to 47. Set affinity to 50% to see 23 after truncation.
4. For **ID 200**, change the item roll from 18 to 19. The first roll passes and the next one fails. Click a green address to read about that routine, then use **Combat lab** to return.

The panels use independent inputs. A miss in the second panel does not turn off the damage example. The Battle explorer tab covers dungeon encounters. The function map now has 147 reviewed labels among 3,268 candidate starts. Several labels come from tracing callers by hand. A label alone does not mean a function has been reconstructed.

## Rebuild or test

**windows/Explore-Combat.cmd** reads the English image from the configured folder and builds the lab. **windows/Test-Combat.cmd** compiles src/combat.c and tests it. Use Python 3.10 or later. The tests also need Clang and MIPS-capable LLD. FIRST-MATCHES.md describes the local compiler setup. The experimental MIPS-I warning is expected.

For a different disc folder, open PowerShell in the repository root and substitute your path below. Omit --compare when only the English disc is available.

```powershell
python tools/combat_map.py "D:\Discs" --compare
python tools/test_combat.py "D:\Discs"
```

Older launchers reproduce earlier stages. Check-English.cmd covers the first twelve helpers. windows/Test-Dispatch.cmd checks the two scene callbacks. windows/Test-Encounters.cmd covers movement and battle setup. The build directory holds generated pages, CSVs and compiler output. Keep those local along with disc images. The repository excludes those files and the standalone lab contains only analysis and selected numeric fields.

## Evidence and test limits

The 35 new C routines passed 13,655 paired cases. Combined with the earlier 71,509 helper, 264 callback and 50,617 encounter cases, that gives 136,045 comparisons across 79 routines. The six earlier exact matches still total 64 bytes. Test counts do not measure the percentage of the game decompiled.

- tools/combat_index.py lists each original start and exclusive end, with the common 0x80000000 base omitted. Main addresses refer to SLPS_031.70. Battle code at 0x80117790 and above refers to overlay zero here.
- The original English and Japanese instructions in all 35 ranges were identical. This comparison does not cover every caller, table, language asset or special handler.
- linker/combat.ld gives each rebuilt function a separate test address. tools/test_combat.py compares return values where meaningful, final bytes written outside the stack and logged external calls. tools/battle_cpu.py implements the integer instructions needed here. It does not emulate the whole console.
- Both sides share some original helpers. Random draws, equipment queries, special skill callbacks, dungeon restrictions and several interaction effects are controlled in the tests. The tests verify calls to those dependencies without proving their full behavior. A few examples set temporary values in test memory, including spell power 30 and each status affinity.
- The figures for hits and drops count possible byte values. The percentages assume equally likely inputs. The lab uses simplified JavaScript calculations for these examples. The C tests also check the defaults and the item boundary against the original code.

## Follow the battle

The menu near 80119378 leads to four routes. The labels below describe the observed control flow. State numbers are decimal. Addresses and masks are hexadecimal.

| State | Address | Observed behavior |
| --- | --- | --- |
| 8 | 8011A040 | Fight collects commands via 8011D904. |
| 9 | 8011A52C | Build an action queue and process slots through 8011B180. |
| 10 | 80119670 | Call interaction code in the main executable and apply an outcome via 8012372C. |
| 11 | 80119A08 | Check escape and handle repeated failures. |
| 12 | 80119B64 | Prepare automatic combat. |
| 13 | 8011A7F8 | Process results and rewards. |

### Turn order and targeting

8012248C doubles the speed field at decimal offset 58 and adds the low four bits of a random draw. The first three party positions receive half their speed rounded up. Command 7 also adds half the folded 16-step phase, rounded down. Stat names describe their apparent roles and still need comparison with the in-game stat screen.

80122538 skips missing party positions and conditions masked by F070. Workspace flag 2000 can suppress the party. Mode 8000 excludes enemies and C000 excludes party members. Each active enemy consumes two scores, discarding the first. Negative scores are sorted in ascending order, preserving the original sequence on ties. Skipping the discarded draw changes the random sequence for later actions.

8011D468 chooses from a nonempty opposing list using a remainder. 80122A5C handles a different selection path. It ranks eligible party members using random scores and reduces rear scores to 75% before sorting. This is a score penalty. The final selection probability depends on the other scores.

80122774 checks restrictions, compares party speed and luck with the first active enemy, then may use a second random check. Results 144, 145 and 146 correspond to success, failure and a blocked exit on this path. The caller can override a failure after repeated attempts.

### Accuracy and damage

80122908 has special cases for targeting mode, command and target conditions. For an ordinary physical check, take evasion minus accuracy plus 24. A negative difference passes immediately. Otherwise let q be the game's rounded division of that difference by 4. A byte passes at or above q times the rounded division of q by 2. Mode zero exits the helper with zero. Its caller determines what happens next.

For nonnegative inputs the division helper at 8004E7A0 substitutes 1 for a zero divisor, takes the integer quotient and adds one when the remainder is at least the truncated half-divisor. Even division by 1 adds one. Ordinary floating-point rounding can give different results.

- **Physical** at 80122F30 starts with attack multiplied by four plus the rounded quarter of attack, i.e. attack × (4 + roundDiv(attack, 4)). Apply the attack and defense stage factors to their respective values in eighths, divide with the game helper, subtract one and clamp at zero.
- **Magic** at 801230B0 uses a stage-adjusted power times caster magic for a regular positive-power skill below ID 87. Divide by the target magic plus roundDiv(defense, 8), subtract one and clamp at zero. IDs 87 and up with nonzero power use the physical branch. IDs 103 and 105 receive a 150% multiplier on that branch.
- **Zero power** can bypass the assignment to saved register s1. The store near 801232E8 then depends on the caller. The C reconstruction accepts this value explicitly. The test harness initializes the original register to match.
- **Protection and affinity** are separate. 801234C0 checks special protection first. 8012369C scales codes 0 through 8 in eighths. Codes 9 through 12 give 150%, 200%, 250% and 300%. Caller logic near 8011C598 handles half redirection, full redirection and absorption for codes 13 through 15. Status attempts have a separate path at 80123314.
- **Guard and HP** come later. Command 9 can quarter ordinary damage with a minimum of one near 8011CAAC. Some paths skip this. Raw changes and clamping are separate helpers.
- **Critical hits remain open.** The roll below 64 in one physical path checks for an equipment effect. Neither that check nor the two skill multipliers establishes a general critical-hit rule.

### Interaction and rewards

8012372C handles results once interaction code has run. For example, codes 2 and 3 set opposite queue restrictions. Code 5 removes a target and can lead to cleanup. Code 8 can request reinforcements. Code 9 can copy an enemy into a free slot. The conditions for dialogue choices and recruitment need separate tracing in the main executable around 8005685C and 80056914.

80123984 leads into per-defeat awards. Each 26-byte record supplies a level and packed multipliers. For a code below 8 multiply the base directly by the code. Otherwise truncate the base divided by 8 before multiplying by the code minus 7.

| Helper | Calculation |
| --- | --- |
| 80123EF0 | Start XP at four times enemy level with the high half of byte 21 as multiplier code. Each four levels below the enemy doubles XP up to five times. At least four levels above, divide by the truncated level gap divided by four. Minimum one XP. |
| 80123FCC | Money uses eight times level and the upper half of byte 23. The wallet limit is 999,999. |
| 80124008 | MAG uses four times level and the lower half of byte 23 for IDs 185 and above. The limit is 99,999. |
| 80123E28 | For a nonzero low half k of byte 21, rolls up to and including floor(k² / 2) select the item in byte 22. |
| 80123E94 | A separate check uses the lower half of byte 23 for IDs below 185. Its award type remains open. |

The 294 rows include possible placeholders. The lab shows per-defeat results before later eligibility, inventory and payout checks. The next useful trace is a complete attack from command selection to final HP and message selection, including any critical-hit indicator.
