"""Run the eight new resident helpers and their callers on both disc versions."""
from collections import Counter
from itertools import product
from pathlib import Path
from struct import iter_unpack
import sys

from battle_cpu import BASE, MASK, PARTY, WORK
from build_matching import HELPERS_325, matching_units, require
from compiler_id import OUT
from decisions_index import COMMON, INDEX
from mips_elf import functions
from test_decisions import CTX, JUMPS, RECORD, STORE, Decisions
from verify import DEFAULT, load


def check(root, version, directory):
    exe, data = load(root, version)
    original, linked = [Decisions(exe, data, None, INDEX, COMMON) for _ in range(2)]
    units = matching_units()
    symbols = units['decisions'][1]
    counts = Counter()
    main = directory / 'objects/base/sample/Main'
    for unit, names in [('decisions', [*HELPERS_325['decisions'], 'receive_gift',
                                        'choose_request', 'pay_request']),
                        ('encounters', ['level_byte'])]:
        obj = functions(main / (unit + '.o'))
        for name in names:
            start, end, overlay = units[unit][2][name]
            body = obj[name]
            require(overlay is None and len(body) == end-start, name)
            require(body == original.m[start-BASE:end-BASE], name)
            original.entries[name] = linked.entries[name] = start
            for i, (word,) in enumerate(iter_unpack('<I', body)):
                pc = start + 4*i
                require(original.code[pc] == word, name)
                linked.code[pc] = word

    def put(address, value, width=2):
        for cpu in original, linked:
            cpu.put(address, value, width)

    def run(name, *args, want=None, rolls=(), writes=None):
        results = []
        for cpu in original, linked:
            cpu.stream = iter(rolls)
            value, log, changes = cpu.run(name, *args)
            results.append((value, log, changes))
        require(results[0] == results[1], f'{name}{args} differs from disc execution')
        require(tuple(v for op, v in log if op == 'draw') == rolls, name)
        if want is not None:
            require(value == want & MASK, f'{name}{args} expected {want}, got {value}')
        if writes is not None:
            require(changes == writes, f'{name}{args} unexpected writes {changes}')
        counts[name] += 1

    require(original.get(symbols['store']) == STORE, 'Message pointer')
    require(original.get(symbols['records']) == RECORD, 'Record pointer')
    # Exercise indirect accesses with the original buffer and a second RAM buffer.
    for address in (STORE, 0x80153000):
        put(symbols['store'], address, 4)
        for field, offset in [('kind', 26), ('amount', 28)]:
            for raw in (-65537, -32769, -32768, -1, 0, 1, 5, 32767, 32768, 65535, 65536, 0x12345678):
                dest = address + offset
                run('set_' + field, raw, writes={dest: raw & 255, dest+1: (raw >> 8) & 255})
                run('get_' + field, want=((raw & 65535) ^ 32768) - 32768, writes={})
    put(symbols['store'], STORE, 4)

    def amounts(record, level):
        run('request_cash', record, want=max(1, 8*level), writes={})
        run('request_mag', record, want=4*level, writes={})

    for record in range(294):
        amounts(record, original.get(RECORD + 26*record + 6, 1))
    saved = original.get(RECORD+6, 1)
    for level in range(256):
        put(RECORD+6, level, 1)
        amounts(0, level)
    put(RECORD+6, saved, 1)
    for code in range(40):
        run('category', code, want=original.get(BASE+0xaca1c+code, 1), writes={})
    bounds = (-0x80000000, -1, 0, 1, 2, 32767, 32768, 99998, 99999, 100000, 0x7fffffff)
    for balance, cost in product(bounds, repeat=2):
        put(PARTY+0xba4, balance, 4)
        run('has_mag', cost, want=int(balance >= cost), writes={})

    # A class with no exchange must clear both fields without drawing a number.
    put(WORK+0x9e, 0)
    put(PARTY+16*124+16, 113)
    inactive = next(i for i in range(40) if original.get(BASE+0xaca1c+i, 1) == 0)
    put(PARTY+16*124+18, inactive)
    for name in ('receive_gift', 'choose_request'):
        put(STORE+26, 0, 4)
        run(name)
        require(linked.get(STORE+26) == MASK, name)

    # Follow both currency branches through the class and record helpers.
    # For the first two columns, the previous nonzero threshold is the lower bound.
    seen = set()
    for name, table in [('receive_gift', 0xa998c), ('choose_request', 0xa99c8)]:
        for code in range(40):
            row = original.get(BASE+0xaca1c+code, 1)
            if not row:
                continue
            put(PARTY+16*124+18, code)
            lower = 0
            for kind, base in enumerate((16, 8)):  # Record 113 has level 2.
                threshold = original.get(BASE+table+5*(row-1)+kind, 1)
                if threshold < max(1, lower):
                    continue
                for draw, bonus in product(sorted({lower, threshold}), (0, 15)):
                    put(PARTY+0xba0, 0, 4)
                    put(PARTY+0xba4, 0, 4)
                    put(PARTY+0xe08+234//8, 0, 1)
                    run(name, rolls=(draw, bonus))
                    seen.add((name, kind))
                    gift = name == 'receive_gift'
                    amount = base*10+bonus if gift else base*(4+bonus%4)+1
                    require(linked.get(STORE+26, 2) == kind, 'Currency')
                    require(linked.get(STORE+28, 2) == amount, 'Currency amount')
                    require(linked.get(PARTY+0xba0+4*kind) == (amount if gift else 0), 'Balance')
                    require(linked.get(PARTY+0xba0+4*(1-kind)) == 0, 'Other balance')
                lower = threshold + 1
    require(len(seen) == 4, 'Incomplete gift and request coverage')

    # Verify MAG debit, score and script cursor for both negotiation channels.
    put(CTX+16, JUMPS, 4)
    put(CTX+96, 2, 4)
    put(JUMPS+4, 1002)
    for channel, balance, cost in product((0, 1), (0, 1, 10, 32767, 99999), (0, 1, 10, 11, 32767)):
        put(CTX+0x88, 0, 4)
        put(WORK+0x9c, channel)
        score = WORK+0xa4+4*channel
        put(score, 10)
        put(STORE+26, 1)
        put(STORE+28, cost)
        put(PARTY+0xba4, balance, 4)
        run('pay_request', CTX)
        paid = balance >= cost
        require(linked.get(PARTY+0xba4) == (balance-cost if paid else balance), 'MAG debit')
        require(linked.get(score, 2) == (12 if paid else 10), 'Negotiation score')
        require(linked.get(CTX+0x88) == (0 if paid else 0x03ea03ea), 'Script cursor')

    require(HELPERS_325['decisions'].keys() <= counts.keys(), 'Incomplete helper coverage')
    for name in sorted(counts):
        print(name, counts[name])
    print(f'PASS {version} {sum(counts.values()):,} paired cases')
    return bytes(original.m[0xaca1c:0xaca44])


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    directory = Path((OUT / 'last-matching.txt').read_text(encoding='utf8').strip())
    en, jp = [check(root, version, directory) for version in ('en-v1.1', 'jp')]
    require(en == jp and len(en) == 40, 'Negotiation class data differs between discs')
    print('PASS 40 shared class bytes outside code totals')
