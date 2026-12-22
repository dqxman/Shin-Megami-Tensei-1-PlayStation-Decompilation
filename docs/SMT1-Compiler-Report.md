> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# SMT I PlayStation compiler results

The best settings in the first compiler experiment reproduced **104 of 177 distinct functions**, covering **4,180 bytes**. These include all seven previous exact matches and 97 new ones. These results come from the completed in-memory comparison and regression tests. The [expanded sample](MATCHING.md) retains all 104 matches.

## What the discs tell us

The verified Japanese and English v1.1 executables carry the same 14 aligned Ps library tags with version byte 0x47. This strongly suggests version 4.7 of the PlayStation runtime libraries. The compiler used by Atlus is still uncertain. The best tested reproduction uses the Psy-Q GCC 2.8.1 compiler from the 4.4 tools. Another candidate worth testing is GCC 2.95.

Both startup routines set the global pointer to 0x800B6C5C. The records and party pointers sit at offsets 0x644 and 0x650 from it. The resident sample from 0x80014098 up to 0x80070000 contains 1,120 GP-based address calculations, reads and writes in 94,170 aligned words. The eight overlay windows contain zero across 54,455 words. These are static instruction patterns. They support separate settings for the resident program and overlays. They cannot establish the exact original threshold.

## Results by build configuration

| Optimization | External globals G0 | External globals G8 | Common pointers G8 | Split by region |
| --- | ---: | ---: | ---: | ---: |
| O1 | 35 | 35 | 38 | 38 |
| O2 | 62 | 59 | 101 | **104** |
| O3 | 45 | 42 | 85 | 88 |

Each column tests 177 functions. The split uses G8 with selected common pointers in Main and G0 with external declarations in overlays. The two tested assembler modes, 2.77 and 2.81, gave the same totals. The reference run uses 2.81. Settings are chosen by region and held constant across functions within that region.

| Location | Compared | Exact |
| --- | ---: | ---: |
| Main | 115 | 74 |
| OV0 | 23 | 8 |
| OV1 | 3 | 0 |
| OV2 | 18 | 12 |
| OV4 | 18 | 10 |
| **Total** | **177** | **104** |

All 177 original ranges were identical between the two discs. A matching function on both discs counts once. The sample favors small routines, so the result cannot be extrapolated to whole-game completion. The experiment resolves functions individually at known addresses. A full linked build and a published whole-game progress report remain separate milestones.

## What changed

The original Clang sources are preserved. The compiler probe generator adapts selected code for C89 and tests how global variables are declared. Further C changes include local unit pointers, a six-byte skill structure, inline helpers, a signed shift before truncation, and ordinary stores in the reset helper. These choices followed inspection of the first build. The result demonstrates reproducibility for the selected functions. It cannot uniquely identify the historical compiler.

The comparison checks the entire function length and all bytes after resolving data addresses and calls. It excludes duplicate names for the same locations at 0x8004E600 and 0x8004AC7C. The five regression tests passed before the Windows disconnect. They included 71,509 paired checks for twelve helpers, a deliberate bit change in a memory copy, and checks that changing or removing linker symbols breaks the match.

## Running the checks

The project uses Python 3.10 or newer and Node.js 22 or newer. The two pinned npm archives are verified against their SHA-512 values. The setup checks build/npm and Downloads first. It fetches missing packages from npm. No game data is sent to the registry.

- Run windows/Identify-Compiler.cmd for the two discs in the configured disc folder.
- Run `python tools/compiler_id.py --compare --scan-only` for an offline scan without Node.
- Run `python tools/compiler_id.py --compare --baseline` to test the earlier C forms.
- Run `python tools/test_compiler_id.py` to repeat the five regression tests on the default discs.

The full results are generated locally in build/compiler-results.csv.

## References

- [Psy-Q toolchain history](https://psx.wiki/sdk/psy-q/)
- [GCC 2.8.1 WebAssembly port](https://www.npmjs.com/package/psyq-wasm/v/1.0.0)
- [ASPSX compatibility layer](https://www.npmjs.com/package/psyq-asm/v/0.2.0)
- [Assembler differences](https://github.com/mkst/maspsx)
