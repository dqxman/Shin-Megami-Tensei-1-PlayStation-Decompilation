# SMT I PlayStation matching build

Double-click **Build-Matching.cmd** in the project folder. First [configure the disc folder](../README.md#windows-shortcuts) and install Python 3.10+ and Node.js 22+. Once you see **PASS - English v1.1 sample only**, the browser should open a local dashboard. You can close the console. The build does not push, register or upload anything.

## December 22, 2026 checkpoint

| English v1.1 sample | Exact functions | Bytes in exact functions |
| --- | ---: | ---: |
| Previous build, reproduced before changes | 104 / 177 | 4,180 / 11,068 |
| Same ranges with revised C | 164 / 177 | 8,876 / 11,068 |
| Seven additional routines | 7 / 7 | 172 / 172 |
| Expanded sample | 171 / 184 (92.93%) | 9,048 / 11,240 (80.50%) |

All 104 previous matches survived. The dashboard can filter the 60 new matches on the original sample separately from the seven newly mapped routines. The sample favors short functions and gives no whole-game percentage. Japanese disc ranges serve as a cross-check and contribute no additional matches.

| Region | Exact functions | Bytes in exact functions |
| --- | ---: | ---: |
| Resident program | 103 / 116 | 4,828 / 7,020 |
| OV0 | 29 / 29 | 1,356 / 1,356 |
| OV1 | 3 / 3 | 392 / 392 |
| OV2 | 18 / 18 | 1,112 / 1,112 |
| OV4 | 18 / 18 | 1,360 / 1,360 |

## Continue from this build

Edit the C sources under `matching/`. These started from the previous C89 probes. The matching build uses those files directly and applies the resident pointer layout before compilation. Keep the original `src/` routines for the earlier Clang behavior checks and compiler experiment. The historical `windows/Identify-Compiler.cmd` still targets 177 functions. The original range map comes from `tools/compiler_probes.py`. Additional ranges and cross-unit references live in `tools/build_matching.py`. The file `matching/previous.csv` records earlier identities and results for regression checks only.

OV0 now includes the channel and profile accessors at 0x8012463C through 0x8012468B and score setters at 0x801246B4 and 0x80124700. The score adjustment routines call those setters after clamping to 0–31. The resident party effects reader at 0x8004C69C supplies the suppression check. Other gains include CD sector conversion, all three sampled equipment eligibility routines, the sampled combat turn queue, and the fusion recipe scan.

The remaining 13 functions are all resident. Start with `area_parameter` at 0x8003A804 next to the matching `area_type`. Its final address calculation uses a different register. The gear accessors need a review of switch dispatch and jump-table relocations. Other open functions are `select_field`, `relative_turn`, `choose_column`, `skill_at`, `derive_stats`, `swap_slot`, `buy_value`, `sell_value`, `item_field` and `reset_unit`.

Run these commands from the repository root with Python 3.10+ and Node.js 22+. Both discs must be available. The first run uses the two pinned npm archives from build/npm or Downloads, fetching them if needed. Both archives are hash-checked.

```powershell
python tools/build_matching.py --no-open
python tools/test_matching_build.py
```

The second command reads the last successful build, parses each side's ELF symbols, compares the target bytes to both discs, and checks the exact results and progress archive. The 71,509 behavior cases cover twelve helpers only.

## Local files

Each run creates a separate directory under `build/matching-*`. The path of the last successful run is in `build/last-matching.txt`. Keep the whole build directory private. The two progress files describe only the local sample.

| File or directory | Purpose |
| --- | --- |
| index.html | Searchable local report. Select **Same size, different bytes** to find candidates for another matching pass. |
| objdiff.json | Open this generated project in objdiff to compare symbols. The launcher rebuilds the objects. |
| objects/target and objects/base | Original and recompiled MIPS ELF comparison objects. These contain game code. Never publish either directory. |
| src | C inputs from matching/ with the regional layout applied. Paths in the report are relative to this generated project. |
| progress/reports.json | Local sample manifest for SLPS_031.70-en-v1.1-sample. |
| progress/report.json | Strict objdiff v2 format report, without code or disc images. |
| sample-progress.zip | Local copy containing only the two progress files. |
| native.json | Independent report when objdiff-cli is available. |

## How the comparison works

The builder uses Psy-Q GCC 2.8.1 with O2 and ASPSX 2.81. Main uses G8 and common pointers. Overlays use G0 with external globals. The existing linker resolves each function at its known address. The script checks the entire original range against the built bytes, including length. A different byte gives no partial credit. Overlapping ranges in one region, missing functions, invalid inputs and unresolved references stop the build.

Each comparison object concatenates functions for a single region and subsystem, in address order. Symbols use section offsets. The report keeps the original virtual addresses separately. Comparison objects contain already resolved instructions, so they are for inspecting code differences. They cannot be linked into a playable game. All units stay incomplete until a real linked build exists.

## Optional checks

From the project folder in PowerShell, use `python tools/build_matching.py` to run without the batch launcher. A different disc directory can be passed as the first argument. For a separate native check, install [objdiff-cli](https://github.com/encounter/objdiff/releases) on PATH or pass the path to a trusted executable.

```powershell
python tools/build_matching.py --objdiff "C:\path\to\objdiff-cli-windows-x86_64.exe"
```

The script runs `objdiff-cli report generate -o native.json` in the generated project and checks every symbol, size, exact status and the aggregate counts. If objdiff disagrees, inspect the two reports before using either one. The standard build can operate without objdiff-cli. The strict report comes from direct byte comparisons. A 0 fuzzy score means the function differs, even if a native similarity estimate would be close to 100.

## Public tracking

The [decompilati.onl project](https://decompilati.onl/projects/shin-megami-tensei-playstation-decompilation) is the public tracking page. The local report covers a selected sample. Before publishing progress, inventory the English executable and overlays, verify which ranges are code, and establish a reproducible total. The build does not submit reports.
