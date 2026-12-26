"""Exercise both controller records, initialization and the SDK call boundary."""
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_640
from battle_cpu import BASE, STACK, Machine
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code

PORTS, PACKETS, COMMAND = 0x800B97F8, 0x800B97A8, 0x800B73C4
SDK = {0x80096A6C: 2, 0x8009684C: 3, 0x8009695C: 0}
ONE, BOTH, INIT = 'reset_controller', 'reset_controllers', 'init_controllers'


class PadMachine(Machine):
    trace = None

    def put(self, a, x, n=4):
        if self.trace is not None and not STACK-1024 <= a < STACK:
            self.trace.append((a, n, x & ((1 << (8*n))-1)))
        super().put(a, x, n)

    def external(self, pc, r):
        require(pc in SDK, f'Unexpected SDK call {pc:08x}')
        self.trace.append(('sdk', pc, *r[4:4+SDK[pc]]))
        return self.reply


def expected(name, port):
    events = []
    if name == INIT:
        for a, size in [(PACKETS, 68), (COMMAND, 2)]:
            events.extend((a+i, 1, 0) for i in range(size))
        events.extend([('sdk', 0x80096A6C, PACKETS, PACKETS+34),
                       ('sdk', 0x8009684C, 0, COMMAND, 2),
                       ('sdk', 0x8009684C, 16, COMMAND, 2),
                       ('sdk', 0x8009695C)])
    for i in ([port] if name == ONE else [0, 1]):
        a = PORTS + 12*i
        events.extend([(a, 2, 65535), (a+2, 2, 0), (a+4, 2, 0), (a+6, 2, 0),
                       (a+8, 1, 0), (a+9, 1, 0)])
        if name != ONE:
            events.append((a+10, 1, 1))
    return events


def check(root, version, directory):
    exe, data = load(root, version)
    pair = [PadMachine(exe, data, None, [], []) for _ in range(2)]
    built = functions(directory / 'objects/base/sample/Main/controllers.o')
    ranges = CHECKPOINT_640['controllers'][1]
    require(set(built) == set(ranges) == {ONE, BOTH, INIT}, 'Controller symbols')
    for name, (start, end, region) in ranges.items():
        original = exe[2048+start-0x80010000:2048+end-0x80010000]
        require(region is None and built[name] == original, name)
        for cpu, code in zip(pair, (original, built[name])):
            cpu.entries[name] = start
            for i, (op,) in enumerate(iter_unpack('<I', code)):
                cpu.code[start+4*i] = op
    for cpu in pair:
        # Execute the existing byte clear on both sides, outside the sample.
        for pc in range(0x8009C6BC, 0x8009C6EC, 4):
            cpu.code[pc] = cpu.get(pc)
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {a: n for n, a in cpu.entries.items()}
        cpu.code.symbols[0x8009C6BC] = 'clear'

    count = 0
    for seed in range(256):
        for name, port in [(ONE, 0), (ONE, 1), (BOTH, None), (INIT, None)]:
            calls = {ONE: [ONE], BOTH: [BOTH, ONE, ONE],
                     INIT: [INIT, 'clear', 'clear', BOTH, ONE, ONE]}[name]
            events = expected(name, port)
            results = []
            for cpu in pair:
                cpu.trace = []
                cpu.code.calls = []
                cpu.reply = (0, 1, -1, 0x87654321)[seed % 4]
                # Vary every byte over the full unsigned domain. Include guards,
                # both enable flags, the unused byte and the neighboring port.
                for a, n in [(COMMAND-4, 10), (PACKETS-4, 112)]:
                    cpu.m[a-BASE:a-BASE+n] = bytes((seed+17*i) & 255 for i in range(n))
                result = cpu.run(name, *(() if port is None else (port,)))
                require(cpu.code.calls == calls, f'Call order {name}')
                require(cpu.trace == events, f'Write or SDK mismatch {name} {port} {seed}')
                results.append(result)
            require(results[0] == results[1], f'Execution mismatch {name}')
            count += 1
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired calls, 3 controller entries')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
