"""Compare archive dispatch on disc and in linked C against modeled queue transitions."""
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack_into, unpack_from
import sys

from additional_units import CHECKPOINT_658
from battle_cpu import BASE, STACK, Machine
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions

QUEUE, TABLE, SECTOR = 0x800B98D0, 0x8009E940, 0x800B73C8
RESULT, CALLBACK = 0x80160000, 0x80160100
DEST, TEMP = 0x80180000, 0x801A0000
NAME = 'process_archive'
SERVICES = {0x800742AC: ('position', 2), 0x800193C0: ('alloc', 1),
            0x80019478: ('release', 1), 0x80072A5C: ('start', 4),
            0x80072E0C: ('poll', 1), 0x80072E90: ('stop', 0),
            0x8007402C: ('retry', 0), 0x80070D84: ('reset', 0),
            CALLBACK: ('callback', 1)}


class QueueMachine(Machine):
    def external(self, pc, r):
        name, count = SERVICES[pc]
        args = r[4:4+count]
        if name == 'poll':
            require(STACK-48 <= args[0] <= STACK-8, 'Response address')
            args = []
        self.log.append((name, *args))
        if name == 'position':
            self.put(args[1], 0x54, 1)
        if name == 'callback':
            self.log.append(('published', self.get(RESULT)))
            self.put(args[0]+52, self.keep, 1)
        if name == 'alloc':
            return self.alloc.pop(0)
        return {'start': self.started, 'poll': self.status}.get(name, 0)


def check(root, version, folder):
    exe, data = load(root, version)
    pair = [QueueMachine(exe, data, None, [], []) for _ in range(2)]
    built = functions(folder / 'objects/base/sample/Main/archive_queue.o')
    start, end, _ = CHECKPOINT_658['archive_queue'][1][NAME]
    original = exe[2048+start-0x80010000:2048+end-0x80010000]
    require(built == {NAME: original}, 'Archive function')
    for cpu, code in zip(pair, (original, built[NAME])):
        cpu.entries[NAME] = start
        for i, (op,) in enumerate(iter_unpack('<I', code)):
            cpu.code[start+4*i] = op
        cpu.put(SECTOR, 1234)

    count = 0
    # One active slot, with inactive slots before and after it around the ring.
    for initial, provided, temp, status, k in product(
            (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0xffffffff),
            (0, DEST), (0, 1), (-1, 0, 1), range(16)):
        read = (k*7) % 32
        slot = (read + (k % 3)) % 32 if initial not in (0, 4, 7, 10, 0xffffffff) else read
        addr = QUEUE+8+64*slot
        index = k % 4
        polls = (0, 238, 239, 240)[k % 4]
        buf = TEMP if temp else DEST
        result = RESULT if k & 1 else 0
        callback = CALLBACK if k & 2 else 0
        keep = (k >> 2) & 1
        started = k != 8
        alloc = [0 if k == 4 else DEST, TEMP] if not provided else [TEMP]
        image = bytearray(8+64*32)
        pack_into('<II', image, 0, 17, read)
        off = addr-QUEUE
        pack_into('<IHHIHH4I', image, off, initial, 1, temp, polls, 65535,
                  index, buf, provided, DEST, result)
        pack_into('<IB', image, off+48, 3, keep)
        pack_into('<I', image, off+60, callback)
        for cpu in pair:
            cpu.m[QUEUE-BASE:QUEUE-BASE+len(image)] = image
            cpu.put(RESULT, 0xabcdef)
            cpu.alloc, cpu.status, cpu.started, cpu.keep = alloc[:], status, started, 1-keep

        events = []
        state, published, dest = initial, 0xabcdef, DEST
        sectors = 3
        if state == 1:
            a, b = unpack_from('<II', exe, 2048+TABLE-0x80010000+4*index)
            sectors = (b-a)//2048
            events.append(('position', 1234+a//2048, addr+54))
            image[off+54] = 0x54
            pack_into('<II', image, off+32, sectors*2048, sectors*2048)
            pack_into('<I', image, off+48, sectors)
            buf = provided
            if not provided:
                events.append(('alloc', sectors*2048))
                buf = alloc.pop(0)
            if buf:
                dest = buf
                if temp:
                    events.append(('alloc', sectors*2048+32))
                    buf = alloc.pop(0)
                state = 2
        if state == 2:
            events.append(('start', addr+54, sectors, buf, 128))
            state = 3 if started else 8
            if started:
                polls = 0
        if state == 3:
            polls += 1
            events.append(('poll',))
            if polls >= 240 or status == -1:
                if not provided:
                    events.append(('release', dest))
                    dest = 0
                if temp:
                    events.append(('release', buf))
                    buf = 0
                state = 9
                pack_into('<H', image, off+12, 0)
                events.append(('stop',))
            elif status == 0:
                state = 6 if temp else 5
        if initial == 6:
            events.append(('release', buf))
            buf, state = dest, 5
        if state == 5:
            if result:
                published = buf
            if callback:
                events.extend([('callback', addr), ('published', published)])
                image[off+52] = 1-keep
            if not image[off+52]:
                state = 4
        if initial == 8:
            events.append(('retry',))
        if initial == 9:
            events.append(('poll',))
            if status == -1:
                state = 1
                events.append(('reset',))
        if state in (1, 3, 6, 8, 9):
            pack_into('<I', image, 4, slot)
        pack_into('<I', image, off, state)
        pack_into('<I', image, off+8, polls)
        pack_into('<III', image, off+16, buf, provided, dest)
        results = []
        for cpu in pair:
            results.append(cpu.run(NAME))
            actual = cpu.m[QUEUE-BASE:QUEUE-BASE+len(image)]
            label = f'{initial} {provided} {temp} {status} {k}'
            require(actual == image and cpu.get(RESULT) == published, 'Queue ' + label)
            require(cpu.log == events, 'Service order ' + label)
        require(results[0] == results[1], 'Execution mismatch')
        count += 1
    require(pair[0].m == pair[1].m, 'Memory mismatch')
    print(f'PASS {version} {count:,} paired archive updates')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
