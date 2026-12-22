> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# Shops and economy

Open **SMT1-Shop-Lab.html** in a browser. It works offline and includes the earlier labs. Use **windows/Explore-Shops.cmd** to generate the lab and CSV from your own English v1.1 game files.

## Try the three examples

1. **Armor shopping** starts with 25,000. Buy one Fire Guard for 10,000 and choose **Open in Inventory**. Equip it from the bag. Defense rises from 15 to 28 and the fire multiplier falls from 100% to 25%. Return to **Shops**, choose **Sell**, and confirm removal of the worn item. You receive 5,000 and finish with 20,000.
2. **Nearly full wallet** gives you 999,950. A Magic Stone lists for 800. Only 49 can be credited before the wallet reaches 999,999. The lab asks before you forfeit 751.
3. **Sell worn gear** selects the equipped Headgear. The bag has zero loose copies. Confirm removal to sell it and check the effect in Inventory.

The examples reset the practice state. Inventory and Shops share the bag, equipment, profile and price flag. The wallet and five most recent trades belong to Shops. Inventory examples can change your items without spending money. Reloading clears the practice state. Nothing reads or writes your save.

## Findings

The English and Japanese discs agree on all 26 shop ranges, the reviewed dependencies and supporting spans, and the stock and price tables. The 40 lists contain 262 entries, 138 different items and 35 different assortments. Lists 3, 36, 37, 38 and 39 repeat 2, 7, 9, 10 and 8 respectively. Use the decimal IDs to match **SMT1-Shop-Stock.csv** with the inventory table. Positions are one-based. A blank Same as column indicates the first occurrence.

| Location | Evidence |
| --- | --- |
| 8004B1A8, 800A8214 | The lookup returns one of 40 pointers. List records begin at 800A809C. The first byte is the last index. Both the stock builder at 80120A4C and the equipment scan at 80120E74 add one. |
| 8004B1C4, 8004B228 | The game multiplies separate buy and sell values by 100 with flag 236 clear or by 10 with it set. The CSV shows both settings. |
| 80122320, 8011C004 | Buying checks ownership including equipped copies. Ordinary purchases are limited by 99 minus owned and by the wallet divided by unit price, rounded down. |
| 8011DB4C, 8011D668 | The confirmation path checks the extended price. The purchase routine adds copies to the bag and subtracts the price from the wallet. |
| 80120C90, 8004E534 | The 0x67F category mask includes equipment and usable items. The list includes worn gear even when its loose count is zero. Gems and event items are excluded. |
| 8011DBEC, 8011DBB0 | Maximum sale quantity is the smaller of total owned and remaining wallet space divided by sale price, rounded up. The wallet adjustment at 8004C724 clamps to 0–999,999. |
| 80122E80, 8011DF88 | A quantity exceeding loose copies needs equipped gear. Bit 0x100 blocks this path for non-ammo equipment. |
| 80064B5C, 8011D6C8 | The removal path returns worn gear to the bag and refreshes stats before the final sale routine deducts loose copies and credits the wallet. Its return value tracks remaining goods. |
| 8011EE00 | The 12-byte quantity reader compiled identically in the relocated test build. |

The state machine does its checks before committing. Calling a commit function alone does not validate a trade. The shop lab adds warnings and explicit confirmations. It uses one character and does not reproduce the multi-person picker. Stock categories and English item labels are working descriptions. The mapping from list IDs to locations, story triggers for flag 236 and special menu behavior need further tracing. Search across all lists is a convenience. A price entry alone does not prove that an item can be purchased.

## Reproduce the checks

Use Python 3.10 or later. The C comparison requires Clang with MIPS support and LLD as described in **FIRST-MATCHES.md**. Use **windows/Test-Shops.cmd** for the default disc folder. For a different folder, run the following from the repository root. Omit --compare if only the English version is available.

~~~powershell
python tools/shops.py "D:\Discs" --compare
python tools/test_shops.py "D:\Discs"
node tools/test_shops_panel.js
~~~

The optional Node 18+ test needs both Python outputs. It compares the JavaScript calculator with 4,284 original instruction results, then exercises all 262 entries and the shared inventory in a simulated document. The C test compares returned values and non-stack writes across 10,862 calls to the original instructions and the separately compiled routines. The test interpreter has a larger instruction allowance for nested inventory scans. Other labs retain their old allowance. One quantity reader matches exactly, while the remaining 25 have behavioral evidence only. Controlled cases cannot prove equivalence for every possible state.

The cumulative working count is 252 distinct reconstructed routines and 317 map labels. Seven byte-identical sections cover 76 bytes. No game-wide completion percentage is implied. No disc image or original executable is included in the source archive.
