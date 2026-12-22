"""Index the DATA.BIN extents addressed by the English and Japanese loaders."""
from pathlib import Path
import argparse
import csv
import struct
from collections import Counter
from verify import DEFAULT, BLOCK, digest, load

TABLE = 0x8009e940
COUNT = 1228
OUT = Path(__file__).resolve().parents[1] / "build"


def index(root, key):
    exe, data = load(root,key)
    base = struct.unpack_from('<I',exe,24)[0]
    offsets = struct.unpack_from(f'<{COUNT}I',exe,TABLE-base+BLOCK)
    if offsets[0] or offsets[-1] > len(data) or any(x % BLOCK for x in offsets):
        raise ValueError("Bad table boundary")
    rows = []
    for i,(a,b) in enumerate(zip(offsets,offsets[1:])):
        if a > b:
            raise ValueError(f"Reversed bounds at {i}")
        chunk = data[a:b]
        hits = sum(1 for w, in struct.iter_unpack('<I',chunk) if w == 0x03e00008) if i < 8 else ''
        rows.append((a,b-a,360+a//BLOCK,digest(chunk),hits))
    tail = data[offsets[-1]:]
    print(f"{key}   {len(rows)} ranges, {len(tail):,} bytes outside the table")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',nargs='?',type=Path,default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    args = cli.parse_args()
    en = index(args.root,'en-v1.1')
    jp = index(args.root,'jp') if args.compare else None
    OUT.mkdir(exist_ok=True)
    output = OUT / ('archive-comparison.csv' if jp else 'archive-english.csv')
    columns = ['offset','size','disc_lba','sha256','jr_ra_first_8_only']
    stats = Counter()
    with output.open('w',newline='',encoding='utf-8') as f:
        writer = csv.writer(f)
        header = ['index'] + ['en_'+s for s in columns]
        if jp:
            header += ['jp_'+s for s in columns] + ['comparison']
        writer.writerow(header)
        for i,entry in enumerate(en):
            row = [i,*entry]
            if jp:
                other = jp[i]
                if entry[3] != other[3]:
                    kind = 'different'
                elif entry[0] != other[0]:
                    kind = 'identical, shifted'
                else:
                    kind = 'identical, same offset'
                stats[kind] += 1
                row.extend([*other,kind])
            writer.writerow(row)
    for key,value in stats.items():
        print(f'{key}: {value}')
    print(output)


if __name__ == '__main__':
    main()
