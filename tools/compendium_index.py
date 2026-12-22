"""Offsets are relative to 0x80000000. Ends are exclusive."""
INDEX=[
 (0x4ab60,0x4ab88,'base_hp','Signed HP from the enemy record.'),
 (0x4ab88,0x4abb0,'base_mp','Signed MP from the enemy record.'),
 (0x4abb0,0x4ac04,'race_id','Ordinary record class, with a separate path for extra names.'),
 (0x4ac04,0x4ac2c,'exchange_group','Map the record class to a negotiation row code.'),
 (0x4ac2c,0x4ac54,'affinity_row','Select a row of sixteen four-bit affinities.'),
 (0x4ac54,0x4ac7c,'attack_pattern','Record byte 16. The low nibble selects the normal attack count table.'),
 (0x4ac7c,0x4aca4,'formation_code','Upper nibble of byte 14.'),
 (0x4aca4,0x4accc,'record_low','Lower nibble of byte 14.'),
 (0x4accc,0x4acf4,'experience_code','Upper nibble of byte 21.'),
 (0x4acf4,0x4ad1c,'drop_code','Lower nibble of byte 21.'),
 (0x4ad1c,0x4ad44,'money_code','Upper nibble of byte 23.'),
 (0x4ad44,0x4ad6c,'mag_code','Lower nibble of byte 23, with a different use for IDs under 185.'),
 (0x4ad8c,0x4adb4,'drop_item','Item ID from record byte 22.'),
 (0x4adb4,0x4addc,'alignment_byte','Byte 13 becomes the high byte of the initial alignment value.'),
 (0x4b0d8,0x4b0fc,'skill_affinity','The first byte of a skill selects the affinity column via its low nibble.'),
 (0x4b0fc,0x4b120,'skill_flags','High four bits of the first skill byte, left in place.'),
 (0x4b120,0x4b144,'skill_cost','Fourth byte of the six-byte skill record.'),
 (0x4b144,0x4b168,'skill_effect','Read the last two bytes of the skill as a condition mask.'),
 (0x4b168,0x4b18c,'skill_power','Skill power field, including zero for special handlers.'),
 (0x4b674,0x4b690,'item_text','Item name pointer from the resident executable.'),
 (0x4b690,0x4b6ac,'demon_text','310 name pointers. Only 294 slots have associated battle records.'),
 (0x4b6ac,0x4b6c8,'skill_text','Skill name pointer from the resident executable.'),
 (0x4b6c8,0x4b6e4,'race_text','Race label indexed by the class field.'),
 (0x4b9b8,0x4bb10,'derive_stats','Calculate six secondary stats with level corrections and integer rounding.'),
 (0x4bb10,0x4bb3c,'refresh_stats','Recalculate from a 124-byte unit slot.'),
 (0x12405c,0x124094,'count_from_row','Select a hit count from family 2. Code 15 returns 0x8000 without a draw.'),
 (0x124094,0x1240bc,'normal_count','Select the hit count using the attack pattern low nibble.'),
]
COMMON=[(a,b,format(a,'x'),'') for a,b in [(0x4e7a0,0x4e7f8),(0x4aadc,0x4ab60),(0x4e780,0x4e7a0),(0x4b608,0x4b620)]]
SYM=dict(records=0xb72a0,extras=0xa9a2c,skills=0xa9554,items=0xa51a8,names=0xa3f20,magic=0xa5b18,
         races=0xa5e3c,rounded_div=0x4e7a0,choose_column=0x4aadc,exchange=0x4b608)
def script():
    lines=['ENTRY(base_hp)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in SYM.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
