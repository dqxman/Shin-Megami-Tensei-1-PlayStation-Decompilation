"""Inventory, equipment and human stats. OV1 uses DATA.BIN at 0xe000."""
ROWS="""4b1c4 4b228 buy_value First price field with flag 236 multiplier
4b228 4b290 sell_value Second price field with flag 236 multiplier
4b2c4 4b37c category Filter bit for equipment, usable items, gems and event items
4b37c 4b3b8 unpack_six Expand three packed bytes into six stat bonuses
4b3b8 4b528 item_field Read a property with the correct item layout
4b528 4b5f0 gem_result Search the eight three-gem recipes
4b5f0 4b608 gem_item Map a gem to a related item ID
4c9e4 4ca04 wearer_code Read signed equipment wearer code
4ca5c 4ca7c present Test the occupancy halfword
4cd28 4cdfc marked_items Collect non-ammo slots with property bit 0x100
4cdfc 4ce78 set_gear Write equipment slot by index
4ce78 4cf14 get_gear Read equipped ID or negative empty marker
4cf14 4cf54 attack Select sword or gun attack
4cf54 4cf94 accuracy Select sword or gun accuracy
4cf94 4cfb4 magic_attack Read magic attack
4cfb4 4cfd4 magic_effect Read magic effect
4cfd4 4cff4 evasion Read evasion
4cff4 4d014 defense Read defense
4d014 4d040 strength Read effective strength
4d040 4d06c intelligence Read effective intelligence
4d06c 4d098 magic Read effective magic
4d098 4d0c4 vitality Read effective vitality
4d0c4 4d0f0 agility Read effective agility
4d0f0 4d11c luck Read effective luck
4d764 4d7b4 human_count Count occupied human slots
4d854 4db70 human_stats Recalculate maximum HP and MP and eight combat values
4db70 4dbd8 refresh Recompute human bonuses and combat values
4dbd8 4dc84 row_scale Adjust accuracy, defense and evasion for back row
4dc84 4dcbc refresh_row Refresh stats then apply formation adjustment
4dcbc 4dd88 sum_bonuses Accumulate six bonuses from seven equipment slots
4dda8 4de54 cap_bonuses Limit effective stats to 40
4de54 4df34 armor_totals Sum defense and evasion from four armor slots
4e2c8 4e304 bag_count Return loose copies of one item
4e304 4e364 owned_count Add equipped copies from active humans
4e364 4e3d0 change_count Adjust bag quantity and clamp to 0 through 99
4e3d0 4e420 any_regular Detect a nonempty entry below ID 240
4e420 4e478 gem_count Count occupied gem entries from 228 to 238
4e478 4e534 filter_bag List nonempty item pairs in storage order
4e600 4e648 alignment Classify the high byte of character alignment
4e7f8 4e874 add_six Add six unsigned byte fields
50318 5039c sword_count Count distinct loose swords among four specific IDs
5039c 50420 marked Test the first six slots for flags 0x700
50420 5045c first_bit Return index of highest set bit counting from the left
642a0 64344 members List occupied party indices in a range
64570 64684 equipped_count Map an item to a slot and count its wearers
51bfc 51c78 magic_stone Restore one quarter of max HP on a valid target
51d70 51dd0 bead Restore an eligible target to max HP
52100 5219c thermos Add up to five MP to each eligible formation member
11d69c 11d73c can_wear Check both equipment restrictions in OV1
11d73c 11d7ac sex_check Check the high nibble against the wearer code
11d7ac 11d824 align_check Check the low nibble against the alignment band"""
INDEX=[(int(a,16),int(b,16),n,s+'.') for a,b,n,s in (row.split(' ',3) for row in ROWS.splitlines())]
COMMON=[(a,b,n,'') for a,b,n in [(0x4c06c,0x4c08c,'flag'),(0x4e7a0,0x4e7f8,'rounded'),
 (0x4dd88,0x4dda8,'limit_bonus'),(0x4cbb0,0x4cbec,'find_pos'),(0x4cbec,0x4cc20,'back_row'),
 (0x4c638,0x4c650,'formation'),(0x4c85c,0x4c8a0,'status_mask'),
 (0x4c92c,0x4c94c,'maximum_hp'),(0x4d300,0x4d358,'full'),
 (0x4d358,0x4d394,'fill_hp'),(0x4d3d0,0x4d488,'restore_hp'),(0x4d538,0x4d59c,'restore_mp'),
 (0x4aaa0,0x4aadc,'affinity'),(0x4d59c,0x4d680,'resolve')]]
SYM={n:a for a,_,n,_ in COMMON}
SYM.update(disabled=0x4c87c,full_mp=0x4d32c,heal=0x4d42c,party=0xb72ac,prices=0xa82b4,gear=0xa86b4,other=0xa8ef4,triples=0xac9f0,
           gem_map=0xaca10,check_ids=0xb72c0,fill=0x9c7dc,zero=0x9c6bc)
def script():
    lines=['ENTRY(buy_value)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in SYM.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
