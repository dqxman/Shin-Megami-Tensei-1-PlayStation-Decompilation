"""Compile a small set of independent C functions and check the English disc."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from verify import DEFAULT, load
from mips_elf import functions
from leaf_test import test

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
# Addresses and lengths include the instruction in the return delay slot.
ROUTINES = {
    'pack_slot': (0x80021cf8,40),
    'select_field': (0x8002258c,48),
    'integer_power': (0x80048b84,48),
    'limit_bonus': (0x8004dd88,32),
    'read_e10': (0x8005dcfc,12),
    'set_e10': (0x8005dd08,12),
    'read_170': (0x8005dee0,12),
    'write_170': (0x8005deec,8),
    'reset_508': (0x8005def4,12),
    'clear_184': (0x80064150,8),
    'read_184': (0x80064158,12),
    'cd_position_to_sector': (0x800743bc,128),
}


def tool(name, var, fallback):
    path = os.environ.get(var) or shutil.which(name) or next(iter(fallback), None)
    if not path:
        raise FileNotFoundError(f'Set {var} to the full path of {name}')
    return str(path)


def compile_code():
    vs = Path(os.environ.get('ProgramFiles','C:/Program Files')) / 'Microsoft Visual Studio'
    clang = tool('clang','SMT_CLANG',vs.glob('2022/*/VC/Tools/Llvm/x64/bin/clang.exe'))
    rust = Path.home() / '.rustup/toolchains'
    lld = tool('rust-lld','SMT_LLD',rust.glob('stable-*/lib/rustlib/*/bin/rust-lld*' + ('.exe' if os.name=='nt' else '')))
    BUILD.mkdir(exist_ok=True)
    ir, obj = BUILD / 'leaf.bc', BUILD / 'leaf.o'
    # Use Clang's front end only. Visual Studio's LLVM lacks the MIPS back end.
    subprocess.run([clang,'-cc1','-triple','mipsel-unknown-none-elf','-target-cpu','mips1',
                    '-target-abi','o32','-target-feature','+soft-float','-target-feature',
                    '+noabicalls','-O2','-ffreestanding','-emit-llvm-bc','-o',ir,ROOT/'src/leaf.c'],check=True)
    subprocess.run([lld,'-flavor','gnu','-r','-m','elf32ltsmip','-plugin-opt=mcpu=mips1',
                    ir,'-o',obj],check=True)
    return functions(obj)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',nargs='?',type=Path,default=DEFAULT)
    args = cli.parse_args()
    exe, _ = load(args.root, 'en-v1.1')
    base = struct.unpack_from('<I',exe,24)[0]
    built = compile_code()
    if built.keys() != ROUTINES.keys():
        raise ValueError(f'Unexpected or missing symbols: {built.keys() ^ ROUTINES.keys()}')
    matches = matched_bytes = checks = 0
    print('Address   Function                 Original  Built   Cases   Result')
    for name,(address,size) in ROUTINES.items():
        start = 2048 + address - base
        orig, code = exe[start:start+size], built[name]
        if orig[-8:-4] != struct.pack('<I',0x03e00008):
            raise ValueError(f'Check return boundary for {name}')
        count = test(name, orig, code)
        checks += count
        exact = code == orig
        if exact:
            matches += 1
            matched_bytes += size
        status = 'EXACT' if exact else 'Tests pass, bytes differ'
        print(f'{address:08X}  {name:24} {size:7} {len(code):6} {count:7}   {status}')
    print(f'\n{matches} exact functions ({matched_bytes} bytes) in this {len(ROUTINES)}-function sample.')
    print(f'{checks:,} test cases passed. This is not a game-wide progress estimate.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
