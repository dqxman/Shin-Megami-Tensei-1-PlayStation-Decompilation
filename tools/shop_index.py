"""Resident and OV4 shop routines. Addresses omit 0x80000000."""
import inventory_index as inv
ROWS="""4b1a8 4b1c4 stock Fetch a pointer to the stock list by ID
4c708 4c724 has_cash Signed wallet comparison
4c760 4c774 cash Read the wallet at party + 0xBA0
4e534 4e600 filter_owned Include equipped copies while selecting rows by item mask
64b5c 64c1c swap_slot Transfer between bag and equipment and refresh stats
64ef4 64f50 wearing_any Scan for any worn item
11c220 11c2c4 line_total Calculate price times quantity from the live dialog or default
11c4e0 11c530 worn_needed Requested quantity less loose copies, signed
11c9c4 11c9f8 default_qty Start buying at one or selling at the sale limit
11ce60 11ceb0 set_quote Store the selected ID and total for the confirmation text
11d668 11d6c8 commit_buy Add the stack and debit the wallet after validation
11d6c8 11d730 commit_sell Remove loose copies, credit the wallet, then check remaining items
11d730 11d774 has_goods Test for a regular loose item or worn gear
11d774 11d7c4 special_list Recognize seven special menu list IDs
11d7c4 11d8c8 fits Check wearer and alignment for the purchase prompt
11d8c8 11d944 slot_for Map an equipment category to the character slot
11db4c 11db90 affordable Compare wallet against the extended price
11db90 11dbb0 gear_mask Keep the low seven equipment bits
11dbb0 11dbec ceiling Divide positive quantities and round upward
11dbec 11dc54 sell_limit Limit by total owned and remaining wallet capacity
11df88 11dfe8 worn_lock Test 0x100 on non-ammunition when the sale requires worn copies
11ee00 11ee0c quantity Read the current signed quantity
11eecc 11eef4 set_mode Update the quantity control mode only on change
12097c 1209b0 active_list Return data for an active shop list
1209b0 1209e0 chosen Read the selected item ID from the active list
120e74 120f10 has_gear Scan the entire stock list for equipment"""
INDEX=[(int(a,16),int(b,16),n,s+'.') for a,b,n,s in (x.split(' ',3) for x in ROWS.splitlines())]
deps='buy_value sell_value category item_field wearer_code present get_gear set_gear human_count human_stats refresh row_scale refresh_row sum_bonuses cap_bonuses armor_totals owned_count change_count any_regular equipped_count members alignment unpack_six add_six flag rounded limit_bonus find_pos back_row'.split()
COMMON=[x for x in inv.INDEX+inv.COMMON if x[2] in deps]
COMMON += [(a,b,n,'') for a,b,n in [(0x4c724,0x4c760,'add_money'),(0x4e914,0x4e920,'message_total'),(0x4e9d8,0x4e9e4,'message_item')]]
def script():
    sym={n:a for a,_,n,_ in COMMON}
    sym.update(party=0xb72ac,stock_ptrs=0xa8214)
    lines=['ENTRY(stock)']+[f'{n} = 0x{0x80000000+a:x};' for n,a in sym.items()]+['SECTIONS {']
    for i,(_,_,n,_) in enumerate(INDEX):
        lines.append(f' .fn.{n} 0x{0x80300000+4096*i:x} : {{ *(.fn.{n}) }}')
    return '\n'.join(lines+[' .rodata : { *(.rodata*) }','}',''])
if __name__=='__main__':print(script(),end='')
