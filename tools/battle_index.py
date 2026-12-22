"""English v1.1 entry points, exclusive ends and observed behavior."""
# Start addresses are shown without the common 0x80000000 prefix.
INDEX = [
 (0x2d6c4,0x2d7a0,'relative_turn','Compare current and previous coordinates with facing. Output 1 needs no turn.'),
 (0x2f7a0,0x2f7d4,'take_battle_request','Read bit 5 at field +8, clear it if set, return its previous value.'),
 (0x3036c,0x303c0,'tile_allows_check','Skip the check for results 11 and 13 from 8002CA84.'),
 (0x4c06c,0x4c08c,'flag','Read one bit from the array at party +0xE08.'),
 (0x3a7c4,0x3a804,'area_type','Read the second byte of a 4 by 4 area cell.'),
 (0x3a804,0x3a844,'area_parameter','Read the first byte. Encounter formulas use the low seven bits.'),
 (0x3a6dc,0x3a7c4,'dungeon_region','Read a row from the region grid. Flag 47 adds 9 in area types 10 and 31.'),
 (0x3a844,0x3a874,'area_rate','Look up a rate at 800A2774 by area type.'),
 (0x4e780,0x4e7a0,'random_byte','Keep the low 8 bits of the result from 8009C80C.'),
 (0x4e7a0,0x4e7f8,'rounded_div','Compare remainder to half the divisor. The encounter path uses divisor 4.'),
 (0x4eccc,0x4ecd8,'set_meter','Store the low halfword at party +0xE2A.'),
 (0x4ecd8,0x4ed18,'add_meter','Add a signed amount and clamp the encounter meter to 0 through 2550.'),
 (0x4ed18,0x4ed2c,'get_meter','Read the unsigned meter at party +0xE2A.'),
 (0x4addc,0x4ae04,'level_byte','Read byte 6 of a 26-byte enemy record. Level is a provisional name.'),
 (0x4b044,0x4b0b4,'contains_lower','Scan 16 enemies. Return 1 on the first byte-6 value below the limit.'),
 (0x4eefc,0x4ef50,'suppressed','When bit 7 is set at party +0x128C, compare row 0 to slot 0.'),
 (0x4efe8,0x4f058,'meter_delta','Compute the step increment using the divisor byte at 80011460.'),
 (0x4f058,0x4f100,'step_delta','Compute the dungeon increment, with separate reset and hold paths.'),
 (0x3a874,0x3a8b0,'step_meter','If flag 248 is clear, compute and add a step increment.'),
 (0x4f100,0x4f154,'low_four_check','Scale the low four random bits and compare the sum to 255.'),
 (0x4ee90,0x4eefc,'gated_check','Same threshold as 8004F100 with a flag 255 check.'),
 (0x4ef50,0x4efe8,'alternate_check','Flag 248 path. Uses area rate and the low four bits of a draw.'),
 (0x4f154,0x4f28c,'meter_check','Mode 1 tests ten times the draw against the adjusted meter. Other modes use 8004F100.'),
 (0x4aea4,0x4aeec,'pick_enemy','Index 16 slots per row at 800A91D4 using the low four random bits.'),
 (0x4ac7c,0x4aca4,'size_code','High nibble of byte 14 in each enemy record.'),
 (0x4af6c,0x4b014,'group_count','Codes 8 through 15 give fixed counts 1 through 8. Lower codes use eight offsets.'),
 (0x4bed8,0x4c06c,'init_enemy','Initialize a 124-byte slot from a 26-byte enemy record. Three helper calls are stubbed.'),
 (0x122100,0x122158,'reset_round_fields','Clear 18 halfwords, field +4 and bit 7 at +0 in the battle workspace.'),
 (0x122214,0x12222c,'two_groups','Test the halfword at workspace +6 before initializing a second group.'),
 (0x122158,0x1221a4,'slot_group','Slots 0 to 15 return 0. Second group starts at 20 if enabled.'),
]
SYMBOLS = dict(field=0xb7404, party=0xb72ac, records=0xb72a0, map_info=0xb6f44,
               work=0x125360, enemies=0xa91d4, rates=0xa2774, offsets=0xb72a4, divisor=0x11460,
               random15=0x9c80c, tile=0x2ca84, behind_check=0x2f4a0, dungeon_position=0x2f734,
               field_position=0x17164, field_region=0x458a8, secondary=0x4af48,
               clear_memory=0x9c6bc,slot_a=0x4ccb0,slot_b=0x6b91c,finish_stats=0x4b9b8)
def script():
    out=['ENTRY(relative_turn)']
    out += [f'{k} = 0x{0x80000000+a:x};' for k,a in SYMBOLS.items()]
    out.append('SECTIONS {')
    for i,(_,_,name,_) in enumerate(INDEX):
        out.append(f' .fn.{name} 0x{0x80300000+i*0x1000:x} : {{ *(.fn.{name}) }}')
    out.append(' .rodata : { *(.rodata*) }\n}')
    return '\n'.join(out)+'\n'
if __name__=='__main__': print(script(),end='')
