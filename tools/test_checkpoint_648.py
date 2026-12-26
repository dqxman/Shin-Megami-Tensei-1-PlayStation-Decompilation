"""Exhaust both 16-bit input masks and check the per-port packet pointers."""
from pathlib import Path
from struct import iter_unpack, pack_into
import sys

from additional_units import CHECKPOINT_648
from battle_cpu import BASE
from build_matching import require
from compiler_id import DEFAULT, OUT, load
from mips_elf import functions
from test_checkpoint_640 import PACKETS, PORTS
from test_checkpoint_645 import ButtonMachine

MASKS = {'pressed_buttons': 6, 'repeat_buttons': 4}
PACKET = 'controller_packet'


def check(root, version, directory):
    exe, data = load(root, version)
    pair = [ButtonMachine(exe, data, None, [], []) for _ in range(2)]
    built = functions(directory / 'objects/base/sample/Main/controller_masks.o')
    ranges = CHECKPOINT_648['controller_masks'][1]
    require(set(built) == set(ranges) == set(MASKS) | {PACKET}, 'Controller mask symbols')
    for name, (start, end, region) in ranges.items():
        original = exe[2048+start-0x80010000:2048+end-0x80010000]
        require(region is None and original == built[name], name)
        for cpu, code in zip(pair, (original, built[name])):
            cpu.entries[name] = start
            for i, (op,) in enumerate(iter_unpack('<I', code)):
                cpu.code[start+4*i] = op

    count = 0
    for port in range(2):
        for value in range(65536):
            # Each mask independently traverses every value, including bit 15.
            # Complementary values distinguish the two fields on every call.
            for cpu in pair:
                pack_into('<HH', cpu.m, PORTS-BASE+12*port+4, value ^ 65535, value)
            for name, offset in MASKS.items():
                want = value if name == 'pressed_buttons' else value ^ 65535
                read = ('read', PORTS+12*port+offset, 2)
                for cpu in pair:
                    cpu.trace = []
                    result = cpu.run(name, port)
                    require(result == (want, (), {}) and cpu.trace == [read],
                            f'{name} port {port} mask {want:04x}')
                count += 1

        # The packet address is independent of status, type and button data.
        for seed in range(256):
            contents = bytes((seed + i) & 255 for i in range(68))
            for cpu in pair:
                cpu.m[PACKETS-BASE:PACKETS-BASE+68] = contents
                cpu.trace = []
                result = cpu.run(PACKET, port)
                require(result == (PACKETS+34*port, (), {}) and not cpu.trace,
                        f'Packet address port {port} seed {seed}')
            count += 1
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired calls, 3 controller entries')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
