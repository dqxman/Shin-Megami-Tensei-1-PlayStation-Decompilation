"""Compare disc and linked RLE routines and feed decoded TIMs into the loader."""
from itertools import groupby
from pathlib import Path
from struct import iter_unpack, pack
import sys

from additional_units import CHECKPOINT_651, CHECKPOINT_657
from battle_cpu import BASE
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_651 import DEFAULT_POS, FILE, ImageMachine, case

SRC = 0x80150000
SIZE, DECODE = 'rle_size', 'decode_rle'


class RleMachine(ImageMachine):
    reads = None

    def get(self, address, n=4):
        if self.reads is not None:
            self.reads.append((address, n))
        return super().get(address, n)


def machines(root, version, directory):
    exe, data = load(root, version)
    pair = [RleMachine(exe, data, None, [], []) for _ in range(2)]
    for unit, manifest, names in [('image_rle', CHECKPOINT_657, (SIZE, DECODE)),
                                  ('tim_upload', CHECKPOINT_651, (DEFAULT_POS,))]:
        built = functions(directory / f'objects/base/sample/Main/{unit}.o')
        ranges = manifest[unit][1]
        require(set(built) == set(ranges), unit)
        for name in names:
            start, end, region = ranges[name]
            original = exe[2048+start-0x80010000:2048+end-0x80010000]
            require(region is None and original == built[name], name)
            for cpu, code in zip(pair, (original, built[name])):
                cpu.entries[name] = start
                for i, (op,) in enumerate(iter_unpack('<I', code)):
                    cpu.code[start+4*i] = op
    for cpu in pair:
        # Use the disc parser, keeping GPU hooks from the TIM suite.
        for start, end in [(0x80095BBC, 0x80095D48), (0x800929F0, 0x80092A00)]:
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
        cpu.put(0x800B5966, 0, 1)
        cpu.reply = 0
        cpu.step_limit = 40000
    return pair


def streams():
    for marker in range(256):
        value = marker ^ 255
        # Every non-marker byte as a literal, then the marker itself as a run.
        literals = bytes(i for i in range(256) if i != marker)
        yield marker, literals + bytes([marker, marker, 1]), literals + bytes([marker]), 256
        # Count spans the entire byte domain. A zero run still consumes its token.
        yield (marker, bytes([marker, value, marker, marker, marker, 2, value]),
               bytes([value])*marker + bytes([marker, marker, value]), marker+3)
    # The original tests the length after each token. Reserve the actual output
    # in these cases even if the declared length is smaller.
    yield 0, b'\x00\x34\x00', b'', 0
    yield 0, b'\x45', b'\x45', 0
    yield 255, b'\x12\xff\x80\x05', b'\x12'+b'\x80'*5, 2


def encode(data, marker):
    """Construct fixture streams from known TIM bytes, splitting long runs."""
    tokens = bytearray()
    for value, group in groupby(data):
        length = len(list(group))
        while length:
            count = min(length, 255)
            if value == marker or count >= 3:
                tokens.extend((marker, value, count))
            else:
                tokens.extend([value]*count)
            length -= count
    return tokens


def exercise(pair, marker, tokens, expected, size):
    stream = pack('<IB', size, marker) + tokens
    guard = bytes([0xa5])*8
    window = slice(FILE-BASE-8, FILE-BASE+len(expected)+8)
    reads = [(SRC, 4)] + [(SRC+i, 1) for i in range(4, len(stream))]
    writes = [(FILE+i, 1, x) for i, x in enumerate(expected)]
    for cpu in pair:
        cpu.m[SRC-BASE:SRC-BASE+len(stream)] = stream
        cpu.m[window] = guard + bytes([0xcc])*len(expected) + guard
        cpu.trace, cpu.reads = [], []
        require(cpu.run(SIZE, SRC) == (size, (), {}) and cpu.reads == [(SRC, 4)]
                and not cpu.trace, 'Size header')
        cpu.reads = []
        result, log, changes = cpu.run(DECODE, FILE, SRC)
        require(result == len(expected) and not log and len(changes) == result, 'Decoded length')
        require(cpu.reads == reads and cpu.trace == writes, f'Stream accesses, marker {marker}')
        require(cpu.m[window] == guard + expected + guard, 'Output or guard mismatch')
        cpu.reads = None


def check(root, version, directory):
    pair = machines(root, version, directory)
    count = 0
    for fixture in streams():
        exercise(pair, *fixture)
        count += 1
    for mode in (2, 3, 8, 9):
        for seed in range(16):
            args, events, inputs = case(DEFAULT_POS, mode, seed)
            image = inputs[0][1]
            marker = (0, 0x33, 0x55, 255)[seed // 4]
            exercise(pair, marker, encode(image, marker), image, len(image))
            count += 1
            for cpu in pair:
                cpu.trace = []
                cpu.run(DEFAULT_POS, *args)
                require(cpu.trace == events, f'TIM upload mode {mode} seed {seed}')
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count} paired size reads and decodes, 64 paired TIM uploads')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
