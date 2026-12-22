> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# Inventory and equipment

Open **SMT1-Inventory-Lab.html** in a browser. The lab works offline. If you have only the source package, see the build instructions below.

## Try a swap

1. The opening example selects Fire Guard, ID 122. Compare the piece's own resistance grid with **Current resistances** on the character.
2. Choose **Equip from bag**. Defense goes from 15 to 28 and the fire multiplier falls from 100% to 25%. At this step 80 fire damage becomes 20. Choose **Unequip** to reverse the swap.
3. Choose **Unload a gun** and unequip Standard Ammo. Gun attack and accuracy fall to zero. Try **Megido Fire** and repeat. That weapon and Peacemaker still work without ammo at seven eighths of their usual accuracy.
4. Search for **178**, **Magic Stone** or **魔石**. The source label tells you how the effect was identified. Expand **Record and code** for the table address, bytes and item lookup link.

The examples reset your practice bag. Changing profiles returns incompatible gear. The lab blocks any swap that would overflow a stack and lets you try sample copies. These are conveniences for exploring a single character. Reloading resets everything. No memory card, game save or disc is edited.

## Reading the data

| Decimal IDs | Group | Count |
| --- | --- | ---: |
| 0–63 | Swords and other melee weapons | 64 |
| 64–79 | Guns | 16 |
| 80–95 | Ammo | 16 |
| 96–119 | Helmets | 24 |
| 120–143 | Body armor | 24 |
| 144–159 | Gloves | 16 |
| 160–175 | Boots | 16 |
| 176–227 | Usable items | 52 |
| 228–239 | Gems | 12 |
| 240–255 | Event items | 16 |

In **SMT1-Items.csv**, power means attack for weapons and ammo, or defense for armor. Aim holds the raw accuracy or evasion field. The six stat columns are bonuses. The final 16 columns hold raw armor resistance codes. Blank fields are inapplicable or unresolved. Zero is a real field value.

For each attack type, check helmet, body, gloves and boots in order. The first special code wins. Otherwise take the lowest code among worn pieces, defaulting to 8 without armor. Codes 0 through 8 represent 0% to 100% in 12.5 point steps. Codes 9 through 12 mean 150%, 200%, 250% and 300%. The special codes 13, 14 and 15 mean half reflection, reflection and absorption. Status multipliers alone do not determine the final probability of an ailment.

## Evidence from the PlayStation build

| Address | Meaning |
| --- | --- |
| 800A51A8 | Item name lookup. Japanese labels use the resident character mapping. English names are working translations. |
| 800A82B4 | 256 pairs of buy and sell fields. Flag 236 selects ×10 when set and ×100 otherwise. Shop availability is unresolved. |
| 800A86B4 | 176 equipment records, 12 bytes each. Three packed bytes give six bonuses. |
| 800A8EF4 | 80 four-byte records for the remaining items. Use bits 0x40 and 0x80 indicate field and battle. |
| 8004B3B8 | Item property selector. |
| 8011D69C in OV1 | Wearer and alignment checks. |
| 800B72AC | Party pointer. The bag at party + 0xC08 has 256 two-byte ID and count entries. |
| 8004CE78 | Read a gear slot. Character + 0x20 starts the sword, gun, helmet, armor, gloves, boots and ammo array. Negative means empty. ID 0 is valid. |
| 8004E364 and 8004E304 | Adjust matching loose counts within 0–99 and count ownership including equipped copies, respectively. |
| 8004E420 | Counts occupied gem entries for IDs 228–238. ID 239, Turquoise, is outside this routine's range. |
| 8004DB70 and 8004DC84 | Recalculate equipment bonuses and combat values, then apply row effects in the second routine. |
| 8004D59C | Resolve resistance by attack type. |

Tested healing routines include Magic Stone (one quarter of max HP rounded down), Bead (fill HP) and Thermos (up to five MP for each eligible member in the six formation positions). Other guide summaries, ammo labels, linked skill names and raw flags are leads. Further work is needed on full item use, shops, event scripts, and menu behavior.

The local English v1.1 build is primary. Japanese is used for comparison. All 51 tested routine ranges and the decoded inventory agree between them. The alignment routine at 8004E600 also belongs to the earlier Talk work, leaving 50 new distinct functions. The C tests passed 11,986 paired comparisons of controlled PlayStation execution and compiled reconstructions. None of these 51 compiled sections matched byte for byte. These tests cover selected inputs and memory effects, without proving equivalence on every path.

## Build and test locally

Use Python 3.10 or newer. **windows/Explore-Inventory.cmd** builds the lab and CSV in the build folder using the configured disc folder. **windows/Test-Inventory.cmd** needs Clang with MIPS support and LLD as described in **FIRST-MATCHES.md**. The source package contains no disc images. For a different disc folder, run the following in the repository root. Omit --compare if you only have the English input.

~~~powershell
python tools/inventory.py "D:\Discs" --compare
python tools/test_inventory.py "D:\Discs"
node tools/test_inventory_panel.js
~~~

The optional Node 18+ test uses the generated HTML and the original instruction results saved by the Python test. It checks 192 loadouts, all 1,056 combinations of 176 gear records and six profiles, and simulated controls for all 256 cards. It does not check visual layout.

## Reference checks

The PlayStation [weapon and ammo list](https://w.atwiki.jp/shinmegamitensei1/pages/578.html), [body armor](https://w.atwiki.jp/shinmegamitensei1/pages/580.html), [armor resistances](https://w.atwiki.jp/shinmegamitensei1/pages/583.html) and [consumable item notes](https://w.atwiki.jp/shinmegamitensei1/pages/584.html) helped identify labels and cross-check interpretations. Numeric fields come from the local game data.
