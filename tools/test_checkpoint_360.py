"""Run the negotiation cleanup and reinforcement paths without external hooks."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, unpack_from, pack_into
import sys

from battle_cpu import BASE, PARTY, WORK
from build_matching import HELPERS_360, matching_units, require
from compiler_id import OUT
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from verify import DEFAULT, load


def slot(i):
    return PARTY + 124*i


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = [PartyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    counts = Counter()
    objects = {}
    for unit, names in [
        ('combat', (*HELPERS_360['combat'], 'talk_result', 'add_battle_flags',
                    'count_live', 'living_enemies', 'deactivate', 'fill_hp', 'fill_mp')),
        ('decisions', ('first_active', 'group_base')),
        ('encounters', ('two_groups',)),
        ('growth', ('eligible', 'incapacitated', 'status', 'set_status')),
        ('inventory', ('present',)),
    ]:
        for name in names:
            start, end, region = units[unit][2][name]
            require(region in (None, 0), name)
            group = 'Main' if region is None else 'OV0'
            path = directory / 'objects/base/sample' / group / (unit + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(len(disc) == end-start and body == disc, name)
            for cpu, block in ((ref, disc), (linked, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    def put(address, value, size=2):
        for cpu in ref, linked:
            cpu.put(address, value, size)

    def run(name, *args, writes):
        result = ref.execute(name, args)
        require(result == linked.execute(name, args), f'Execution mismatch in {name}{args}')
        (_, events, changes), trace = result
        require(not events and trace == writes, f'{name}{args} writes {trace} expected {writes}')
        expected = {}
        for address, size, value in writes:
            expected.update(enumerate(value.to_bytes(size, 'little'), address))
        require(changes == expected, f'{name}{args} touched bytes')
        counts[name] += 1

    def copy_writes(record, dest):
        return [(slot(dest)+4*i, 4, word) for i, (word,) in enumerate(iter_unpack('<I', record))]

    def reset():
        for cpu in ref, linked:
            cpu.m[PARTY-BASE:slot(28)-BASE] = pattern

    # Extra space is deliberate. A scan at 20 can access records 24 through 27.
    pattern = bytes((37*i + i//124) & 255 for i in range(28*124))
    for source, dest in product(range(24), repeat=2):
        reset()
        record = pattern[124*source:124*(source+1)]
        run('copy_unit', source, dest, writes=copy_writes(record, dest))

    def display_setup(index):
        context = 0x80170000 + 0x100*index
        display = 0x80172000 + 0x2000*index
        put(0x801252c0, context, 4)
        put(context+52, display, 4)
        ui = []
        for i in range(8):
            entry = 0x80180000 + 128*((3*i+index) % 8)
            put(display+12+4*i, entry, 4)
            put(entry+60, 0xa501+i)
            ui.append((entry+60, 2, 0))
        return display+0x1014, ui

    cleanup = [(slot(i)+offset, 2, value) for i in range(16, 24)
               for offset, value in ((14, 0x4000), (12, 0))]
    for index in range(8):
        counter, ui = display_setup(index)
        run('clean_ui', writes=ui)
        reset()
        run('clean_group', writes=cleanup)
        for old, delta in product((0, 1, 32767, 32768, 65535),
                                  (-65537, -1, 0, 1, 32768, 65535, 65537, 2147483647)):
            put(counter, old)
            run('adjust_count', delta, writes=[(counter, 2, (old+delta) & 65535)])

    def prepare(mask, split, group):
        reset()
        put(WORK, 0x81)
        put(WORK+4, 7)
        put(WORK+6, split)
        put(WORK+0x9e, group)
        put(counter, 65535)
        for i in range(16, 28):
            alive = mask & (1 << (i % 8))
            put(slot(i)+12, 0x8000 if alive or i % 3 else 0)
            put(slot(i)+14, 0x23 if alive else (0x4000 if i % 2 else 0x8000))
        for i in (16, 20):
            for k, value in enumerate(((1, 10, 90, 60), (22, 22, -1, 20),
                                       (32767, -1, -32768, 0), (10, 50, 0, 9))[mask % 4]):
                put(slot(i)+22+2*k, value)

    def reinforcement(base, count):
        writes = []
        if count >= 0:
            writes.append((counter, 2, (65535+count) & 65535))
        # Model the source separately because the first copy can be a self-copy.
        record = ref.m[slot(base)-BASE:slot(base+1)-BASE]
        for i in range(base, base+8):
            if ref.get(slot(i)+12, 2) and not ref.get(slot(i)+14, 2) & 0xc000:
                continue
            writes.extend(copy_writes(record, i))
            writes.append((slot(i)+14, 2, 0))
            if i == base:
                pack_into('<H', record, 14, 0)
            for offset in (22, 26):
                current, maximum = unpack_from('<hh', record, offset)
                if current < maximum:
                    writes.append((slot(i)+offset, 2, maximum & 65535))
                    if i == base:
                        pack_into('<h', record, offset, maximum)
            count -= 1
            if count == 0:
                break
        return writes

    for mask, (split, arg, base), count in product(
            range(256), [(0, 20, 16), (1, 19, 16), (1, 20, 20)], (-1, 0, 1, 3)):
        prepare(mask, split, 0)
        run('reinforce', arg, count, writes=reinforcement(base, count))
    for count in (-2147483648, 8, 9, 32768, 65536, 65537, 2147483647):
        prepare(0, -1, 1)
        run('reinforce', 23, count, writes=reinforcement(20, count))

    # Exercise the original switch table, including case 5 falling into cleanup.
    for mask, (split, group), action in product(range(256), [(0, 0), (1, 0), (1, 1)], (5, 6, 7, 8)):
        prepare(mask, split, group)
        put(WORK+0xa2, action)
        writes = []
        base = 20 if group else 16
        if action == 8:
            if mask != 255:
                writes = reinforcement(base, 1)
        else:
            remaining = mask
            if action == 5:
                candidates = range(base, base + (4 if split else 8))
                target = next((i for i in candidates if ref.get(slot(i)+12, 2)), base)
                writes = [(slot(target)+14, 2, 0x4000), (slot(target)+12, 2, 0),
                          (counter, 2, 65534)]
                remaining &= ~(1 << (target-16))
            if action != 5 or not remaining:
                writes += [(WORK, 2, 0x281)] + cleanup + ui + [(WORK+4, 2, 65535)]
        run('talk_result', writes=writes)

    require(counts == dict(copy_unit=576, clean_ui=8, clean_group=8, adjust_count=320,
                           reinforce=3079, talk_result=3072), 'Incomplete coverage')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(root, version, directory)
