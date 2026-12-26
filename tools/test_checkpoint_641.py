"""Check both ports against a state model and compare disc and linked MIPS traces."""
from pathlib import Path
from struct import Struct, iter_unpack, pack
import sys

from additional_units import CHECKPOINT_640, CHECKPOINT_641
from battle_cpu import BASE
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_640 import PadMachine, PORTS, PACKETS, ONE

POLL = 'poll_controllers'
RECORD = Struct('<4H4B')


class PollMachine(PadMachine):
    def external(self, pc, r):
        require(pc == 0x8009688C and r[4] in (0, 16), 'Unexpected SDK call')
        self.log.append(r[4])
        return self.replies[r[4] >> 4]


def predict(state, packet, ready, port, calls, sdk):
    prev, _, _, _, ticks, reload, enabled, guard = state
    status, kind, held = packet
    valid = not status and kind >> 4 not in (1, 3, 6, 8)
    if valid:
        sdk.append(port << 4)
    if not (valid and ready and enabled):
        calls.append(ONE)
        return (65535, 0, 0, 0, 0, 0, enabled, guard)
    new = held & ~prev
    if new == held:
        repeat, ticks, reload = new, 0, 2
    else:
        if prev != held:
            reload = 2
        if ticks < 4:
            repeat, ticks = 0, ticks + 1
        else:
            repeat, ticks, reload = held, reload, 4
    return (held, held, repeat, new, ticks, reload, enabled, guard)


def check(root, version, directory):
    exe, data = load(root, version)
    pair = [PollMachine(exe, data, None, [], []) for _ in range(2)]
    for unit, name, manifest in [('controller_poll', POLL, CHECKPOINT_641),
                                 ('controllers', ONE, CHECKPOINT_640)]:
        start, end, region = manifest[unit][1][name]
        original = exe[2048+start-0x80010000:2048+end-0x80010000]
        built = functions(directory / f'objects/base/sample/Main/{unit}.o')[name]
        require(region is None and original == built, name)
        for cpu, code in zip(pair, (original, built)):
            cpu.entries[name] = start
            for i, (op,) in enumerate(iter_unpack('<I', code)):
                cpu.code[start+4*i] = op
    for cpu in pair:
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {a: n for n, a in cpu.entries.items()}

    count = 0
    def frame(states, packets, replies):
        nonlocal count
        calls, sdk = [POLL], []
        want = [predict(states[i], packets[i], replies[i], i, calls, sdk) for i in range(2)]
        results = []
        for cpu in pair:
            for i, (status, kind, held) in enumerate(packets):
                a = PACKETS-BASE+34*i
                cpu.m[a:a+34] = pack('<BBH', status, kind, held ^ 65535) + bytes([0xaa+i])*30
                RECORD.pack_into(cpu.m, PORTS-BASE+12*i, *states[i])
            cpu.trace, cpu.code.calls, cpu.replies = [], [], replies
            result = cpu.run(POLL)
            got = [RECORD.unpack_from(cpu.m, PORTS-BASE+12*i) for i in range(2)]
            require(got == want, f'Frame {count}: {got} != {want}')
            require(cpu.code.calls == calls and cpu.log == sdk, f'Call sequence {count}')
            for addr, width, value in cpu.trace:
                port, offset = divmod(addr-PORTS, 12)
                require(port in (0, 1) and offset in (0, 2, 4, 6, 8, 9)
                        and width == (2 if offset < 8 else 1), f'Invalid write {addr:08x}')
            results.append((result, cpu.trace))
        require(results[0] == results[1], f'Trace mismatch {count}')
        count += 1
        return want

    # Exhaust the type byte on each port, varying one rejection condition at a time.
    for seed in range(256):
        for mode in ('normal', 'error', 'disabled', 'busy', 'hold', 'chord'):
            states, packets, replies = [], [], []
            for i in range(2):
                k = seed ^ (255*i)
                prev = 1 << (k % 16)
                enabled = 0 if mode == 'disabled' else 1 + (k % 255)
                states.append((prev, 1, 2, 3, k, 255-k, enabled, k))
                held = {'hold': prev, 'chord': prev | 0x8001}.get(mode, k*257)
                packets.append(((k or 1) if mode == 'error' else 0, k, held))
                replies.append(0 if mode == 'busy' else (1 if i else -1))
            frame(states, packets, replies)

    # First poll after reset, release, hold, add a second button, then reconnect.
    for bit in range(16):
        key = 1 << bit
        states = [(65535, 0, 0, 0, 0, 0, 1, i) for i in range(2)]
        sequence = [key, 0] + [key]*12 + [key | 3, 3, 0, key, key, key, 0, key]
        for t, held in enumerate(sequence):
            states = frame(states, [(int(t == 18), 0x41, held),
                                    (0, 0x73, sequence[-1-t])], [1, int(t != 9)])
            if t in (0, 19):
                require(states[0][2:4] == (0, 0), 'Unexpected press after reset')
            if 2 <= t < 14:
                fire = t in (2, 7) or t >= 10
                require(states[0][2] == (key if fire else 0), 'Repeat cadence')
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired polls, both ports')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
