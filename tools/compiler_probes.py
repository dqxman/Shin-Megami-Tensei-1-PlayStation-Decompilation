"""Select existing C routines that can be tested with C89 compilers."""
from pathlib import Path
import re
from check import ROUTINES
import battle_index, combat_index, decisions_index, compendium_index
import growth_index, inventory_index, fusion_index, shop_index

ROOT = Path(__file__).resolve().parents[1]
# Only one name per physical address. size_code is also formation_code.
GROUPS = {
 'compendium': (compendium_index, 0, None),
 'growth': (growth_index, 0, """level_of threshold reset_unit status incapacitated set_status hp set_hp
 mp set_mp max_mp record_id set_xp level set_level eligible marked learned add_cash_reward cash_reward
 add_mag_reward mag_pending add_award award"""),
 'inventory': (inventory_index, 1, """buy_value sell_value unpack_six item_field category gem_item wearer_code
 present set_gear get_gear attack accuracy magic_attack magic_effect evasion defense human_count
 sex_check align_check can_wear first_bit add_six"""),
 'encounters': (battle_index, 0, """relative_turn take_battle_request tile_allows_check flag area_type
 area_parameter area_rate random_byte rounded_div set_meter add_meter get_meter level_byte contains_lower
 suppressed meter_delta pick_enemy two_groups"""),
 'combat': (combat_index, 0, """find_position back_row phase_value turn_slot last_turn count_live
 living_enemies affinity_nibble scale_effect"""),
 'decisions': (decisions_index, 0, """choose_column pattern choice skill_at target_type can_act full_hp
 talk_profile group_base score_a score_b change_a change_b change_selected talk_resource alignment_band
 compatible find_in_roster"""),
 'shops': (shop_index, 4, """stock cash has_cash swap_slot wearing_any has_goods commit_buy commit_sell
 worn_needed special_list slot_for affordable gear_mask ceiling sell_limit worn_lock quantity set_mode
 default_qty line_total set_quote active_list chosen"""),
 'fusion': (fusion_index, 2, """alignment_band reject slime cerberus find_level capped strict swap_ids recipe
 recipe_two recipe_three has_pascal all_undead high_group is_element table element_pair partners"""),
}
# Keep small pointers as declarations, or test tentative definitions allocated as common.
POINTERS = {'compendium':'records', 'inventory':'party', 'decisions':'party records',
            'encounters':'field party records map_info', 'combat':'party records',
            'growth':'party','shops':'party'}

def c89(body):
    # These selected functions never use two loop variables with the same name in nested scopes.
    names = sorted(set(re.findall(r'for\s*\(int (\w+)\s*=',body)))
    if names:
        body = body.replace('{','{ int '+','.join(names)+';',1)
        body = re.sub(r'for\s*\(int ', 'for(',body)
    return body

def probes():
    leaf = (ROOT/'src/leaf.c').read_text().replace('for (int i =','int i; for (i =')
    leaf = leaf.replace('    int i; for (i =','    int i;\n    for (i =')
    yield 'leaf',leaf,{}, {n:(a,a+size,None) for n,(a,size) in ROUTINES.items()}
    for unit,(index,overlay,selection) in GROUPS.items():
        src = (ROOT/'src'/f'{unit}.c').read_text()
        src = re.sub(r'^#define FN\(\w+\).*', '#define FN(n) n',src,flags=re.M)
        syms = {n:int(a,16) for n,a in re.findall(r'^(\w+) = (0x\w+);',(ROOT/'linker'/f'{unit}.ld').read_text(),re.M)}
        spec = {n:(0x80000000+a,0x80000000+b,overlay if a>=0x110000 else None)
                for a,b,n,_ in index.INDEX}
        syms.update({n:a for n,(a,_,_) in spec.items()})
        if selection:
            names=selection.split()
            heads=list(re.finditer(r'^(?:const u8 \*|u8 \*|void |int )FN\((\w+)\)\(',src,re.M))
            source=[src[:heads[0].start()]]
            if unit=='decisions':
                source.append(re.search(r'^static int clip.*',src,re.M)[0])
            if unit=='inventory':
                source += re.findall(r'^#define ATTR.*|^ATTR\(.*',src,re.M)
                names += re.findall(r'^ATTR\((\w+),',src,re.M)
            for head in heads:
                if head[1] not in names: continue
                start=head.start()
                # Selected definitions contain no braces inside comments or string literals.
                depth=0
                for m in re.finditer(r'[{}]',src[start:]):
                    depth += 1 if m[0]=='{' else -1
                    if depth==0:
                        source.append(c89(src[start:start+m.end()]))
                        break
            src='\n'.join(source)+'\n'
            spec={n:spec[n] for n in names}
        yield unit,src,syms,spec

def local_pointers(unit,src,pointers=POINTERS):
    names=pointers.get(unit,'').split()
    def replace(m):
        prefix,variables=m.groups()
        parts=[s.strip() for s in variables.split(',')]
        return '\n'.join(('' if p[1:] in names else 'extern ')+prefix+p+';' for p in parts)
    return re.sub(r'^extern ((?:const )?u8 )(\*\w+(?:,\s*\*\w+)*);',replace,src,flags=re.M)


def typed_source(unit,src):
    """C-only hypotheses, applied uniformly to each compilation unit before comparison."""
    if unit=='leaf':
        # The high bits from the arithmetic shift drop out of the 16-bit result.
        src=src.replace('(i >> 2)','(u32)((int)i >> 2)')
        src=src.replace('volatile u','u').replace('static unsigned from_bcd','static inline unsigned from_bcd')
        src=src.replace('u32 selector =','int selector =').replace('if (selector)','if (selector > 0)')
    if unit=='compendium':
        src=src.replace('extern const u8 extras[],skills[];', '''extern const u8 extras[];
typedef struct {u8 type, power, target, cost; u16 effect;} Skill;
extern const Skill skills[];''')
        src=src.replace('SK(id)[0]','skills[id].type').replace('SK(id)[3]','skills[id].cost')
        src=src.replace('SK(id)[1]','skills[id].power').replace('*(const u16 *)(SK(id)+4)','skills[id].effect')
    if unit=='decisions':
        src=src.replace('static int clip','static inline int clip')
    if unit in ('inventory','growth','decisions'):
        lines=[]
        for line in src.splitlines():
            if 'FN(' in line and '{' in line and 'UNIT(' in line:
                arg=re.search(r'UNIT\((\w+)\)',line)[1]
                head,body=line.split('{',1)
                line=head+'{u8 *unit=UNIT('+arg+');'+body.replace('UNIT('+arg+')','unit')
            lines.append(line)
        src='\n'.join(lines)+'\n'
    return src
