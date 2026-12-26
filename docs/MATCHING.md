# SMT I PlayStation matching build

Double-click **Build-Matching.cmd** in the project folder. First [configure the disc folder](../README.md#windows-shortcuts) and install Python 3.10+ and Node.js 22+. Once you see **PASS - English v1.1 sample only**, the browser should open a local dashboard. You can close the console. The build does not push, register or upload anything.

## December 26, 2026 checkpoint

The comparison expanded from 171 exact functions in the December 22 sample to 658 exact functions. The latest build has zero unlinked functions. The archive request processor at 0x80019958 accounts for the newest 768 bytes. Its nine-entry dispatch table is checked separately and excluded from code coverage.

| Region | Exact functions | Matching bytes | Mapped bytes |
| --- | ---: | ---: | ---: |
| Main | 442 | 44,348 | 567,344 |
| OV0 | 157 | 28,340 | 53,568 |
| OV1 | 3 | 392 | 35,432 |
| OV2 | 36 | 6,824 | 29,740 |
| OV3 | 0 | 0 | 4,828 |
| OV4 | 20 | 1,776 | 50,460 |
| OV5 | 0 | 0 | 15,168 |
| OV6 | 0 | 0 | 9,232 |
| OV7 | 0 | 0 | 19,392 |
| English extension | 0 | 0 | 31,304 |
| **Total** | **658** | **81,680** | **816,468** |

The resident code and each overlay have separate address ranges for accounting. Overlays may occupy the same runtime addresses. The total includes padding, SDK code and the entire English extension as unmatched until its internal boundaries are known. The full function count remains unknown. Only English v1.1 contributes to the percentage. The Japanese disc independently confirms all 658 code ranges.

## Continue from this build

Edit the C inputs under `matching/`. The original 177-function experiment remains in `tools/compiler_probes.py`. The matching build incorporates later ranges and cross-unit references from `tools/build_matching.py` and `tools/additional_units.py`. The compiler generates 1,248 bytes of constants and dispatch tables checked against both discs.

After [building the sample](../README.md#reproduce-the-comparison), run the following with your own disc directory.

```powershell
python tools/check_sample_spans.py "D:\Discs"
python tools/test_checkpoint_658.py "D:\Discs"
```

The queue test compares the original and compiled routines against a model for 2,304 cases per disc. It checks allocation failure, temporary buffers, polling, timeout, retry, callbacks and wraparound. It simulates external services. These tests do not exercise physical hardware or gameplay.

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

The [decompilati.onl project](https://decompilati.onl/projects/shin-megami-tensei-playstation-decompilation) tracks provisional English program spans. From a clean commit, run `python tools/program_progress.py "D:\Discs"` to rebuild, audit ranges and generate a local report in `build/tracking/`. The build does not submit reports. The dashboard and sample archive use only the sampled bytes as their denominator and must stay local.
