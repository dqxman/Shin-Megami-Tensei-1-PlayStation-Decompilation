# Shin Megami Tensei I • PlayStation decompilation

[Project on decompilati.onl](https://decompilati.onl/projects/shin-megami-tensei-playstation-decompilation) · [Matching notes](docs/MATCHING.md) · [Contributing](CONTRIBUTING.md)

This project reconstructs the PlayStation release of *Shin Megami Tensei* in C. The matching target is **English v1.1**. We use the Japanese release to cross-check the original code.

The long-term goal is a playable PC rebuild. Ideas for later include language selection, a choice of the SNES, GBA or PlayStation soundtrack, and Visionary Items and cutscenes. The current tools compare individual functions. They cannot build a playable game yet.

## Matching progress

**10.004066% provisional code coverage** as of December 26, 2026. The English v1.1 build matches 81,680 of 816,468 mapped program bytes. All 658 sampled functions match byte for byte on both discs. The full function count is unknown.

| Region | Exact functions | Matching bytes | Mapped bytes |
| --- | ---: | ---: | ---: |
| Resident program | 442 | 44,348 | 567,344 |
| Eight overlays combined | 216 | 37,332 | 217,820 |
| English extension | 0 | 0 | 31,304 |
| **Total** | **658** | **81,680** | **816,468** |

The archive request processor added 768 matching bytes and took the project over 10%. Other additions include controller polling, TIM image uploads and run-length decompression. See [the matching notes](docs/MATCHING.md) for the regional breakdown and verification steps.

Coverage counts only exact, non-overlapping code ranges. The provisional denominator includes SDK code, padding and the entire English extension. The Japanese comparison adds no extra credit. The percentage measures mapped bytes. A playable PC build remains a separate goal.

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

To audit provisional coverage after the build, run `python tools/check_sample_spans.py "D:\Discs"`. The comparison dashboard covers the selected functions only. Keep its sample reports local.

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
