"""Resident EXE and battle overlay ranges, exclusive ends."""
INDEX=[
(0x4aadc,0x4ab60,'choose_column','Use the first nonzero threshold at least as large as the random byte.'),
(0x121ef4,0x121f20,'pattern','Signed action row from record byte 17.'),
(0x121f20,0x121f50,'choice','Family 1 has four columns per row. Zero selects a normal attack.'),
(0x6b7a4,0x6b7d4,'skill_at','Read one of three candidate skill IDs from the enemy record.'),
(0x4b0b4,0x4b0d8,'target_type','Skill byte 2 determines when an ally must be found.'),
(0x121d08,0x121d2c,'can_act','Reject status bits in mask F078.'),
(0x4d300,0x4d32c,'full_hp','Compare signed current HP against maximum HP.'),
(0x11d7ec,0x11d890,'support_target','Scan slots 16 through 23 for the first eligible injured or afflicted ally.'),
(0x11d5d8,0x11d7ec,'enemy_commands','Choose commands for all eight enemy slots before sorting turns.'),
(0x4ae04,0x4ae2c,'talk_profile','Read record byte 25. The upper half selects a script family.'),
(0x124594,0x1245bc,'group_base','First slot of the selected group, 16 or 20.'),
(0x1245bc,0x12463c,'first_active','Return first occupied slot in group or fall back to the group base.'),
(0x12468c,0x1246b4,'score_a','Signed first score for the current group.'),
(0x1246d8,0x124700,'score_b','Signed second score for the current group.'),
(0x124724,0x124770,'change_a','Adjust the first score within 0 to 31.'),
(0x124770,0x1247bc,'change_b','Adjust the second score within 0 to 31.'),
(0x1247bc,0x124800,'change_selected','Use the current script channel to select the score.'),
(0x56acc,0x56b00,'talk_resource','Look up a resource index by the current profile divided by 16.'),
(0x4e600,0x4e648,'alignment_band','Split the alignment value at 7000 and 9000 hex.'),
(0x4e71c,0x4e780,'compatible','Reject only opposite outer bands.'),
(0x4e204,0x4e268,'find_in_roster','Search occupied slots 4 through 15 by demon ID.'),
(0x56b28,0x56c38,'opening','Special ID and class checks, followed by level and alignment adjustment.'),
(0x56c38,0x56ce4,'roster_branch','A matching roster entry changes the branch and adjusts alignment.'),
(0x56da4,0x56e14,'chance_branch','Compare a random byte with a script threshold, strict less than.'),
(0x56e14,0x56f1c,'level_branch','Script-selectable level and class tests.'),
(0x57100,0x571f0,'formation_branch','Check party slot 1 or the number of live opponents.'),
(0x571f0,0x572bc,'gate_a','Jump when score A is below a randomized threshold.'),
(0x572bc,0x57388,'gate_b','Jump when score B is at most the randomized threshold plus one.'),
(0x57388,0x573d0,'gift_amount','Ten times a base plus a low nibble, minimum one.'),
(0x57590,0x575e4,'request_amount','Four to seven times the base plus one. Flag EA doubles the result once.'),
(0x573d0,0x57558,'receive_gift','Use family 3 for money, MAG or an item. A full item stack can switch the award.'),
(0x575e4,0x57708,'choose_request','Use family 4 for currency or item requests.'),
(0x57bf4,0x57d28,'pay_request','Pay a request and increase the selected score or follow the failure branch.'),
(0x56a3c,0x56acc,'finish_talk','Set the result for the battle overlay. Codes 1 and 2 lower corresponding scores.'),
]
COMMON=[(a,b,format(a,'x'),'') for a,b in [
 (0x4c06c,0x4c08c),(0x4c0b4,0x4c0e0),(0x4e780,0x4e7a0),
 (0x4c85c,0x4c8a0),(0x4ca5c,0x4ca7c),(0x4cac0,0x4cb04),
 (0x4c9c4,0x4ca04),(0x4ca20,0x4ca40),(0x4ccb0,0x4cccc),(0x4ccec,0x4cd08),
 (0x122214,0x12222c),(0x12229c,0x12232c),(0x12463c,0x12468c),(0x1246b4,0x1246d8),
 (0x124700,0x124724),(0x124800,0x124810),(0x4c3a8,0x4c3c4),(0x4e600,0x4e6e0),
 (0x4b638,0x4b674),(0x4b608,0x4b620),(0x4ad8c,0x4adb4),(0x4addc,0x4ae04),
 (0x4ae54,0x4aea4),(0x4c708,0x4c760),(0x4c774,0x4c7d8),
 (0x4e9d8,0x4e9e4),(0x4eaa4,0x4eac4),(0x4eac4,0x4eae4),(0x4e304,0x4e3d0)]]
SYM=dict(party=0xb72ac,work=0x125360,records=0xb72a0,store=0xb72b0,skill_table=0xa9554,
         families=0xa9a04,targets=0x10d7c8,counter=0x1251d0,resources=0xad244,
         chances=0xad374,points=0xad390,classes=0xaca1c,draw=0x4e780,flag=0x4c06c,
         clear_flag=0x4c0b4,adjust_alignment=0x4e648,on_list=0x4b638,live=0x122308,
         give_money=0x4c724,give_mag=0x4c790,item_count=0x4e304,adjust_item=0x4e364)
def script():
    lines=['ENTRY(choose_column)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in SYM.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
