# Shin Megami Tensei I • PlayStation decompilation

[Project on decompilati.onl](https://decompilati.onl/projects/shin-megami-tensei-playstation-decompilation) · [Matching notes](docs/MATCHING.md) · [Contributing](CONTRIBUTING.md)

This project reconstructs the PlayStation release of *Shin Megami Tensei* in C. The matching target is **English v1.1**. We use the Japanese release to cross-check the original code.

The long-term goal is a playable PC rebuild. Ideas for later include language selection, a choice of the SNES, GBA or PlayStation soundtrack, and Visionary Items and cutscenes. The current tools compare individual functions. They cannot build a playable game yet.

## Matching progress

**171 of 184 sampled functions** match byte for byte as of December 22, 2026. The sample favors short functions. Whole-game coverage is still unknown.

| English v1.1 sample | Exact functions | Bytes in exact functions |
| --- | ---: | ---: |
| Resident program | 103 / 116 | 4,828 / 7,020 |
| Four overlays combined | 68 / 68 | 4,220 / 4,220 |
| **Total** | **171 / 184** | **9,048 / 11,240** |

All 13 remaining differences in this sample are in the resident program. See [the open functions and comparison method](docs/MATCHING.md). The project keeps sample reports local until we can measure progress against a verified inventory of the game code.

## Reproduce the comparison

Use Python 3.10+ and Node.js 22+. The full comparison requires your own English v1.1 and Japanese reference BIN images. Keep them in a separate folder. The checker verifies their SHA-256 hashes against [targets.json](targets.json) before reading game files.

From the repository root, replace `D:\Discs` with your folder and run

```powershell
python tools/verify.py "D:\Discs" --compare
python tools/build_matching.py "D:\Discs" --no-open
python tools/test_matching_build.py "D:\Discs"
```

The first build checks for two pinned compiler packages in `build/npm/` and your Downloads folder. It fetches any missing archives from npm and verifies their SHA-512 hashes. Set `SMT_NODE` to the Node.js executable if discovery fails.

Open the dashboard at the path printed by the build. The last successful build directory is recorded in `build/last-matching.txt`. The final check audits the comparison objects against both discs. Native objdiff verification is optional.

### Windows shortcuts

To use the launchers, put the path to your disc folder on one line in a local file named `.disc-dir` in the repository root, without quotes. You can also set `SMT_DISC_DIR`. An explicit command argument takes priority, followed by the environment variable, the local file and finally `orig/`.

Double-click **Build-Matching.cmd** to build and open the dashboard. The other root launchers reproduce the [initial Clang checks](docs/FIRST-MATCHES.md) and compare archive layouts. Additional launchers are under [windows/](windows/).

## Working on the project

| Location | Purpose |
| --- | --- |
| [matching/](matching/) | C inputs for the current matching build and a record of earlier results |
| [tools/](tools/) | Disc verification, compilation, analysis, reports and tests |
| [src/](src/) and [linker/](linker/) | Earlier C experiments, behavior tests and address definitions |
| [docs/](docs/) | Matching history, compiler experiments and subsystem notes |

Keep disc images, extracted data, compiler packages and the entire `build/` directory private. Generated comparison objects contain game code. No command above publishes a report.

AI tools assisted with the reconstruction, tests and documentation. Match counts come from byte comparisons against verified disc images. Behavioral tests are reported separately.
