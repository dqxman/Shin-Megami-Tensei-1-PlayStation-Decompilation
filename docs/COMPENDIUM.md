> Historical results. See [the current matching checkpoint](MATCHING.md) for exact counts. Run commands from the repository root after [configuring the disc folder](../README.md#windows-shortcuts).

# SMT I for PlayStation | Demon compendium

Open **SMT1-Demon-Compendium.html** in a browser. It works offline. This release uses English v1.1 for all numeric data and retains the Japanese resident names. Spelling in the English translation may differ from the editorial labels used for search. The glossary supplies English names and Japanese race labels. The generator decodes the Japanese demon and skill names from their pointers.

## Three things to try

1. Search for **113** or **ピクシー**. Pixie is a level 2 Fairy with 15 HP and 16 MP. Select **Dia** on her card to see other records whose text includes that skill name. A text search also finds longer names such as Diarama.
2. Reset and select **Try enemy AI**. At roll 224 Pixie selects Dia, then falls back to a basic attack if nobody needs healing. Check **Injured ally** to see her keep the spell. The compendium shows all three slots, including Zionga, which has no initial selections across the 256 possible rolls of this routine.
3. Search for **Vishnu**. Compare the two records by ID. The encounter filter covers 182 IDs across 56 rows. Finding an ID in a row does not establish that the row is used in a particular area.

## Rebuild

Run **windows/Explore-Compendium.cmd** to rebuild the HTML and three CSV files in build. Run **windows/Test-Compendium.cmd** for the new C checks. Both default to the configured disc folder. Python 3.10 or later is required. C tests use Clang and MIPS-enabled LLD as described in FIRST-MATCHES.md. For another location use PowerShell and replace the example folder.

```powershell
python tools/compendium.py "D:\MyDiscs" --compare
python tools/test_compendium.py "D:\MyDiscs"
node tools/test_compendium_panel.js
```

Omit --compare if only the English disc is present. The last command uses Node 18 or later to exercise the exported scripts with simulated page elements. No network connection or installed game is needed to open the standalone HTML.

## How to read the tables

| File | Contents |
|---|---|
| demons.csv | IDs 0–293. The game loops over 294 records at 0x800A5EDC with a 26-byte stride. Empty slot 255 stays in the CSV for indexing. The browser shows 293 populated records, including variants. |
| skills.csv | 118 slots keyed by decimal ID. IDs 106–114 are reserved in the tested enemy selection path. The raw power and target fields depend on the skill handler. |
| extra-labels.csv | Name pointers 294–309. These have no corresponding records in the 294-slot stat table. |

IDs 291–293 display as Fiends. The CSV preserves the underlying class 0, labeled Deity. ID 265 uses an all-zero resistance row that needs in-game confirmation. The alignment band uses the initial byte, with Neutral starting at 112 and Chaos at 144.

Resistance codes are read high nibble first from the eight-byte rows at 0x800A9034. Code 0 blocks, 1–8 scale by eighths, and 9–12 scale from 150% to 300% in 50-point steps. Codes 13, 14 and 15 indicate half reflection, reflection and absorption. Battle-specific handlers can alter these outcomes. The attack count field reports possible table results. Special value 0x8000 is left uninterpreted.

## Evidence and limits

The loop at 0x8006BDB0 uses a limit of 0x126. Demon, skill and class pointer tables begin at 0x800A3F20, 0x800A5B18 and 0x800A5E3C. The skill parameters start at 0x800A9554. The comparison checked the reviewed code ranges and data regions on the English and Japanese discs. This does not establish that the on-screen translations match.

The new tests compare 27 C routines with original MIPS execution over 13,708 paired cases. They cover pointer lookups, record fields, derived stats and attack counts. The relocated test build produced no new byte-identical matches. Cumulative totals are 140 C reconstructions, 173,507 paired cases and six exact matches spanning 64 bytes. This is research tooling. No game image, executable, playable build or whole-game progress upload is included.

## Reference checks

- [Stat labels and sample records](https://ore-game.com/dds1/en/devil/)
- [PlayStation affinity order](https://w.atwiki.jp/shinmegamitensei1/pages/568.html)
- [PlayStation demon list](https://w.atwiki.jp/shinmegamitensei1/pages/569.html)
- [PlayStation skill names](https://w.atwiki.jp/shinmegamitensei1/pages/573.html)
- [Fiend classification](https://w.atwiki.jp/shinmegamitensei1/pages/564.html)
