> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# First Clang experiments

## Run the first checks

On Windows, double-click **Check-English.cmd**. It verifies the English image, compiles the C code in src/leaf.c and compares each function with the original. To compare the archive layouts, double-click **Compare-Archives.cmd**. The CSV in build lists offsets, sizes, start sectors and hashes. Nothing is uploaded.

For a different disc folder, open a terminal in this directory and run the corresponding command with a folder containing the BIN files.

```powershell
python tools/check.py "D:\Discs"
python tools/archive.py "D:\Discs" --compare
python tools/verify.py "D:\Discs" --compare
```

Python 3.10+ is sufficient for verification and indexing. Compiling also needs Clang and a MIPS-enabled LLD. The original setup used Visual Studio 2022 Clang 19.1.5 and rust-lld from the stable Windows Rust toolchain. Set SMT_CLANG and SMT_LLD to full executable paths to override discovery. Clang emits LLVM bitcode and LLD generates little-endian MIPS-I code. The experimental MIPS-I warning is expected. Different tool versions can change the results. See the [later compiler experiments](SMT1-Compiler-Report.md) for Psy-Q results.

## First measured result

Six of twelve short functions match all bytes, including return delay slots. The other six behave alike on the tested cases but differ in the generated code. These twelve functions were deliberately selected for simplicity. They do not establish a completion percentage for the game. Nothing here builds a playable executable.

| Address | Working name | Original bytes | First run |
| --- | --- | ---: | --- |
| 80021CF8 | pack_slot | 40 | Tests only |
| 8002258C | select_field | 48 | Tests only |
| 80048B84 | integer_power | 48 | Tests only |
| 8004DD88 | limit_bonus | 32 | Tests only |
| 8005DCFC | read_e10 | 12 | Exact |
| 8005DD08 | set_e10 | 12 | Tests only |
| 8005DEE0 | read_170 | 12 | Exact |
| 8005DEEC | write_170 | 8 | Exact |
| 8005DEF4 | reset_508 | 12 | Exact |
| 80064150 | clear_184 | 8 | Exact |
| 80064158 | read_184 | 12 | Exact |
| 800743BC | cd_position_to_sector | 128 | Tests only |

The exact matches total 64 bytes. These are field accessors whose gameplay roles remain unknown. The checker rejects relocations in the compared code. Its small MIPS interpreter compares return values for non-void functions and the sequence of memory writes for all functions. It handles the instructions used here, branch delay slots and delayed loads. It does not simulate full hardware timing. The 71,509 deterministic cases include all 65,536 pairs of signed bytes for limit_bonus and 1,508 CD position tests. Passing tests cannot prove equivalence on every input.

## Follow the archive lookup

The boot file SLPS_031.70 starts at disc sector 24. Its 2,048-byte header maps the payload to 0x80010000. To convert a payload address to a file offset, subtract 0x80010000 and add 0x800.

| Address | Observation |
| --- | --- |
| 0x80013FDC | Startup clears memory from 0x800B73A8 to 0x80117790 exclusive. |
| 0x8001407C | Calls 0x80014098. Its first call goes to 0x80013FD4. Its next call enters 0x800140D0. |
| 0x800140D8 | Calls 0x8001421C, which calls the archive setup at 0x800198BC from 0x8001423C. |
| 0x800198D8 | Calls 0x8007306C with a stack buffer and the disc path at 0x80010388. |
| 0x800198E0 | Calls cd_position_to_sector. The store at 0x800198F8 saves the result at gp + 0x76C. |
| 0x800199D0 | One loader case uses the index at request offset 0x0E to read an offset from 0x8009E940. It adds the offset divided by 2,048 to the base sector. |
| 0x80019A14 | Subtracts the current offset from the next to calculate the read length. |

For example, packed decimal minute 00, second 06, frame 60 represents (6 x 75) + 60 - 150 = sector 360. This agrees with the DATA.BIN directory record. This is a static reconstruction, with no live trace of the CD drive.

## Comparing versions

The table has 1,228 sector-aligned offsets defining 1,227 ranges. At equal indices, 1,161 have identical contents, including 1,159 at different positions. Only 66 differ and 22 of those differ in size. All differing indices fall between 0 and 88 inclusive. The English archive has 47,104 trailing bytes outside these ranges. Their purpose is unknown. The comparison does not classify every difference as text.

The first eight blocks contain 966 aligned return-instruction patterns in total. These are hints of separately loaded code, not a function count. The next investigation should trace where the loader puts each block, identify its entry points and verify whether the blocks share memory before assigning any addresses to their functions. Keep a future language selector separate from the exact English matching target.
