> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# Character progression

Open **SMT1-Progression-Lab.html** in your browser. It works offline and includes the shop, inventory and earlier labs. It uses a practice character. Your discs and saves stay untouched.

## Start with a Goblin

The opening example starts at level 1 with zero EXP and five in each stat. A level 6 Goblin has reward code 1. Its base award is 6 × 4 = 24. The five-level difference doubles that to 48. You pass the level 2 and 3 thresholds at 10 and 40, earning two points. You need 52 more EXP to reach level 4.

Select **Learn a spell** to try this as the heroine. Put both points into Magic. Her effective Intelligence remains 5 and her Magic becomes 7. At level 3 the learning score is 6 + 3 + 7 = 16, enough for two spells. Mapper joins Diarama. Undo one point to see the difference. The display previews availability. The original result message compares spell counts before manual allocation, so its timing may differ.

**Use Inventory character** imports the current equipment, base stats, level and formation row. Inventory stores a level without EXP, so the example starts at the minimum for that level. By default the entered reward reaches the next level exactly. Finish spending the points and choose **Apply to Inventory** to update the practice profile. This leaves the equipment and shop balance alone. **Keep result for next battle** carries stats and EXP forward inside the planner and immediately previews another battle. A new import resets EXP to the inventory level minimum.

The built-in examples are editable scenarios. They start with the six default fives from unit initialization, before any character creation choices. Changing the starting EXP or level does not guess previous choices. The two ally spell rows correspond to human slots 2 and 3. For either hypothetical Inventory ally, choose one of those slots before importing. The default is slot 2. The lab skips the empty enemy record 255. The remaining 293 entries include special records that may not occur in ordinary encounters.

## Findings

| Location | Observed behavior |
| --- | --- |
| 800ACA78, 8004BB3C, 8004BB80 | EXP table, level lookup and reverse lookup. For levels 1–99 the minimum equals 5 × (level cubed minus level) divided by 3. The game reads a table. Level 99 starts at 1,617,000. An additional table value of 1,666,500 does not unlock level 100. |
| 80123984 in OV0 | On an enemy defeat, each human index 0–3 in the six formation entries gets a separate award in the battle workspace at +0x68 + 4 × index. The amount depends on that human's level. The game also collects money and MAG and updates the defeat counter for record IDs below 255. |
| 80123EF0, 80123DE0 | The base starts at enemy level × 4. Codes 0–7 multiply directly. Higher codes divide the base by eight, round down, then multiply by code minus seven. For each complete four levels that the enemy is stronger, double the result up to five times. If the human is at least four levels higher, divide by the number of complete four-level gaps, rounding down. The first such gap divides by one. Minimum award is one. |
| 8011AE28 inside 8011A7F8 | Result state 9 requires the 0x4000 marker at unit +12, occupancy and neither 0xC000 status bit at +14. It caps total EXP at 9,999,999. The difference between old and new EXP-derived levels supplies the point budget. Multiple defeats before settlement use the pre-battle level. |
| 80043850, 800438E0, 80043C60 | The menu snapshots six base stats and allows changes up to 40. Undo is limited to increases in this allocation round. Each input refreshes current HP and MP to their maxima. Confirmation opens when no points remain or all six stats are at 40. |
| 8004DF34, 8004E000, 800ACC54 | Spell count is the whole part of (2 × level + effective Magic + half effective Intelligence rounded up) divided by eight. Caps for human slots 0 through 3 are 0, 20, 12 and 11. A separate routine writes that many spell IDs and an FF terminator. |

## Verification and scope

All 29 reconstructed routines, the EXP values, reward inputs and spell lists agree on the English v1.1 and Japanese discs. Two supporting message calls at 8011AC40 and 8011B090 use different text pointers. The comparison checks the four specific instruction differences. The surrounding results dispatcher has not been fully reconstructed.

Each disc passed the same 19,103 paired comparisons plus 120 additional executions of the original results dispatcher in state 9. The paired checks compare compiled C with PlayStation instructions, including relevant memory writes and calls. The tests intercept input, drawing, sound, text and unrelated side effects such as treasure handling. They do not run a full game session. No new routine matched byte for byte. The cumulative working count is 281 reconstructed routines, seven byte-identical sections covering 76 bytes, 345 function labels and 252,115 paired checks counting the shared cases once. One reward function already had a map label.

The browser comparison uses outputs from the original instructions for 99 thresholds, 7,920 spell counts, 5,880 individual reward values, 1,008 allocation inputs and 120 settlement cases. English names are the project's working labels. The planner models one human at a time. Encounter scripting, party management, rendering and precise spell notification timing remain separate work.

## Rebuild from source

Use Python 3.10+ and your own game files. **windows/Explore-Growth.cmd** builds and opens the lab using the configured disc folder. **windows/Test-Growth.cmd** needs the Clang and LLD tools described in **FIRST-MATCHES.md**. For another disc folder run these commands from the repository root. Omit --compare when only the English input is present.

~~~powershell
python tools/growth.py "D:\Discs" --compare
python tools/test_growth.py "D:\Discs"
node tools/test_growth_panel.js
~~~

The optional Node 18+ test uses both Python outputs. To repeat the paired tests on the Japanese input with the configured folder, run the following.

~~~powershell
python -c "from test_growth import verify,load,DEFAULT; verify(*load(DEFAULT,'jp'))"
~~~

The repository includes the source and tests. It excludes game binaries, generated HTML, the generated CSV and test build products.
