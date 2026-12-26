"""Check item dispatch and outcomes on the original and linked code of each disc."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from additional_units import CHECKPOINT_600
from battle_cpu import BASE, PARTY, WORK, MASK
from build_matching import ITEM_HANDLERS, matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_345 import PartyMachine
from test_checkpoint_586 import Code, unit

CTX, DISPLAY, MSG = 0x80170000, 0x80171000, 0x80179000
PAIR, POS, EFFECTS = 0x801252d8, PARTY+0xbf0, PARTY+0x128c
# Ordered by item field 12 values 128..153. Use the real inventory records.
IDS = (178, 179, 180, 181, 185, 186, 187, 188, 189, 190, 191, 192, 193,
       194, 212, 213, 214, 218, 219, 220, 221, 222, 224, 225, 226, 227)
SUPPORT = {
    'combat': 'hp_to_max hp_delta mp_to_max add_status_bits mask_status fill_hp fill_mp '
              'dismiss_slot remove_from_formation clear_formation_mark deactivate back_row find_position '
              'battle_flags add_battle_flags selected_skill command',
    'growth': 'status set_status incapacitated level hp set_hp mp set_mp maximum_hp record_id '
              'eligible special_enemy formation remember',
    'inventory': 'item_field magic_stone bead thermos full_mp present normalize_base_stat change_base_stat '
                 'clamp_stat refresh_row refresh row_scale sum_bonuses cap_bonuses add_six human_stats '
                 'armor_totals unpack_six',
    'leaf': 'limit_bonus',
    'decisions': 'adjust_alignment alignment_band full_hp',
    'encounters': 'random_byte rounded_div flag party_effects add_party_effects',
    'battle_groups': 'enemy_side',
    'hit_results': 'skill_result',
    'action_flow': 'execute_action',
}
SERVICES = set("""
    random15 zero message_item refresh_groups set_message_fields prepare_text
    prepare_message display_alt
""".split())


class ItemMachine(PartyMachine):
    def external(self, pc, r):
        require(pc in self.hooks, f'Unexpected service {pc:08x}')
        name = self.hooks[pc]
        self.log.append((name, *r[4:7]))
        if name == 'zero':
            a, size = r[4:6]
            require((a-PARTY) % 124 in (60, 78) and size in (6, 20), 'Stat clear')
            for i in range(size):
                self.put(a+i, 0, 1)
        return self.options.get(name, 0)


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [ItemMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    options = {}
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_600.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    selected["item_wrappers"] = list(ITEM_HANDLERS[16:23])
    hooks = {units[u][1][n]: n for u in selected for n in units[u][1] if n in SERVICES}
    require(set(hooks.values()) == SERVICES, str(SERVICES - set(hooks.values())))
    for cpu in pair:
        cpu.hooks, cpu.options = hooks, options
    objects, counts = {}, Counter()
    for u, names in selected.items():
        for name in names:
            start, end, overlay = units[u][2][name]
            require(overlay in (None, 0) and start not in hooks, name)
            region = 'Main' if overlay is None else 'OV0'
            path = directory / 'objects/base/sample' / region / (u + '.o')
            if path not in objects:
                objects[path] = functions(path)
            body = objects[path][name]
            disc = ref.m[start-BASE:end-BASE]
            require(body == disc and len(body) == end-start, name)
            for cpu, block in zip(pair, (disc, body)):
                cpu.entries[name] = start
                for i, (word,) in enumerate(iter_unpack('<I', block)):
                    cpu.code[start+4*i] = word

    def put(a, value, size=2):
        for cpu in pair:
            cpu.put(a, value, size)

    def expect(a, value, size=2):
        got = ref.get(a, size)
        require(got == value & ((1 << (size*8))-1), f'{a:08x} got {got}, expected {value}')

    for cpu in pair:
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {a: n for n, a in cpu.entries.items()}
    visited, slots = set(), set()

    def run(name, *args):
        for cpu in pair:
            cpu.code.calls = []
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        calls = ref.code.calls
        require(calls == linked.code.calls, 'Call order')
        visited.update(calls)
        counts[name] += 1
        return calls

    def events(name):
        return [e[1:] for e in ref.log if e[0] == name]

    def setup(slot, hp=25, mp=6, status=0, maximum=120):
        p = unit(slot)
        for off, val in ((12, 0xc000), (14, status), (16, 40+slot), (22, hp),
                         (24, maximum), (26, mp), (28, 32)):
            put(p+off, val)
        put(p+30, 10, 1)
        for j in range(7):
            put(p+32+2*j, -1)
        for j in range(6):
            put(p+48+j, 10, 1)

    def reset(target=1, draw=3):
        for cpu in pair:
            for a, size in [(PARTY, 5948), (WORK, 288), (DISPLAY, 4300), (PAIR, 36)]:
                cpu.m[a-BASE:a-BASE+size] = bytes(size)
        options['random15'] = draw
        put(0x800b72b0, MSG, 4)
        put(MSG+20, -1)
        put(CTX+52, DISPLAY, 4)
        for i in range(6):
            put(POS+2*i, -1)
        setup(target)
        put(PAIR+4, target, 4)
        for off in (8, 12, 16, 20, 24):
            put(PAIR+off, 1000+off, 4)

    def use(effect, result=1, message=-1, draws=0):
        index = effect-128
        calls = run('execute_item', PAIR, IDS[index])
        handler = ITEM_HANDLERS[index]
        if 16 <= index < 23:
            require('party_item_effect' in calls, 'Shared party effect')
        require(calls[:3] == ['execute_item', 'item_field', handler], f'Handler for effect {effect}')
        slots.add(index)
        expect(PAIR+8, message, 4)
        expect(PAIR+12, result, 4)
        expect(PAIR+16, index, 4)
        expect(PAIR+20, 1020, 4)
        expect(PAIR+24, 1024, 4)
        require(len(events('random15')) == draws, f'Draw count for effect {effect}')
        return calls

    # Equipment and lower effect IDs do not reset a preexisting result packet.
    for item in (0, 95, 96, 175, 176, 177):
        reset()
        calls = run('execute_item', PAIR, item)
        require(calls == ['execute_item', 'item_field'], 'Lower effect bound')
        for off in (8, 12, 16):
            expect(PAIR+off, 1000+off, 4)

    # Reuse the three previously matched handlers through the table.
    for effect in (128, 130, 135):
        reset()
        put(POS, 1)
        use(effect)
        expect(unit(1)+22, {128: 55, 130: 120, 135: 25}[effect])
        expect(unit(1)+26, 11 if effect == 135 else 6)

    # The cap checks the proposed HP against both 999 and twice maximum HP.
    for maximum, hp, level, draw in product((49, 500), (0, 90, 91, 92, 98, 991, 992, 993),
                                            (9, 10), (0, 7, 8, 255)):
        reset(draw=draw)
        setup(1, hp=hp, maximum=maximum)
        put(unit(1)+30, level, 1)
        proposed = hp+2*((draw & 7)+1)+(level+1)//2
        over = proposed >= 999 or proposed > 2*maximum
        use(129, draws=1)
        expect(unit(1)+22, maximum//2 if over else proposed)
        expect(unit(1)+14, 0x800 if over else 0)

    for effect, hp, mp, flags in product((131, 132), (1, 119, 120), (1, 31, 32),
                                         (0, 0x100, 0x38ff, 0x3fff, 0x4000)):
        reset()
        setup(1, hp, mp, flags)
        active = not (flags & 0xc000)
        cure = effect == 132 and bool(flags & 0x38ff)
        changed = active and (hp < 120 or mp < 32 or cure)
        use(effect, int(changed), draws=int(active and effect == 131 and mp < 32))
        if active:
            hp = min(120, hp+23) if effect == 131 else 120
            mp = min(32, mp+11) if effect == 131 else 32
        expect(unit(1)+22, hp)
        expect(unit(1)+26, mp)
        expect(unit(1)+14, flags & 0xc700 if active and cure else flags)

    # Revivals differ in required status, RNG mask, HP and roster consequences.
    for effect, flags, draw, maximum in product((133, 134), (0, 0x4000, 0x8000, 0xc000),
                                                 (0, 1, 63, 64, 127, 128, 255), (7, 120)):
        reset(draw=draw)
        setup(1, hp=0, status=flags | 0x108, maximum=maximum)
        valid = flags == 0x4000 if effect == 133 else bool(flags)
        success = valid and bool(draw & (63 if effect == 133 else 127))
        msg = -1 if not valid else 149 if not success else 292 if effect == 133 else 293
        use(effect, int(valid), msg, int(valid))
        expect(unit(1)+22, (max(1, maximum//8) if effect == 133 else maximum) if success else 0)
        expect(unit(1)+14, 0x100 if success else flags | 0x108 | (0x8000 if valid else 0))
        expect(MSG+20, 41 if success else -1)
    for target, record in product((3, 4, 15), (31, 32, 33, 34, 35, 139, 140)):
        reset(target, 0)
        put(POS, target)
        put(unit(target)+14, 0x4000)
        put(unit(target)+16, record)
        dismissed = target >= 4 and record not in (32, 33, 34, 139)
        use(134, message=149, draws=1)
        expect(POS, -1 if dismissed else target)
        expect(unit(target)+12, 0 if dismissed else 0xc000)
        expect(unit(target)+14, 0 if dismissed else 0xc000)
        for actor in (0, 1):
            expect(unit(actor)+98, 100 if dismissed else 0)

    # All six stat items share a handler. Use the real refresh and row calculations.
    for stat, value, hp, status in product(range(6), (10, 39, 40), (1, 120), (0, 0x4000)):
        reset()
        setup(1, hp=hp, status=status)
        put(POS+6, 1)
        put(unit(1)+48+stat, value, 1)
        raised = value < 40 and not status
        only_hp = not status and not raised and hp < 120
        calls = use(136+stat, int(raised or only_hp), 287 if only_hp else -1)
        require(('refresh_row' in calls) == raised, 'Refresh after stat change')
        for j in range(6):
            expect(unit(1)+48+j, value+int(raised) if j == stat else 10, 1)
        if raised:
            strength = value+1 if stat == 0 else 10
            vitality = value+1 if stat == 3 else 10
            new_max = (((strength+1)//2+vitality+2)//4)*11+14
            expect(unit(1)+24, new_max)
            expect(unit(1)+22, max(hp, new_max))
        else:
            expect(unit(1)+22, hp if status else 120)

    # A mismatch halves HP with rounding. Damage alone leaves result zero.
    for effect, alignment, hp, status in product((142, 143), (0, 111, 112, 143, 144, 255),
                                                  (25, 120), (0, 0x108, 0x4000)):
        reset()
        setup(1, hp=hp, status=status)
        put(unit(1)+98, alignment << 8)
        put(POS+10, 1)
        same = alignment < 112 if effect == 142 else alignment >= 144
        active = not (status & 0xc000)
        use(effect, int(active and same and (hp < 120 or bool(status & 8))))
        expect(unit(1)+22, hp if not active else 120 if same else (hp+1)//2)
        expect(unit(1)+14, status & 0xc700 if active and same else status)
    for effect in (142, 143):
        reset()
        for j in range(6):
            setup(j, status=8)
            put(POS+2*j, j)
            put(unit(j)+98, 0xffff if j & 1 else 0)
        use(effect)
        for j in range(6):
            same = j % 2 == effect-142
            expect(unit(j)+22, 120 if same else 13)
            expect(unit(j)+14, 0 if same else 8)

    for i in range(7):
        reset()
        put(EFFECTS, 0x8000)
        use(144+i, message=303+i)
        expect(EFFECTS, 0x8000 | (1 << i))
        use(144+i, message=150)
        expect(EFFECTS, 0x8000 | (1 << i))

    # Try every enemy occupancy pattern. Also check a disabled first slot and a boss.
    for mask in range(256):
        reset()
        for j in range(8):
            if mask & (1 << j):
                setup(16+j, status=0x108)
        first = (mask & -mask).bit_length()-1
        use(151, int(bool(mask)))
        expect(MSG+20, 56+first if mask else -1)
        for j in range(8):
            if mask & (1 << j):
                expect(unit(16+j)+14, 0x4000 if j == first else 0x108)
                expect(unit(16+j)+22, 0 if j == first else 25)
                expect(unit(16+j)+26, 0 if j == first else 6)
    for boss in (0, 1):
        reset()
        setup(16, status=0x8000)
        setup(17)
        put(unit(16)+16, 255+boss)
        use(151, 1-boss)
        expect(unit(16)+14, 0x8000)
        expect(unit(17)+14, 0 if boss else 0x4000)

    # All 256 draws on slot zero and a second target, including full resources.
    for target, hp, mp, draw in product((0, 1), (25, 120), (6, 32), range(256)):
        reset(target, draw)
        setup(target, hp, mp)
        success = True
        if draw < 16:
            success = hp < 120 or mp < 32
            hp, mp = 120, 32
        elif draw < 80:
            success = hp < 120
            hp = min(hp+10, 120)
        elif draw >= 240:
            hp, mp = hp//8+1, mp//8+int(target != 0)
        elif draw >= 176:
            hp = hp//4+1
        use(152, int(success), draws=1)
        expect(unit(target)+22, hp)
        expect(unit(target)+26, mp)

    for effect in (129, 131, 132, 152):
        reset()
        put(unit(1)+14, 0x8000)
        use(effect, 0)
        expect(unit(1)+22, 25)
        expect(unit(1)+26, 6)
    for boss, blocked in product((0, 1), (0, 0x100)):
        reset()
        put(unit(16)+16, 255+boss)
        put(WORK, 4 | blocked)
        allowed = not (boss or blocked)
        use(153, int(allowed))
        expect(WORK, 4 | blocked | (0x200 if allowed else 0))

    # Follow the existing step 8 caller back to step 10. Check messages and group refresh.
    for item, message, success in ((178, 209, 1), (179, 288, 1), (181, 290, 1),
                                    (185, 291, 1), (186, 292, 1), (187, 293, 1),
                                    (189, 295, 1), (214, 303, 1), (225, 310, 1),
                                    (225, None, 0), (226, None, 1), (227, 311, 1)):
        reset()
        setup(0)
        if item in (186, 187):
            put(unit(1)+14, 0x4000)
            put(unit(1)+22, 0)
        if item == 225 and success:
            setup(16)
        put(unit(0)+21, 8, 1)
        put(unit(0)+102, item, 1)
        put(0x8010d7c8, 1)
        put(DISPLAY+4100, 8)
        calls = run('execute_action', CTX, 0)
        require('skill_result' in calls and 'execute_item' in calls, 'Item routing')
        expect(PAIR+12, success, 4)
        expect(PAIR+16, IDS.index(item), 4)
        expect(DISPLAY+4100, 10)
        require([e[0] for e in events('message_item')] == ([item] if success else []), 'Item name')
        require(bool(events('refresh_groups')) == bool(item == 225 and success), 'Group refresh')
        require(bool(events('prepare_text')) == (not success), 'Failure text')
        require([e[1] for e in events('prepare_message')] ==
                ([] if message is None else [message]), f'Message for item {item}')
        require(len(events('display_alt')) == int(not success or message is not None), 'Display count')

    expected = {n for _, f in CHECKPOINT_600.values() for n in f}
    require(expected <= visited, f'Missing item entries {expected - visited}')
    require(slots == set(range(26)), 'Item slot coverage')

    require(ref.m == linked.m, 'Final memory')
    expected = {n for _, f in CHECKPOINT_600.values() for n in f}
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(slots)} item slots, {len(visited & expected)} new entries')
if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
