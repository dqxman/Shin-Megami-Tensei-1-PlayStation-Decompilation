"""Checkpoint 505. Compare linked battle and menu paths with both originals.

Keep the allocation, memory clear, release, RNG, input and text services
controlled. Execute the intermediate calls, including random_byte and mask_status.
"""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack_into, unpack_from
import sys

from additional_units import CHECKPOINT_505
from battle_cpu import BASE, MASK, PARTY, WORK
from build_matching import matching_units, require
from compiler_id import DEFAULT, OUT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine

WORK_PTR = 0x80125360
MESSAGE_PTR = 0x800B72B0
CTX, DISPLAY = 0x80170000, 0x80171000
RECOVERY = 0x80125270
MASKS = (0xfff7, 0xffed, 0xffbe, 0xff5b)
LIMITS = (256, 160, 96, 32)


class Battle(PartyMachine):
    pressed = 0

    def external(self, pc, r):
        a, b = r[4:6]
        if pc == 0x800193c0:
            require(a == 288, 'Allocation size')
            self.log.append('allocate')
            return WORK
        if pc == 0x8009c6bc:
            require((a, b) == (WORK, 288) and self.get(WORK_PTR) == WORK, 'Clear arguments')
            self.m[a-BASE:a-BASE+b] = bytes(b)
            self.dirty.update(range(a, a+b))
            self.log.append('zero')
        elif pc == 0x80019478:
            require(a == WORK and self.get(WORK_PTR) == WORK, 'Release argument')
            self.log.append('release')
        elif pc == 0x8009c80c:
            value = self.draws[len(self.log)]
            self.log.append(value)
            return value
        elif pc == 0x80018f14:
            require((a, b) == (0, 12), 'Help input')
            self.log.append('input')
            return self.pressed
        elif pc == 0x80069da0:
            self.log.append('close')
        else:
            raise ValueError(f'Unknown call at {pc:08x}')
        return 0


def check(root, version, folder):
    exe, data = load(root, version)
    ref, linked = pair = [Battle(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(ranges) for u, (_, ranges) in CHECKPOINT_505.items()}
    selected.update({
        'combat': ('command', 'selected_skill', 'mask_status'),
        'encounters': ('random_byte', 'two_groups'),
        'battle_groups': ('battle_entry',),
        'battle_round': ('release_battle_work',),
        'battle_menu': ('command_help', 'menu_command', 'command_list', 'set_help_message',
                        'end_message', 'undo_command'),
    })
    objects = {}
    for u, names in selected.items():
        for name in names:
            start, end, overlay = units[u][2][name]
            require(overlay in (None, 0), name)
            region = 'Main' if overlay is None else 'OV0'
            path = folder / 'objects/base/sample' / region / (u + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(body == disc and len(disc) == end-start, name)
            for cpu, block in zip(pair, (disc, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    counts = Counter()

    def put(address, value, size=2):
        for cpu in pair:
            cpu.put(address, value, size)

    def run(name, *args, writes=(), events=(), result=None, cleared=False):
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Paired execution mismatch {name}{args}')
        (actual, log, changes), trace = first
        require(result is None or actual == result & MASK, f'{name}{args} result {actual}')
        require(log == tuple(events), f'{name}{args} service calls {log}')
        require(trace == list(writes), f'{name}{args} write order {trace}')
        expected = dict.fromkeys(range(WORK, WORK+288), 0) if cleared else {}
        for address, size, value in writes:
            expected.update(enumerate(value.to_bytes(size, 'little'), address))
        require(changes == expected, f'{name}{args} touched bytes')
        counts[name] += 1

    # Allocate over nonzero memory. Check the whole block, including untouched zeros.
    message = ref.get(MESSAGE_PTR)
    require(message == linked.get(MESSAGE_PTR) and BASE < message < WORK-42, 'Message pointer')
    for mode in (0, 1, 2, 255, 32767, -32768, -1):
        put(MESSAGE_PTR, message, 4)
        put(message+40, mode)
        run('read_group_mode', result=mode)
        put(WORK_PTR, 0, 4)
        for cpu in pair:
            cpu.m[WORK-BASE-1:WORK-BASE+289] = bytes([0xa5])*290
        writes = [(WORK_PTR, 4, WORK)]
        writes.extend((WORK+k, 2, 8) for k in (168, 164, 170, 166))
        writes.extend((WORK+86+2*i, 2, 65535) for i in reversed(range(8)))
        writes.append((WORK+6, 2, mode & 65535))
        run('init_battle_work', writes=writes, events=('allocate', 'zero'), cleared=True)
        block = bytearray(288)
        pack_into('<h', block, 6, mode)
        pack_into('<8h', block, 86, *([-1]*8))
        pack_into('<4h', block, 164, 8, 8, 8, 8)
        require(ref.m[WORK-BASE-1:WORK-BASE+289] == b'\xa5'+block+b'\xa5', 'Battle block')
        run('two_groups', result=int(mode != 0))
        for i in range(8):
            run('battle_entry', i, result=-1)
        # The non-null release path clears the pointer twice.
        run('release_battle_work', writes=[(WORK_PTR, 4, 0)]*2, events=('release',))
        run('release_battle_work', writes=[(WORK_PTR, 4, 0)])

    # Keep a live initialized block for the recovery sweep.
    run('init_battle_work', writes=writes, events=('allocate', 'zero'), cleared=True)
    require(unpack_from('<8H', ref.m, RECOVERY-BASE) == MASKS+LIMITS, 'Recovery data')
    print('PASS 16 recovery table bytes outside code totals')

    def recover(occupancy, seed, fixed):
        formation = [slot if occupancy & (1 << i) else -1
                     for i, slot in enumerate((5, 0, 3, 15, 1, 8))]
        for i, slot in enumerate(formation):
            put(PARTY+0xbf0+2*i, slot)
        state = [65535 if fixed else (seed*1531 + 331*i) & 65535 for i in range(24)]
        for i, status in enumerate(state):
            put(PARTY+124*i+14, status)
        effects = (65535, seed, seed ^ 0xaaaa)
        for i, flags in enumerate(effects):
            put(WORK+120+2*i, flags)
        draws, writes = [], []

        def apply(slot, mask):
            state[slot] &= mask
            writes.append((PARTY+124*slot+14, 2, state[slot]))

        def roll(slot):
            for mask, limit in zip(MASKS, LIMITS):
                draw = seed if fixed else (seed*773 + len(draws)*213) & 32767
                draws.append(draw)
                if (draw & 255) < limit:
                    apply(slot, mask)

        for slot in formation:
            if slot >= 0:
                roll(slot)
        for slot in (0, 1):
            apply(slot, 0xffbf)
        for slot in range(16, 24):
            roll(slot)
        writes.extend((WORK+120+2*i, 2, value & ~3) for i, value in enumerate(effects))
        for cpu in pair:
            cpu.draws = draws
        run('round_recovery', writes=writes, events=draws)

    for seed in range(256):
        recover(63, seed, True)
    for occupancy, seed in product(range(64), (0, 1, 7, 127)):
        recover(occupancy, seed, False)
    run('release_battle_work', writes=[(WORK_PTR, 4, 0)]*2, events=('release',))

    # Both input outcomes and the explicit close path write the display state.
    put(CTX+52, DISPLAY, 4)

    def help_case(close, active, pressed, menu=None):
        put(DISPLAY+3888, active)
        put(DISPLAY+4088, 0xcccc)
        for cpu in pair:
            cpu.pressed = pressed
        writes = []
        if menu is not None:
            slot, index, text_id = menu
            put(DISPLAY+4132, slot)
            writes.append((DISPLAY+3890, 2, text_id))
        if close or pressed:
            active = 0 if close else active ^ 1
            writes.append((DISPLAY+3888, 2, active))
        writes.append((DISPLAY+4088, 2, active ^ 1))
        events = ('close',) if close else ('input',)
        if menu is None:
            run('toggle_help', CTX, close, writes=writes, events=events, result=active ^ 1)
        else:
            run('command_help', CTX, index, writes=writes, events=events)

    for args in product((0, 1, -1), (0, 1, 0x8000, 65535), (0, 1)):
        help_case(*args)
    for slot, labels in [(0, (754, 755, 82, 681, 756)), (1, (754, 755, 759, 681, 756)),
                         (4, (757, 758, 759, 760, 756))]:
        for i, label in enumerate(labels):
            for active, pressed in product(range(2), repeat=2):
                help_case(0, active, pressed, (slot, i, label))

    # Unsigned byte IDs include 255. Exercise the first match, the 70-record
    # bound, wraparound, and undo_command's path back into this table.
    table = DISPLAY+3586
    for i in range(71):
        put(table+2*i, 255 if i == 0 else i, 1)
    for index, value, delta in product(range(70), (0, 255), (-1, 1)):
        entry = table+2*index+1
        put(entry, value, 1)
        run('adjust_reservation', CTX, index or 255, delta,
            writes=[(entry, 1, (value+delta) & 255)])
    for missing in (0, -1, 70, 256):
        run('adjust_reservation', CTX, missing, 1)
    put(table+2*69, 1, 1)
    put(table+3, 5, 1)
    run('adjust_reservation', CTX, 1, -2, writes=[(table+3, 1, 3)])
    put(DISPLAY+4132, 2)
    put(PARTY+248+21, 8, 1)
    for skill in (1, 68, 255, 70):
        put(PARTY+248+102, skill, 1)
        pos = table+2*(0 if skill == 255 else skill)+1
        put(pos, 14, 1)
        run('undo_command', CTX, writes=[] if skill == 70 else [(pos, 1, 15)])

    require(ref.m == linked.m, 'Final memory')
    for name, count in sorted(counts.items()):
        print(name, count)
    print(f'PASS {version} {sum(counts.values()):,} paired calls across {len(counts)} entry points')


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
