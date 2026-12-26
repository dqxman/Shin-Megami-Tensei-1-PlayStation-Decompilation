"""Execute the disc TIM parser and compare original and linked image uploads."""
from pathlib import Path
from struct import iter_unpack, pack, unpack_from
import sys

from additional_units import CHECKPOINT_651
from battle_cpu import BASE
from build_matching import require
from compiler_id import OUT, DEFAULT, load
from mips_elf import functions
from test_checkpoint_586 import Code
from test_checkpoint_640 import PadMachine

FILE, POS, PALETTE = 0x80160000, 0x80162000, 0x80162010
CURSOR, CACHE = 0x80117068, 0x800B9810
CACHED, AT, DEFAULT_POS = 'upload_tim_cached', 'upload_tim_at', 'upload_tim'


class ImageMachine(PadMachine):
    def external(self, pc, r):
        if pc == 0x80092DA4:
            rect = unpack_from('<4H', self.m, r[4]-BASE)
            self.trace.append(('upload', r[4], r[5], rect))
        elif pc == 0x80092AF8:
            self.trace.append(('sync', r[4]))
        else:
            raise ValueError(f'Unexpected service {pc:08x}')
        return self.reply


def block(rect, fill):
    size = 2 * rect[2] * rect[3]
    return pack('<I4H', size+12, *rect) + bytes([fill])*size


def case(name, mode, seed):
    # The disc parser advances through a header, optional CLUT and pixel block.
    w, h = (256 if mode & 1 else 16), 1 + seed % 4
    clut = (0, 480, w, h)
    pixels = (128, 64, 6 + 6*(seed % 5), 1 + seed % 8)
    position = (seed * 19 & 65535, -seed & 65535, 1, 2)
    destination = (32, 448, w, h)
    image = pack('<II', 16, mode)
    if mode & 8:
        image += block(clut, 0x33)
    pixel_ptr = FILE + len(image) + 4
    image += block(pixels, 0x55)
    args = (FILE,)
    events = [(CURSOR, 4, FILE), (CURSOR, 4, FILE+len(image))]
    if name == AT:
        args = (FILE, POS, PALETTE if mode & 8 else 0)
        pixels = position[:2] + pixels[2:]
        events.extend([(pixel_ptr, 2, pixels[0]), (pixel_ptr+2, 2, pixels[1])])
    events.append(('upload', pixel_ptr, pixel_ptr+8, pixels))
    pal_ptr, colors = 0, 0
    if mode & 8:
        pal_ptr, colors = FILE+12, FILE+20
        if name == AT:
            events.append(('upload', PALETTE, colors, destination))
        else:
            events.extend([(pal_ptr+4, 2, w*h), (pal_ptr+6, 2, 1),
                           ('upload', pal_ptr, colors, (0, 480, w*h, 1))])
    events.append(('sync', 0))
    if name == CACHED:
        fields = (mode, pal_ptr, colors, pixel_ptr, pixel_ptr+8)
        events.extend((CACHE+4*i, 4, x) for i, x in enumerate(fields))
    inputs = [(FILE, image), (POS, pack('<4H', *position)),
              (PALETTE, pack('<4H', *destination)), (CACHE, bytes([0xaa])*20)]
    return args, events, inputs


def check(root, version, directory):
    exe, data = load(root, version)
    pair = [ImageMachine(exe, data, None, [], []) for _ in range(2)]
    built = functions(directory / 'objects/base/sample/Main/tim_upload.o')
    ranges = CHECKPOINT_651['tim_upload'][1]
    require(set(built) == set(ranges) == {CACHED, AT, DEFAULT_POS}, 'TIM symbols')
    for name, (start, end, region) in ranges.items():
        original = exe[2048+start-0x80010000:2048+end-0x80010000]
        require(region is None and original == built[name], name)
        for cpu, code in zip(pair, (original, built[name])):
            cpu.entries[name] = start
            for i, (op,) in enumerate(iter_unpack('<I', code)):
                cpu.code[start+4*i] = op
    for cpu in pair:
        # Both sides execute the same disc SDK parser with debug logging off.
        for start, end in [(0x80095BBC, 0x80095D48), (0x800929F0, 0x80092A00)]:
            for pc in range(start, end, 4):
                cpu.code[pc] = cpu.get(pc)
        cpu.put(0x800B5966, 0, 1)
        cpu.code = Code(cpu.code)
        cpu.code.symbols = {0x80095BBC: 'open', 0x80095BCC: 'read', 0x80095C30: 'parse'}

    count = 0
    for name in ranges:
        for mode in (0, 1, 2, 3, 8, 9, 10, 11, 0x80000002, 0x80000009):
            for seed in range(64):
                args, events, inputs = case(name, mode, seed)
                results = []
                for cpu in pair:
                    for addr, block_data in inputs:
                        cpu.m[addr-BASE:addr-BASE+len(block_data)] = block_data
                    cpu.code.calls, cpu.trace = [], []
                    cpu.reply = (0, 1, -1, 0x87654321)[(seed // 4) % 4]
                    results.append(cpu.run(name, *args))
                    require(cpu.code.calls == ['open', 'read', 'parse'], 'TIM parser order')
                    require(cpu.trace == events, f'Upload or write mismatch {name} {mode} {seed}')
                require(results[0] == results[1], f'Execution mismatch {name}')
                count += 1
    require(pair[0].m == pair[1].m, 'Final memory mismatch')
    print(f'PASS {version} {count:,} paired calls, 3 TIM entries')


if __name__ == '__main__':
    directory = Path((OUT/'last-matching.txt').read_text(encoding='utf8').strip())
    for version in ('en-v1.1', 'jp'):
        check(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT, version, directory)
