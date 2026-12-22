"""Working English labels by resident item ID and additional PS1 glyphs."""
from glossary import GLYPHS
CHARS={**GLYPHS}
for a,chars in [
 (0xa4,'0123456789'),(0xaf,'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
 (0xee,'神'),(0xf0,'天鬼使龍霊'),(0xf7,'聖精妖'),(0xfd,'地'),(0x102,'王'),(0x10c,'剣'),
 (0x139,'練気風雷火草薙布都御叢雲'),
 (0x145,'模造刀無銘三節棍備前短'),(0x150,'虎鉄巴長日月太光小紅蓮船独鈷杵七'),
 (0x160,'星飛行菊冥土産首刈尾沼矛八束覇府'),(0x170,'破鐘浄扇将門倶利伽羅砲黄金銃国友'),
 (0x180,'通常弾経丸銀力封閃闇角帽喰兜立知'),(0x190,'恵輪緊箍導士影紐諏訪法性鎧衣漆黒'),
 (0x1a0,'白篭手武者具足傷薬牛丹宝玉反魂香'),(0x1b2,'速運返矢獄秘孔阿修拳旋餓米蟲'),
 (0x1c0,'皿煙幕免罪符弥陀数珠鈴脇見壷如来'),(0x1d0,'像偽亀甲蛸笛爪牙四札')]:
    CHARS.update({a+j:c for j,c in enumerate(chars)})
NAMES=[]
def group(start,labels):
    if len(NAMES)!=start:raise ValueError((len(NAMES),start))
    NAMES.extend(labels.split('|'))
group(0,'Attack Knife|Machete|Tonfa|Spike Rod|Imitation Sword|Nameless Katana|Blue Dragon Blade|Scorpion Whip|Battle Hammer|Three-Section Staff|Bizen Dagger|Chainsaw|Athame Knife|Gladius|Kotetsu|Tomoe Naginata')
group(16,'Crescent Blade|Short Sword of Light|Guillotine Axe|Crimson Whip|Bizen Osafune|Thunder Whip|Lance of Curses|Kamudo Sword|Plasma Sword|Kusanagi|Brionac|Vajra|Serpent Sword|Futsunomitama|Sonic Blade|Claiomh Solais')
group(32,'Seven Star Sword|Flying Vajra|Kikusui Blade|Nihil Sword|Parting Gift|Gae Bolg|Muramasa|Deathbringer|Head-Hunting Spoon|Nine-Tail Whip|Sword of Ki|Ame-no-Nuboko|Yatsuka Sword|Valhalla Sword|Conqueror Sword|Nether Moon')
group(48,'Angel Trumpet|Luna Blade|Death Bell|Purifying Fan|Lotus Wand|Longinus|Sol Blade|Stradivarius|Ame-no-Murakumo|Wind God Sword|Thunder God Sword|Fire Dragon Sword|Heavenly Sword|Masakado Blade|Kurikara Sword|Hinokagutsuchi')
group(64,'New Nambu|Beretta 92F|MP5|M16|SPAS-12|M249 Minimi|Browning M2|Pauza P50|Ogre Thunder Cannon|Golden Gun|Giga Smasher|Kunitomo Gun|M134 Minigun|Railgun|Megido Fire|Peacemaker')
group(80,'Standard Ammo|Shot Shell|Poison Needle Ammo|Nerve Ammo|Cursed Ammo|Holy Ammo|Silver Ammo|Uranium Ammo|Plutonium Ammo|Magic Ammo|Medusa Ammo|Seal Ammo|Flash Ammo|Happy Shot|Light Ammo|Dark Ammo')
group(96,'Headgear|Full Helm|Fritz Helm|Metal Crown|Dullahan Helm|Pointed Hat|Dark Crown|Ogre Eater Helm|Spirit Crest|Dragon Helm|Crimson Helm|Wisdom Ring|Masquerade|Restraining Band|Hermes Helm|Panzer Helm|Jagd Helm|Sturm Helm|Mage Mask|Moonshadow Cord|Suwa Hossho|Jesus Helm|Tenma Helm|Masakado Helm')
group(120,'Survival Vest|Kevlar Vest|Fire Guard|Thunder Guard|High-Leg Armor|Butterfly Dress|Italian Armor|Tetra Jammer|Conqueror Armor|Robe of Law|Dragon Mail|Crimson Armor|Devil Corset|Jet Black Armor|Powered Suit|White Demon Armor|Panzer Suit|Jagd Armor|Sturm Suit|Earth Mail|Agama Suit|Jesus Armor|Tenma Armor|Masakado Armor')
group(144,'Leather Gloves|Rivet Knuckles|Kaiser Knuckles|Gauntlets|Cyber Arm|Iron Claw|Atlas Gauntlets|Kishin Gauntlets|Draupnir|Crimson Gauntlets|Panzer Fist|Jagd Gloves|Sturm Gloves|Jesus Gloves|Tenma Gauntlets|Masakado Gauntlets')
group(160,'Leather Boots|Combat Boots|Rider Boots|Jet Boots|Sky Heels|Metal Boots|Dancing Heels|Dragon Boots|Warrior Greaves|Crimson Greaves|Panzer Legs|Jagd Legs|Sturm Legs|Jesus Legs|Tenma Greaves|Masakado Greaves')
group(176,'Medicine|Bezoar Pill|Magic Stone|Muscle Drink|Bead|Hiranya|Dis-Poison|Dis-Paralyze|Dis-Stone|Soma|Golden Pill|Balm of Life|Thermos|Strength Incense|Intelligence Incense|Magic Incense|Vitality Incense|Agility Incense|Luck Incense')
group(195,'Fire Bottle|Hand Grenade|Stinger|Dragon ATM|Poison Bottle|Agilao Stone|Maragi Stone|Zionga Stone|Mazio Stone|Mabufu Stone|Holy Water|Soul Return|Exorcism Arrow|Hell Orb|Charm|Poison Arrow|Pressure Point Needle|Angel Hair|Fist of Asura|Pentagram|Hungry Ghost Rice|Poison Dish|Smoke Bomb|Indulgence|Amida Beads|Rosary|Amulet|Talisman|Demon-Sealing Bell|Core Shield|Gazing Jar|Fortune Slip|Buddha Statue')
group(228,'Garnet|Amethyst|Aquamarine|Diamond|Emerald|Pearl|Ruby|Onyx|Sapphire|Opal|Topaz|Turquoise')
group(240,'ID Card|Angel Ring|Forged ID Card|Bar Matches|Golden Apple|Memory Board|Tortoise Bell|Octopus Flute|Surtr Claw|Astaroth Feather|Arioch Fang|Devil Ring|Belial Jar|Four Gates Orb|Cash Bundle|100 Cash Bundles')
assert len(NAMES)==256
def label(mem,i):
    from struct import unpack_from
    a=unpack_from('<I',mem,0xa51a8+i*4)[0]-0x80000000
    if not 0xa43f8<=a<0xa51a8 or a%2:raise ValueError((i,a))
    out=[]
    for j in range(32):
        v=unpack_from('<H',mem,a+j*2)[0]
        if not v:return ''.join(out)
        out.append(CHARS[v])
    raise ValueError('Unterminated item label')
