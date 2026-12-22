"""Addresses within the OV2 fusion overlay, relative to 0x80000000."""
def span(a,b,name,label):
    return 0x110000+a,0x110000+b,name,label
INDEX=[span(*row) for row in [
(0xa984,0xa9c4,'alignment_band','Convert the alignment byte to a band.'),
(0xad44,0xadf4,'preview','Write the preview record and pack its alignment and type.'),
(0xce7c,0xd128,'pair','Resolve two demon IDs through gates and the race matrix.'),
(0xd128,0xd25c,'human','Use a five-bit roll to find a result in one of two race lists.'),
(0xd25c,0xd4bc,'dark','Resolve Slime and dark race combinations.'),
(0xd4bc,0xd68c,'family','Search a shared group at mean level plus three.'),
(0xd68c,0xd8a8,'triple','Resolve a three-way preview and restore the source order.'),
(0xd8a8,0xdacc,'ordinary_three','Sort inputs and use two successive group tables or a chained pair.'),
(0xdacc,0xdba4,'one_element','Combine the other two before applying the element.'),
(0xdba4,0xdccc,'two_elements','Handle matched element pairs and chained combinations.'),
(0xdccc,0xdde4,'three_elements','Use the upper or lower quartet table or combine mixed elements.'),
(0xe5ec,0xe600,'reject','Set ID 255 and type 6.'),
(0xe600,0xe60c,'slime','Write ID 245 as the fallback.'),
(0xe60c,0xe61c,'cerberus','Set ID 139 in the Pascal branch.'),
(0xe61c,0xe79c,'inputs_allowed','Evaluate ingredient restrictions.'),
(0xe79c,0xe8f0,'output_allowed','Evaluate result restrictions.'),
(0xe8f0,0xe978,'find_level','Search from the end of a race interval.'),
(0xe978,0xe998,'capped','Use the first ID when no level reaches the threshold.'),
(0xe998,0xe9b8,'strict','Return -1 when the threshold is too high.'),
(0xe9b8,0xeaa4,'order_three','Sort by level and then descending race number.'),
(0xeaa4,0xeac8,'swap_ids','Exchange ingredient slots.'),
(0xeac8,0xeb60,'recipe','Check all required IDs against the ingredient slots.'),
(0xeb60,0xeb8c,'recipe_two','Check the fixed Shiva recipe.'),
(0xeb8c,0xebb8,'recipe_three','Check the fixed Uriel recipe.'),
(0xebb8,0xec00,'has_pascal','Find ID 308 before ordinary restrictions.'),
(0xec00,0xec74,'all_undead','Check for class 33 throughout.'),
(0xec74,0xece0,'high_group','Check for any group of nine or above.'),
(0xece0,0xed50,'group_check','Check group codes 23 and 24.'),
(0xed50,0xedac,'repeats','Check if the result equals an ingredient.'),
(0xedac,0xedd0,'is_element','Check class 10.'),
(0xedd0,0xee14,'element_pair','Read the eight by eight element table.'),
(0xee14,0xeeb8,'shift_amount','Decode packed element shifts by race.'),
(0xeeb8,0xeed8,'partners','Check the paired elemental IDs.'),
(0xeed8,0xef64,'shift','Move through a race interval with a single boundary wrap.'),
(0xef64,0xefe0,'classify','Classify the outcome for the preview screen.'),
(0xefe0,0xf03c,'table','Read the requested fusion table pointer.')]]
COMMON=[(a,b,name,'') for a,b,name in [
(0x4abb0,0x4ac04,'race'),(0x4ac04,0x4ac2c,'group'),(0x4adb4,0x4addc,'alignment'),
(0x4addc,0x4ae04,'level'),(0x4b608,0x4b620,'category'),(0x4b620,0x4b638,'first'),
(0x4c06c,0x4c08c,'flag'),(0x4e780,0x4e7a0,'random_byte'),(0x195fc,0x196b4,'sort_keys')]]
SYM={n:a for a,_,n,_ in COMMON}
SYM.update(state=0x11f7b8,addresses=0x117bf4,needs=0x117b74,gates=0x117b94,
    recipe2=0x117bd0,recipe3=0x117bd8,changes=0x117be4,mates=0x11f35c,
    pools=0x117b38,transforms=0x117b2c,law=0x11f308,chaos=0x11f314)
def script():
    lines=['ENTRY(alignment_band)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in SYM.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
