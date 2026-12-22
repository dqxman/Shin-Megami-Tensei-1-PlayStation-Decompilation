"""Start and exclusive end in the resident executable or DATA.BIN block zero."""
from battle_index import INDEX as setup
INDEX=[
(0x195fc,0x196b4,'sort_pairs','Stable insertion sort on the signed second half of each four-byte pair.'),
(0x4cbb0,0x4cbec,'find_position','Search six party positions for a slot number.'),
(0x4cbec,0x4cc20,'back_row','Return -1 if absent, 0 for positions 0 to 2 or 1 for 3 to 5.'),
(0x4c3c4,0x4c438,'phase_value','Fold the 16-step phase at +128E into the range 0 to 8.'),
(0x12248c,0x122538,'initiative','Twice the speed stat plus a front-row bonus, random low nibble and a command 7 phase term.'),
(0x122538,0x12267c,'build_queue','Add up to six party and eight enemy entries. Discard the first of two scores per active enemy.'),
(0x124d3c,0x124d5c,'turn_slot','Read the signed slot at workspace +0C + 4 times index.'),
(0x11d890,0x11d904,'last_turn','Look for -1 in the queue. Return the last occupied index, starting at -1.'),
(0x12229c,0x122308,'count_live','Count active slots in a specified range without either high condition bit.'),
(0x122308,0x12232c,'living_enemies','Count the eight enemy slots from 16 to 23.'),
(0x11d468,0x11d5d8,'random_opponent','Build an opposing list and use random15 modulo its size. Requires at least one target.'),
(0x122a5c,0x122bf0,'rank_party','Score eligible party members, reducing rear scores to 75 percent. Special targeting modes bypass sorting.'),
(0x122908,0x122a5c,'passes_accuracy','Check targeting mode, status and command. Otherwise compare a byte against a quadratic threshold.'),
(0x122774,0x122908,'escape_result','Return message 144, 145 or 146 hex. The caller can override failure after repeated tries.'),
(0x4aaa0,0x4aadc,'affinity_nibble','Read one of sixteen affinity nibbles. Even columns use the upper half.'),
(0x4d59c,0x4d680,'resolve_affinity','Slots below 4 scan four equipment entries. Other slots use record byte 15.'),
(0x12369c,0x12372c,'scale_effect','Codes 0 to 8 scale in eighths, 9 to 12 in 50 percent steps. Code 13 halves.'),
(0x122f30,0x1230b0,'physical_base','Choose attack field, process optional effect, apply stage factors and divide by adjusted defense.'),
(0x1230b0,0x123314,'skill_base','Read skill power and status effect. Includes the physical branch and ten special handlers.'),
(0x123314,0x1234c0,'status_attempt','Use a stat ratio and affinity. Codes 13 and 14 redirect to the source.'),
(0x4d7f4,0x4d854,'can_inflict','Index a condition conflict mask by the highest set bit of a nonzero effect.'),
(0x11cc20,0x11cc54,'raw_hp_delta','Add to HP as a halfword. The caller handles limits separately.'),
(0x4d3d0,0x4d42c,'hp_delta','Clamp below zero and apply a 999 ceiling only to slots below 16.'),
(0x4d42c,0x4d488,'hp_to_max','Apply HP delta and cap at the individual maximum.'),
(0x4d4e4,0x4d538,'mp_delta','Clamp MP to 0 through 999. The observed return register contains HP.'),
(0x4d538,0x4d59c,'mp_to_max','Clamp MP to the individual maximum. Returns current HP.'),
(0x123de0,0x123e28,'reward_scale','For codes 8 to 15 divide the base by eight before multiplying.'),
(0x123ef0,0x123fcc,'experience','Level-sensitive per-member reward. Minimum one and up to five left shifts.'),
(0x123fcc,0x124008,'money_reward','Record byte 23 high nibble and level times eight feed workspace +4C.'),
(0x124008,0x12405c,'mag_reward','IDs 185 and above use byte 23 low nibble and level times four.'),
(0x123e28,0x123e94,'item_roll','An inclusive half-square threshold selects record byte 22 or -1.'),
(0x123e94,0x123ef0,'extra_roll','Separate chance for IDs below 185. The exact award needs confirmation.'),
(0x4c724,0x4c760,'add_money','Apply delta to +BA0, clamped to 0 through 999999.'),
(0x4c790,0x4c7d8,'add_mag','Apply delta to +BA4, clamped to 0 through 99999.'),
(0x12372c,0x1238a8,'talk_result','Eleven-entry outcome table following the interaction routine. Dialogue logic lives elsewhere.'),
]
# Existing helpers run from the verified original on BOTH sides.
COMMON=[(a,b,n,t) for a,b,n,t in setup if n in ('random_byte','rounded_div','slot_group','two_groups','level_byte')]
COMMON += [(a,b,'shared_'+format(a,'x'),'') for a,b in [
(0x4c638,0x4c650),(0x4c85c,0x4c87c),(0x4c87c,0x4c8a0),(0x4ca5c,0x4ca7c),(0x4cac0,0x4cb04),
(0x4cccc,0x4ccec),(0x4d0c4,0x4d0f0),(0x4d0f0,0x4d11c),(0x4d040,0x4d06c),
(0x4cf14,0x4d014),(0x4c9a4,0x4c9e4),(0x4ac2c,0x4ac54),(0x4accc,0x4adb4),
(0x4cd08,0x4cd28),(0x4ce78,0x4cf14),(0x4b144,0x4b18c),
(0x1221a4,0x122214),(0x122414,0x12243c),(0x122464,0x12248c),
(0x1248c8,0x124900),(0x124a7c,0x124ab4),(0x124b44,0x124b7c)]]
SYM=dict(party=0xb72ac,work=0x125360,records=0xb72a0,moon=0x11450,affinities=0xa9034,conflicts=0xacc08,
         factors=0x125250,special=0x117cf0,skills=0xa9554,random15=0x9c80c,rounded_div=0x4e7a0,
         slot_group=0x122158,gear=0x4b3b8,special_skill=0x50790,attack_column=0x124c0c,
         dungeon_mode=0x44114,exit_blocked=0x2f5e0,talk_target=0x1245bc,mark_slot=0x4c8f0,
         deactivate=0x4cb04,adjust_count=0x117f70,clean_group=0x12232c,clean_ui=0x117f2c,
         current_slot=0x124594,reinforce=0x123b1c,free_slot=0x4e268,copy_enemy=0x4bed8)
def script():
    out=['ENTRY(sort_pairs)']+[f'{k} = 0x{0x80000000+v:x};' for k,v in SYM.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        out.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(out+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
