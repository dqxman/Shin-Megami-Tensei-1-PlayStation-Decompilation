> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# SMT I for PlayStation | Fusion lab

Open **SMT1-Fusion-Lab.html** in a browser. The generated page includes the compendium, combat and AI tools, encounter explorer and function map. All calculations run locally. The names in English are search labels and may differ from the patch. The Japanese labels come from the resident name table.

## Try these previews

| Inputs | Settings | Result | What to watch |
|---|---|---|---|
| Pixie + Angel | Default | Ame-no-Uzume, Lv 16 | The levels 2 and 14 give a threshold of 10. The Goddess list ends at level 16. |
| Pixie + Jack Frost | Default | Aeros | The Fairy pairing selects an element directly. |
| Pixie + Salamander | Default | Oberon | A shift of +1 moves beyond the last Fairy and wraps to the first. |
| Rangda + Barong | Default | Shiva | A fixed recipe overrides the ordinary race matrix. |
| Cherub + Throne + Dominion | Flag 197 on | Uriel | Open Story flags and switch off 197. The result changes to No fusion. |
| Pascal + Pixie | Default | Cerberus | The special check for Pascal precedes the ingredient restrictions. |
| Pascal + Cerberus | Default | Slime | The result would duplicate an ingredient. |

Choose **Find a pair** by changing the desired result below the calculator. Select a recipe to try it. The lookup checks both orders, merges identical outcomes and sorts by the higher ingredient level. The selected roll applies to all pairs. Set a different roll to explore other outcomes.

## Scope

The page follows the preview routine. It does not simulate party ownership, menu eligibility, level restrictions, accidents, skill inheritance, or the final addition to your party. Inputs consist of distinct IDs 0–254 plus 308 (Pascal). Some are hypothetical. ID 255 signals no result. Seven event bits are editable and default to off. Their story triggers remain unverified. The Uriel example switches on 197. No save data is loaded.

The first random draw is a byte selected with the slider. A race 23 or 24 roll uses its low five bits. One three-way branch requests another draw if the first candidate is out of range. Subsequent draws use 113 for reproducibility in both the simulator and the test harness. The real game can draw a different value.

## Build from source

Double-click **windows/Explore-Fusion.cmd** to build and open the page using the configured disc folder. **windows/Test-Fusion.cmd** runs the full C checks, which can take several minutes. Python 3.10+ is required for the generator. The C checks also require Clang and MIPS LLD as described in FIRST-MATCHES.md. The optional interface tests use Node.js 18+.

For a different disc folder, open PowerShell in the repository root. Substitute your folder in the commands below. Omit --compare when only English v1.1 is available.

```powershell
python tools/fusion.py "D:\MyDiscs" --compare
python tools/test_fusion.py "D:\MyDiscs"
node tools/test_fusion_panel.js --sweep
```

For a short test use --quick on both test commands. The original game and generated data are excluded from the source archive.

## Where to look

OV2 is the fusion overlay. It starts at DATA.BIN offset 0x18000 and loads at 0x80117790. Other overlays reuse these addresses. Filter the function map to OV2 to disambiguate them.

| Address | Role |
|---|---|
| 8011AD44 | Writes three ingredient slots, the result type at +12, the race at +14 and the result ID at +16. Returns alignment and type packed into one byte. |
| 8011CE7C | Two-way preview. The ordinary branch indexes a 25 by 25 race matrix, then uses the integer mean level plus two. |
| 8011D128 / 8011D25C / 8011D4BC | Random race-list search, dark combinations and shared family search. |
| 8011D68C | Three-way preview. Dispatches by element count after the special checks. |
| 8011D8A8 | Ordinary triple. Sort by level, break ties by descending race ID and use group tables or chained pairs. |
| 8011E61C / 8011E79C | Ingredient and result restrictions. |
| 8011E8F0 | Scan backwards through a race until a level qualifies. The capped variant returns the first member on overflow. |
| 8011EAC8 | Fixed recipes, with ingredient order ignored. |
| 8011EE14 / 8011EED8 | Decode a rank change and wrap once at a race boundary. |
| 8011EFE0 | Seven pointers for race, element and three-way tables. |

## Verification

The English v1.1 and Japanese originals matched for all 36 reviewed OV2 ranges, nine shared routines and the decoded table inputs. The test harness runs the original instructions and the relocated C build in the existing MIPS interpreter. It compares returned values for non-void functions, writes outside the stack and random draws. The browser evaluator is checked independently against the captured result IDs, packed codes and draw counts.

- 36,622 preview cases plus 35 direct helper checks passed. This includes all 32,640 unordered pairs in ascending ID order with flags off and roll zero. Other cases exercise selected reversals, flags, rolls and triples.
- A separate JavaScript sweep checked that 2,763,520 ascending triples returned IDs in range with flags on and roll 42. It did not compare all triples with original instructions.
- Scripted interface tests use simulated page elements. They exercise the presets, lookup, flag toggles, links and duplicate handling. Visual layout was not browser-tested.
- Cumulative project totals reach 176 reconstructed functions, 210,164 paired checks and 241 map labels. None of the 36 new relocated sections matched byte for byte. Six previous exact matches still cover 64 bytes. These figures do not establish a game-wide completion percentage.

This package contains analysis tools and source code. It does not include a playable build, saved game, disc image or whole-game progress report.
