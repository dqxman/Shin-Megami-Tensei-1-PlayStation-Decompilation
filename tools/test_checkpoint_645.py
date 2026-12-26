"""Compare controller bit queries and the enable byte on both discs and linked C."""
from pathlib import Path
from struct import iter_unpack, pack_into
import sys

from additional_units import CHECKPOINT_645
from battle_cpu import BASE
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_640 import PadMachine, PORTS

READERS = {'button_held': 2, 'button_pressed': 6, 'button_repeat': 4}
SET = 'set_controller_enabled'


class ButtonMachine(PadMachine):
    def get(self, address, n=4):
        if self.trace is not None:
            self.trace.append(('read', address, n))
        return super().get(address, n)

    def external(self, pc, r):
        raise ValueError(f'Unexpected call to {pc:08x}')


def check(root, version, directory):
    exe, data = load(root, version)
    pair = [ButtonMachine(exe, data, None, [], []) for _ in range(2)]
    built = functions(directory / 'objects/base/sample/Main/controller_buttons.o')
    ranges = CHECKPOINT_645['controller_buttons'][1]
    require(set(built) == set(ranges) == set(READERS) | {SET}, 'Button symbols')
    for name, (start, end, region) in ranges.items():
        original = exe[2048+start-0x80010000:2048+end-0x80010000]
        require(region is None and original == built[name], name)
        for cpu, code in zip(pair, (original, built[name])):
            cpu.entries[name] = start
            for i, (op,) in enumerate(iter_unpack('<I', code)):
                cpu.code[start+4*i] = op

    # Surround both records with guards. Change only the field under test.
    window = slice(PORTS-BASE-4, PORTS-BASE+28)
    initial = bytes((37*i+11) & 255 for i in range(32))
    count = 0
    masks = [0, 65535, 0x5555, 0xaaaa]
    for bit in range(16):
        masks.extend((1 << bit, 65535 ^ (1 << bit)))
    for port in range(2):
        for name, offset in READERS.items():
            addr = PORTS + 12*port + offset
            for mask in masks:
                before = bytearray(initial)
                pack_into('<H', before, 4+12*port+offset, mask)
                for bit in range(16):
                    want = int(bool(mask & (1 << bit)))
                    for cpu in pair:
                        cpu.m[window] = before
                        cpu.trace = []
                        result = cpu.run(name, port, bit)
                        require(result == (want, (), {}), f'{name} {port} {bit} {mask:04x}')
                        require(cpu.trace == [('read', addr, 2)] and cpu.m[window] == before,
                                f'Unexpected access in {name}')
                    count += 1
        addr = PORTS + 12*port + 10
        for value in [*range(256), -1, -256, 256, 0x12345678]:
            expected = bytearray(initial)
            expected[4+12*port+10] = value & 255
            for cpu in pair:
                cpu.m[window] = initial
                cpu.trace = []
                _, calls, changes = cpu.run(SET, port, value)
                require(not calls and changes == {addr: value & 255}, 'Enable byte')
                require(cpu.trace == [(addr, 1, value & 255)] and cpu.m[window] == expected,
                        f'Unexpected write for port {port}, value {value}')
            count += 1
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired calls, 4 controller entries')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
