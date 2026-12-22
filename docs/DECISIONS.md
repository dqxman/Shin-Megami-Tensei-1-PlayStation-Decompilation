> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# Enemy AI and Talk • Shin Megami Tensei I for PlayStation

## Try the examples

Open the separate **SMT1-Enemy-AI-and-Talk.html** in a browser. It works offline. The earlier Combat lab, Battle explorer and Function map are also in this file. The examples use English v1.1.

1. **Change one decision.** Start at enemy ID 113 and roll 224. With the group at full HP, you see a basic attack. Check Injured ally. The same roll now keeps spell 42. Check Spell blocked and it switches back to an attack.
2. **Try a shared counter.** Select ID 247 and leave the roll at 224. Change the counter from 0 to 1. The command changes from skill 117 to a basic attack. A roll below 192 selects a basic attack before that counter matters.
3. **Test a payment.** Reset the examples. A category roll of 40 and a second roll of 3 give a request for 113 money. Turning on flag 234 doubles it to 226. With enough money, payment raises the selected score by two, up to 31. The checkbox only models this step.
4. **Compare dialogue checks.** In mode 0, set both scores to 8. Check A jumps for one of four rolls. Check B jumps for three of four. The two checks belong to separate script instructions. These probabilities do not measure your chance to recruit a demon.

The numeric IDs are decimal. Names and specific dialogue lines remain unverified. Some records may be unused or reachable only in special encounters. The cards use independent inputs, so changing a payment does not automatically update either dialogue slider.

## Rebuild and verify

Double-click **windows/Explore-Decisions.cmd** to rebuild the page from your English disc. Double-click **windows/Test-Decisions.cmd** to compile the C and compare it with the original. Python 3.10 or later is required. The C tests additionally need Clang and a MIPS-enabled LLD as described in FIRST-MATCHES.md. The experimental MIPS-I warning is expected.

For other disc locations, open PowerShell in the repository root and substitute your folder below. The comparison option also requires the Japanese reference disc.

```powershell
python tools/decisions_map.py "D:\Discs" --compare
python tools/test_decisions.py "D:\Discs"
node tools/test_decisions_panel.js
```

The last command is an optional Node.js check of the examples after building the page. It runs the new panel script with lightweight substitutes for browser controls. It checks default results, score boundaries and 4,116 combinations of records, transaction types and rolls. It does not test visual layout. The older launchers remain available for each earlier milestone. Generated files go into build. Keep disc images and generated data private.

## How the enemy picks an action

The turn handler calls 8011D5D8 at 8011A59C, immediately before constructing the action queue. The overlay checks slots 16 through 23 in order. A vacant slot or any status bit in hexadecimal mask F078 skips selection and consumes no draw.

Enemy record byte 17 selects one of 25 rows at 800A98A0. 8004AADC checks columns from left to right using a single random byte, skipping zero entries. The first nonzero threshold at least equal to the draw wins. Column zero means command 10. Other columns consult record bytes 18, 19 and 20. These are candidate skills. A stored skill byte alone can be stale, so inspect the final command too.

| ID 113 roll | Initial selection | Final command with all allies at full HP |
| --- | --- | --- |
| 0–159 | Basic attack | 10 |
| 160–223 | Skill 28 | 7 if permitted |
| 224–255 | Skill 42 | 10 when nobody qualifies for healing |

With an injured ally and no spell block, 32 of 256 draws keep skill 42. ID 113 has a third skill byte, but its action row already reaches 255 at the second skill. It never selects that last column through this routine.

- Skill IDs 0–63 use command 7. Condition mask 0004 can force a basic attack. IDs 64–105 and 115–117 use command 11. The remaining IDs fall back to 10.
- Target type 80 hex searches for an ally below maximum HP. Type 82 hex looks for a nonzero condition. Both scan slots 16–23 in order, skipping absent entries and conditions masked by C000. They pick the first eligible ally, including the actor. A failed search falls back to command 10.
- Skill 117 has a shared counter at 801251D0. With flag 248 clear, only the first of every three qualifying selections keeps the special command when starting at zero. Multiple enemies can advance the same counter in a round. Flag 248 bypasses that rule. The explorer holds the chosen starting counter fixed for each hypothetical roll.

## How Talk works

The battle overlay calls 8005685C and 80056914 to start and update the interaction. The main program loads resources, advances a script, and eventually returns a result to the overlay. The following script operations have been reconstructed individually. A script chooses which ones to run.

| Code address | What the operation checks or changes |
| --- | --- |
| 80056ACC | Look up a resource by the high part of record byte 25. The ordinary range uses resources 38–43. The special profile FF needs separate study. |
| 80056B28 | An ID of 256 or above or a class below 11 writes a branch destination. Lower protagonist level or incompatible alignment can also add 50 hex to profiles below 50 hex. |
| 8004E71C | Alignment bands change at 7000 and 9000 hex. Only the two opposing outer bands fail compatibility. |
| 80056C38 | Search active roster slots 4–15 for the same ID. A match requests an alignment adjustment of −25 for slots 0 and 1 and selects a branch. Flag 251 can prevent the adjustment. |
| 80057100 | Check party slot 1, group capacity or the last living enemy, depending on the script argument. |
| 800575E4 | Pick a request from the class table. One-use flag 234 doubles currency requests. |
| 80057BF4 | Successful money or MAG payments increase the selected score by two. Items 178 and 180 give three and five points. Items 228–239 use a separate points table. Failure branches without charging. |
| 800573D0 | Select a gift. An item at count 99 can turn into money or MAG instead. |
| 80056A3C | Store the outcome. Flag 233 forces incoming result 1 or 2 to result 2 and clears itself. Result 1 lowers A by two, result 2 lowers B by two. |
| 8012372C | The earlier combat work covers how the battle handles the stored outcome. |

The first phase test in 80056C38 masks the upper nibble of a helper result already restricted to 0–15. The observed instructions cannot pass that comparison. No full-moon rule is inferred from it.

**Score checks** use the group index at workspace offset 9E hex. A occupies offsets A4 and A6, B occupies A8 and AA. The selector at 9C determines which score a successful payment changes. Both clamp to 0–31. The game uses separate random draws for the two instructions.

| Script mode | A jumps below a threshold in | B jumps at or below a threshold in |
| --- | --- | --- |
| 0 | 6–9 | 7–10 |
| 1 | 10–13 | 13–16 |
| 2 | 14–21 | 16–23 |

The score names are provisional. Mapping actual dialogue choices to these branches and verifying when the game adds a recruited demon to the roster are still open.

## Verification scope

The source is in src/decisions.c. tools/decisions_index.py lists the 34 functions and their exclusive end addresses, omitting the 80000000 hex base. linker/decisions.ld places the new functions at test addresses. tools/test_decisions.py compares original and rebuilt execution using tools/battle_cpu.py. It checks meaningful returns, final bytes at written non-stack addresses, external call records and the stream of random draws. Certain helpers execute the original instructions on both sides. Random draws are supplied by the test and the additional inventory count helper at 80064570 returns zero.

23,754 paired cases passed. They include all 256 inputs for each of 25 action tables, boundary checks across 294 records, both score comparisons in all tested groups and modes, and currency and item exchanges. The English and Japanese discs have identical bytes in the 34 original code spans and seven reviewed table regions. No full dialogue scripts or language assets were compared here.

Together with the previous 79 functions this makes 113 C reconstructions and 159,799 test comparisons. The original six exact byte matches still total 64 bytes. These counts cannot be converted into a game-wide completion percentage. No playable build or whole-game progress submission is included.
