"""PlayStation human growth, level menu and post-battle rewards."""
import inventory_index as inv
ROWS="""4bb3c 4bb80 level_of Find the level of a cumulative EXP value, capped at 99
4bb80 4bba0 threshold Return total EXP for this one-based level
4bcd4 4bdf8 reset_unit Initialize an empty character record with level 1 and six fives
4c85c 4c87c status Read the condition mask
4c87c 4c8a0 incapacitated Check the two high status bits
4c8f0 4c90c set_status Replace the condition mask
4c90c 4c92c hp Read current HP
4c94c 4c968 set_hp Set current HP
4c968 4c988 mp Read current MP
4c988 4c9a4 set_mp Set current MP
4c9a4 4c9c4 max_mp Read maximum MP
4c9c4 4c9e4 record_id Read the signed record ID
4ca04 4ca20 set_xp Store cumulative EXP
4ca20 4ca40 level Read the level byte
4ca40 4ca5c set_level Write the level byte
4cac0 4cb04 eligible Require occupancy and neither high status bit
4cb88 4cbb0 marked Test the formation marker in the occupancy field
4df34 4e000 known_count Compute the spell count from level, effective INT and MAG and the slot cap
4e000 4e084 learn Copy the learned prefix of the spell list and append FF
4e084 4e0a8 learned Read one learned spell ID
4e0a8 4e190 count_skills Count matching skill flags in a human or demon list
123984 123b1c defeat Accumulate human EXP, money and MAG and update defeat count
124dc4 124de4 add_cash_reward Add signed 16-bit amount to the pending money
124de4 124dfc cash_reward Read pending money
124dfc 124e1c add_mag_reward Add signed 16-bit amount to the pending MAG
124e1c 124e34 mag_pending Read pending MAG
124e6c 124e94 add_award Add a signed 16-bit adjustment to a human EXP bucket
124e94 124eb0 award Read one human EXP bucket
43c60 4403c allocate Handle one stat menu input, refresh HP and MP and test completion"""
INDEX=[(int(a,16),int(b,16),n,s+'.') for a,b,n,s in (x.split(' ',3) for x in ROWS.splitlines())]
deps='item_field present human_stats refresh sum_bonuses cap_bonuses armor_totals unpack_six add_six flag rounded limit_bonus intelligence magic formation maximum_hp'.split()
COMMON=[x for x in inv.INDEX+inv.COMMON if x[2] in deps]
COMMON += [(a,b,n,'') for a,b,n in [
 (0x4b0fc,0x4b120,'skill_flags'),(0x4accc,0x4adb4,'multipliers'),(0x4addc,0x4ae04,'enemy_level'),
 (0x123de0,0x123e28,'scale_reward'),(0x123ef0,0x123fcc,'experience'),
 (0x123fcc,0x124008,'money_reward'),(0x124008,0x12405c,'mag_reward'),
 (0x11a7f8,0x11b00c,'results'),(0x122464,0x12248c,'special_enemy')]]
HOOKS=dict(zero=0x9c6bc,remember=0x4ea64,treasure=0x1241f4,mode=0x1221a4,fall=0x4eb7c,
 key=0x18f40,sound=0x3ffe4,confirm=0x684e8,texture=0x1df7c,sprite=0x1d534,
 panel=0x1d478,caption=0x21dbc,format_qty=0x9d4fc,print_qty=0x22394)
def script():
    sym={n:a for a,_,n,_ in COMMON}
    sym.update(HOOKS,party=0xb72ac,work=0x125360,xp_table=0xaca78,defaults=0xb72b4,
               max_spells=0xb72bc,spell_rows=0xacc54)
    lines=['ENTRY(level_of)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in sym.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
