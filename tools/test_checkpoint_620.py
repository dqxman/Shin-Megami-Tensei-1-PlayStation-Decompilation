"""Exercise display allocation, priority links and enemy callbacks on both discs."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack, pack_into, pack
import sys

from additional_units import CHECKPOINT_620
from battle_cpu import BASE, GP, WORK
from build_matching import matching_units, require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code, unit
from test_checkpoint_600 import CTX, DISPLAY
from test_checkpoint_612 import handle
from test_checkpoint_614 import EnemyMachine, ENABLE, ROOT, PARENT
from test_checkpoint_619 import TABLE, SUPPORT, ORIGINAL

READ, WRITE, AVAILABLE = 0x800b73bc, 0x800b73be, 0x800b9510
HEAD, TAIL = PARENT, PARENT+0x400
HEAP, CHUNK = 0x80190000, 0x80190100
SERVICES = {'fill'}
# Execute original helpers from the current disc in both interpreters.
# The matched type 1 initializer is installed separately with the linked units.
HELPERS = {
    **ORIGINAL,
    'allocate_data': (0x800193c0, 0x80019478),
    'split_block': (0x800194c4, 0x80019520),
    'reset_object': (0x80018bd8, 0x80018c3c),
    'clear_bytes': (0x8009c6bc, 0x8009c6ec),
    'init_type_2': (0x8001c314, 0x8001c3a0),
    'packet_2': (0x8009593c, 0x80095950),
    'init_type_3': (0x8001c5fc, 0x8001c688),
    'packet_3': (0x8009595c, 0x80095970),
    'init_type_4': (0x8001c9a4, 0x8001ca30),
    'packet_4': (0x8009597c, 0x80095990),
    'init_type_5': (0x8001cd54, 0x8001cde0),
    'packet_5': (0x8009599c, 0x800959b0),
    'init_type_6': (0x8001abac, 0x8001ac38),
    'packet_6': (0x800959bc, 0x800959d0),
    'init_type_7': (0x8001af78, 0x8001b018),
    'packet_7': (0x800959dc, 0x800959f0),
    'init_type_8': (0x8001b8ec, 0x8001b978),
    'packet_8': (0x800959fc, 0x80095a10),
    'init_type_9': (0x8001bd58, 0x8001bde4),
    'packet_9': (0x80095a1c, 0x80095a30),
    'init_type_10': (0x8001d204, 0x8001d290),
    'packet_10': (0x80095a9c, 0x80095ab0),
}

# Packet size, packet code, selector offset and flag offset for each type.
PACKETS = {
    1: (20, 0x64, 64, 112), 2: (20, 0x20, 40, 64), 3: (32, 0x24, 64, 96),
    4: (28, 0x30, 56, 92), 5: (40, 0x34, 80, 124), 6: (24, 0x28, 72, 100),
    7: (40, 0x2c, 160, 224), 8: (36, 0x38, 72, 116), 9: (52, 0x3c, 104, 160),
    10: (16, 0x40, 32, 48),
}


def check(root, version, directory):
    exe, data = load(root, version)
    ref, linked = pair = [EnemyMachine(exe, data, None, [], []) for _ in range(2)]
    units = matching_units()
    selected = {u: list(f) for u, (_, f) in CHECKPOINT_620.items()}
    selected.update({u: names.split() for u, names in SUPPORT.items()})
    selected['sprite_images'] = ['init_sprite', 'image_index', 'image_info']
    hooks = {units[u][1][n]: n for u in selected for n in units[u][1] if n in SERVICES}
    require(set(hooks.values()) == SERVICES, str(SERVICES - set(hooks.values())))
    for cpu in pair:
        cpu.hooks = hooks
        for name, (start, end) in HELPERS.items():
            require(start not in hooks, name)
            cpu.entries[name] = start
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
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
    visited = set()

    def run(name, *args):
        for cpu in pair:
            cpu.code.calls = []
        first = ref.execute(name, args)
        require(first == linked.execute(name, args), f'Execution mismatch {name}{args}')
        calls = ref.code.calls
        require(calls == linked.code.calls, 'Call order')
        visited.update(calls)
        counts[name] += 1
        return calls, first[0][0], first[1]

    def block(address, size):
        return ref.m[address-BASE:address-BASE+size]

    def seed(address, data):
        for cpu in pair:
            cpu.m[address-BASE:address-BASE+len(data)] = data

    def compare_bytes(p, expected, label):
        actual = block(p, len(expected))
        for off, (got, want) in enumerate(zip(actual, expected)):
            require(got == want, f'{label} byte {off} got {got}, expected {want}')

    def word(a, value):
        put(a, value, 4)

    def prepare(start, count, capacity, priorities=()):
        word(0x800b73c0, ROOT)
        word(ROOT, HEAD)
        put(READ, start)
        put(WRITE, (start+count) % 128)
        for i in range(count):
            word(AVAILABLE+4*((start+i) % 128), handle(i))
            seed(handle(i)-4, b'\xa5'*72)
        nodes = [HEAD]+[HEAD+64*(i+1) for i in range(len(priorities))]+[TAIL]
        for i, (node, priority) in enumerate(zip(nodes, (0, *priorities, 0xffffffff))):
            word(node+16, nodes[i-1] if i else 0)
            word(node+20, nodes[i+1] if node != TAIL else 0)
            word(node+24, priority)
        # One free block in a circular heap with a sentinel.
        word(GP+260, HEAP)
        seed(HEAP, pack('<4I', CHUNK, CHUNK, 1, 0))
        seed(CHUNK, pack('<4I', HEAP, HEAP, 0, capacity)+b'\xff'*(capacity+16))
        return nodes

    def check_links(nodes):
        for i, node in enumerate(nodes):
            expect(node+16, nodes[i-1] if i else 0, 4)
            expect(node+20, nodes[i+1] if node != TAIL else 0, 4)

    def check_object(node, before, after, data, kind, priority, update, secondary, parent):
        expected = bytearray(64)
        pack_into('<7I', expected, 0, update, secondary, 0, parent, before, after, priority)
        pack_into('<H', expected, 44, 1)
        pack_into('<IIiH', expected, 48, 0, data, kind, 1)
        compare_bytes(node-4, b'\xa5'*4+expected+b'\xa5'*4, 'Object')

    callback = ref.entries['update_enemy_display']
    secondary = ref.entries['create_enemy_display']
    parent = HEAD+0x380
    name = 'allocate_display'
    # Every ring position, including 127, through both failure paths. An
    # empty queue must not consume heap storage even if sufficient space exists.
    for start, empty in product(range(128), (True, False)):
        prepare(start, 0 if empty else 1, 256 if empty else 128)
        calls, result, writes = run(name, callback, secondary, parent, 1, 1, 256)
        require(calls == ([name] if empty else [name, 'allocate_data']), 'Failure order')
        require(result == 0 and not writes, 'Failed allocation changed state')
        expect(READ, start)

    # Exercise the two sides of the signed size check and unsigned priorities.
    priorities = (0, 7, 7, 0x7fffffff, 0x80000000)
    for start, size, priority in product(range(128), (-1, 0, 1),
                                          (0, 1, 7, 8, 0x7fffffff, 0x80000000, 0xfffffffe)):
        nodes = prepare(start, 1, 8, priorities)
        at = 1+sum(value <= priority for value in priorities)
        calls, result, writes = run(name, callback, secondary, parent, priority, 0, size)
        require(result == handle(0), 'Object pointer')
        require(calls == [name]+['allocate_data']*int(size > 0)+['reset_object', 'clear_bytes'],
                'Payload allocation order')
        check_object(result, nodes[at-1], nodes[at], CHUNK+16 if size > 0 else 0,
                     0, priority, callback, secondary, parent)
        nodes.insert(at, result)
        check_links(nodes)
        expect(CHUNK+8, int(size > 0), 4)
        expect(READ, (start+1) % 128)
        expect(WRITE, (start+1) % 128)
        require([w for w in writes if w[0] == READ] ==
                [(READ, 2, start+1), (READ, 2, (start+1) % 128)], 'Queue increment and wrap')
        require(writes[-2:] == [(result+60, 2, 1), (READ, 2, (start+1) % 128)], 'Activation order')

    # Check both packet headers and all preserved bytes in a fresh payload.
    for kind, start in product(range(-1, 13), (0, 126, 127)):
        prepare(start, 1, 256)
        calls, result, _ = run(name, callback, 0, HEAD, 42, kind, 256)
        require(result == handle(0), 'Type allocation')
        check_object(result, HEAD, TAIL, CHUNK+16, kind, 42, callback, 0, HEAD)
        expected = bytearray(b'\xff'*256)
        dispatch = []
        if kind in PACKETS:
            stride, code, selector, flags = PACKETS[kind]
            for i in (0, stride):
                expected[i+3] = stride//4-1
                expected[i+7] = code
            pack_into('<H', expected, selector, 0)
            expected[flags] = 0xc0
            if kind == 1:
                expected[92:98] = bytes(6)
                dispatch = ['init_sprite', 'init_packet', 'init_packet']
            else:
                dispatch = [f'init_type_{kind}']+[f'packet_{kind}']*2
                if kind == 7:
                    expected[204:210] = bytes(6)
                    expected[212:218] = bytes(6)
        require(calls == [name, 'allocate_data', 'reset_object', 'clear_bytes']+dispatch,
                f'Type dispatch {kind}')
        compare_bytes(CHUNK+16, expected, f'Payload {kind}')

    for empty in (True, False):
        prepare(127, 0 if empty else 1, 256 if empty else 128)
        put(ENABLE, 0)
        calls, result, writes = run('create_enemy_display', 0, 160, 16, 0, 14, 0x34000)
        require(result == 0 and not writes and 'setup_sprite' not in calls, 'Creator failure')
        expect(ENABLE, 0)

    # Run both group layouts through real allocation, heap splitting, creation
    # and the callback stored in each new object. Include partial groups.
    word(0x800b73e8, TABLE)
    word(CTX+52, DISPLAY)
    put(unit(16)+16, 25)
    for split, count, start in product((0, 1), range(9), (0, 124, 127)):
        prepare(start, count, 2048)
        put(WORK+6, split)
        for i in range(8):
            put(unit(16+i)+12, 1)
            put(unit(16+i)+14, 0)
            put(unit(16+i)+22, 100)
            put(unit(16+i)+24, 100)
        calls, _, _ = run('display_groups', CTX)
        require(calls.count(name) == 8 and calls.count('split_block') == count and
                calls.count('init_sprite') == count, 'Group allocation')
        expect(READ, (start+count) % 128)
        nodes = [HEAD]+[handle(i) for i in range(count)]+[TAIL]
        check_links(nodes)
        for i in range(8):
            expect(DISPLAY+12+4*i, handle(i) if i < count else 0, 4)
            if i >= count:
                continue
            # 132 payload bytes rounded up to 136, plus the heap header.
            payload = CHUNK+16+152*i
            check_object(handle(i), nodes[i], nodes[i+2], payload, 0,
                         0x31000 if split else 0x34000, callback, 0, HEAD)
            expect(payload+124, 16+i)
            expect(payload+64, 0)
            address = ref.get(handle(i))
            calls, _, _ = run(ref.code.symbols[address], handle(i))
            require('draw_sprite' in calls, 'Callback draw')
            expect(payload+64, 1)
            expect(payload+130, 1)
        expect(HEAP, CHUNK+152*count, 4)
        check_links(nodes)

    expected = set(CHECKPOINT_620['display_allocator'][1])
    require(expected <= visited, f'Missing entries {expected - visited}')
    require(ref.m == linked.m, 'Final memory')
    print(f'PASS {version} {sum(counts.values()):,} paired calls, {len(expected)} new entry', dict(counts))


if __name__ == '__main__':
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    for key in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, key, directory)
