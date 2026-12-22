"""Editorial English search labels and resident 16-bit glyph mappings."""
import struct
DEMONS=dict(enumerate((
    'Vishnu|Indra|Fudo Myoo|Odin|Arahabaki|Loki|'
    'Lakshmi|Kikuri-Hime|Sarasvati|Kushinada-Hime|Ame-no-Uzume|'
    'Asura Lord|Shiva|Mahakala|Seiten Taisei|Indrajit|Yama|Ravana|Agni|'
    'Bishamonten|Nio|Take-Mikazuchi|Hinokagutsuchi|Jikokuten|Koumokuten|Zouchouten|Nagasunehiko|Take-Minakata|Omononushi|Kotoshironushi|Hitokotonushi|'
    'Michael|Gabriel|Raphael|Uriel|Cherub|Throne|Dominion|Virtue|Power|Archangel|Angel|'
    'Ananta|Maya|Baekryong|Vritra|Ganga|Coatlicue|Garuda|Yatagarasu|Phoenix|Jatayu|Houou|'
    'Barong|Chimera|Narasimha|Nandi|Genbu|Kirin|Pabilsag|Hakutaku|Unicorn|'
    'Salamander|Undine|Sylph|Gnome|Flaemis|Aquans|Aeros|Erthys|'
    'Kali|Hariti|Rangda|Scylla|Dakini|Gorgon|Taraka|Lamia|'
    'Hanuman|Ganesha|Kinnara|Tengu|Choronzon|Onkot|Loa|Watcher|Isora|Apsaras|Kinnari|'
    'Vampire|Succubus|Incubus|Ni Charon|Chulchul|Lilim|Nightmare|Kyaku|Imp|'
    'Oberon|Senko|Cu Chulainn|Tam Lin|Troll|Senri|Hobgoblin|Elf|Kelpie|Rusalka|Gandharva|Dryad|Jack-o’-Lantern|Jack Frost|Goblin|Pixie|'
    'Flauros|Fleurety|Abaddon|Samael|Marchosias|Ose|Decarabia|Leonard|Orobas|Sitri|Berith|Forneus|Gamigin|Andras|'
    'Pendragon|Yamata-no-Orochi|Itzamna|Quetzalcoatl|Yurlungur|Naga Raja|Siren|Badb Catha|Kokakucho|Harpy|'
    'Griffin|Cerberus|Rakcharango|Orthrus|Tammuz|Stonka|Nekomata|Tangie|Cu Sith|Sanki|'
    'Yaksha|Nata Taishi|Mezuki|Gozuki|Yakshini|Spartoi|Shuten-Doji|Turdak|Ibaraki-Doji|Purski|Momunofu|Bogle|Azumi|'
    'Atlas|Giant|Sarutahiko|Kwancha|Dwarf|Bucca-Boo|Tsuchigumo|Fachan|Kobold|Knocker|Brownie|'
    'Werewolf|Werecat|Weredog|Scanner|Magus|Temple Knight|Zealot|Assassin|Dark Priest|Onijoro|Fallen Monk|Execution Rider|Kamikaze|'
    'Taotie|Orcus|Tezcatlipoca|Mishaguji|Beelzebub|Mara|Baal|Dagon|Arioch|'
    'Fafnir|Serpent|Basilisk|Wyvern|Wyrm|Cockatrice|Worm|Hraesvelgr|Gurr|Fury|Fukei|'
    'Fenrir|Kraken|Manticore|Tamamo|Atsuyu|Nue|Girimekhala|Cyclops|Rakshasa|Barbegazi|Rake|Wendigo|Orc|Donko|Gremlin|'
    'Lich|Vetala|Sanni Yaka|Sawobaku|Bei Guo|Man-Eater|Ghoul|Oshichi|Preta|'
    'Legion|Phantom|Larvae|Pisaca|Lemures|Shade|Ghost|Corpse|Zombie Soldier|Bodyconian|Zombie Cop|Obatarion|Lady Zombie|Zombie|'
    'Backbeard|Black Ooze|Slime|Mouryou|Yakuza|Punk|T95D|T95C/P|T93G|Bit Ball|Bigfoot|Kugutsu|Empty record|'
    'Orias|Amano-Sakugami|Douman|Gotou|Thor|Red Phantom|Blue Phantom|Take-Minakata|Arachne|Belial|Nebiros|Security System|Kazfiel|Haniel|Yama|Nio|Ladon|Echidna|'
    'Vishnu|Ravana|Indrajit|Gabriel|Uriel|Raphael|Arioch|Astaroth|Surt|Law Hero|Chaos Hero|Lilith|Beelzebub|Michael|Asura Lord|Zenki|Goki|David|Pale Rider|Daisoujou'
).split('|')))
RACES='Deity Goddess Tenma Kishin Seraph Divine Dragon Avian Avatar Holy Element Femme Yoma Night Fairy Fallen Snake Flight Beast Fury Brute Jirae Therian Messian Gaian Vile Tyrant Drake Raptor Wilder Jaki Haunt Spirit Undead Foul Machine Dog Superhuman Special Unassigned'.split()
RACES_JP='魔神 女神 天魔 鬼神 セラフ 天使 龍神 霊鳥 神獣 聖獣 精霊 鬼女 妖魔 夜魔 妖精 堕天使 龍王 妖鳥 魔獣 闘鬼 妖鬼 地霊 獣人 メシア教徒 ガイア教徒 邪神 魔王 邪龍 凶鳥 妖獣 邪鬼 幽鬼 悪霊 屍鬼 外道 マシン イヌ 超人 — —'.split()
SKILLS=(
    'Agi|Agilao|Maragi|Maragion|Bufu|Bufula|Mabufu|Mabufula|Zio|Zionga|'
    'Mazio|Mazionga|Zan|Zanma|Mazan|Mazanma|Tentarafoo|Rimudora|Megido|Megidolaon|'
    'Matrappo|Hama|Mahama|Mudo|Mudoon|Dormina|Shibaboo|Pulinpa|Hapilma|Marin Karin|'
    'Makajama|Makatranda|Tarunda|Rakunda|Sukunda|Tarukaja|Rakukaja|Sukukaja|Makakaja|Tetraja|'
    'Makarakarn|Tetrakarn|Dia|Diarama|Diarahan|Media|Mediarahan|Patra|Penpatra|Posumudi|'
    'Paraladi|Petradi|Recarm|Samarecarm|Recarmdra|Makatora|Mapper|Traesto|Traport|Trafuri|'
    'Estoma|Sabbatma|Sabbatmaon|Necroman|Paralysis Eye|Stone Eye|Road to Death|Blood Steal|Curse of Baal|Sexy Dance|'
    'Happy Step|Song of Joy|Lullaby|Panic Voice|Bind Voice|Demon Kiss I|Demon Kiss II|Devil Smile|Fire Breath|Ice Breath|'
    'Poison Gas Breath|Fog Breath|Fireball|Lightning|Death Touch|Water Wall|Fire Wall|Bite|Poison Bite|Paralysis Bite|'
    'Stone Bite|Charm Bite|Scratch|Poison Scratch|Paralysis Scratch|Poison Needle|Paralysis Needle|Wing Beat|Hundred Needles|Body Slam|'
    'Coil|Rampage|Crush|Fatal Strike|Tail|Critical'
).split('|')+['Reserved']*9+['Guard','Flee','Call Allies']
COLUMNS='Sword Gun Fire Ice Electricity Force Nerve Almighty Expel Death Mind Bind Charge Technique Needle Bypass'.split()
GLYPHS={}
GLYPHS.update({i+82:c for i,c in enumerate('ーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンヴガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポァィゥェォャュョッ')})
GLYPHS.update({i+1:c for i,c in enumerate('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん')})
GLYPHS.update({i+272:c for i,c in enumerate('死呪幸歌子守毒電撃水壁炎噛麻痺石化魅惑引')})
GLYPHS.update({51: 'げ', 53: 'ざ', 54: 'じ', 63: 'ば', 64: 'び', 69: 'ぴ', 78: 'ゃ', 79: 'ゅ', 80: 'ょ', 81: 'っ', 206: '・', 194: 'T', 173: '9', 169: '5', 178: 'D', 177: 'C', 190: 'P', 167: '3', 181: 'G', 310: '/', 311: '赤', 312: '青', 237: '魔', 261: '悪', 267: '体', 293: '針', 294: '羽', 295: '九', 296: '十', 297: '当', 298: '巻', 299: '暴', 300: '押', 301: '潰', 302: '必', 303: '殺', 304: '会', 305: '心', 306: '逃', 307: '仲', 308: '間', 309: '呼', 264: '道', 49: 'ぎ'})
def read_label(mem,table,index):
    addr=struct.unpack_from('<I',mem,table+4*index)[0]-0x80000000
    if not 0xa300c<=addr<table or addr%2:raise ValueError('Label pointer')
    chars=[]
    for j in range(32):
        x=struct.unpack_from('<H',mem,addr+2*j)[0]
        if not x:return ''.join(chars)
        chars.append(GLYPHS.get(x,f'[{x:03X}]'))
    raise ValueError('Missing label terminator')
if len(SKILLS)!=118 or len(RACES)!=40 or len(RACES_JP)!=40 or set(DEMONS)!=set(range(294)):
    raise ValueError('Missing search label')
