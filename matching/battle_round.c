/* OV0. Command selection, group visibility and round effects. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define S(p, n) (*(short *)((p) + (n)))
#define H(p, n) (*(u16 *)((p) + (n)))
#define PTR(p, n) (*(u8 **)((p) + (n)))
extern u8 *party, *work;
extern int eligible(int), battle_position(int), can_select(int), enabled(int);
extern void show_group(u8 *, int);

void next_actor(short *slot, short *position) {
    int empty = -1;
    do {
        ++*position;
        if (*position >= 6)
            return;
        *slot = battle_position(*position);
    } while (*slot == empty || !can_select(*slot) || !(short)enabled(*slot));
}

void previous_actor(short *slot, short *position) {
    do {
        --*position;
        if (*position < 0)
            return;
        *slot = battle_position(*position);
    } while (*slot == -1 || !can_select(*slot) || !(short)enabled(*slot));
}

int both_groups_alive(void) {
    short i, left = 0, right = 0;
    for (i = 0; i < 4; i++)
        if (eligible(16 + i))
            left++;
    for (i = 0; i < 4; i++)
        if (eligible(20 + i))
            right++;
    if (!left || !right)
        return 0;
    return 1;
}

void hide_empty_groups(u8 *context) {
    short i, left = 0, right = 0;
    u8 *display = PTR(context, 52);
    for (i = 0; i < 4; i++)
        if (eligible(16 + i))
            left++;
    for (i = 0; i < 4; i++)
        if (eligible(20 + i))
            right++;
    if (!left)
        show_group(PTR(display, 4), 0);
    if (!right)
        show_group(PTR(display, 8), 0);
}

extern void release(void *);

void release_battle_work(void) {
    u8 *p = work;
    if (p) {
        release(p);
        work = 0;
    }
    work = 0;
}

extern int party_effects(void), alignment_band(int), get_effect(void);
extern void mask_status(int, int), message_item(int), set_party_effects(int);

int consume_protection(int slot) {
    int effects, band, effect;
    if (slot >= 16)
        return 0;
    effects = party_effects();
    band = alignment_band(slot);
    effect = get_effect();
    if ((effects & 2) && band == 2) {
        effects &= 0xfffd;
        band = 218;
    } else if ((effects & 8) && band == 0) {
        effects &= 0xfff7;
        band = 220;
    } else if ((effects & 32) && (effect & 0xc000)) {
        effects &= 0xffdf;
        band = 222;
        mask_status(slot, 0xc000);
        mask_status(slot, 256);
    } else {
        return 0;
    }
    message_item(band);
    set_party_effects((u16)effects);
    return 1;
}

extern int present(int), record_id(int), learned(int, int);
extern void adjust_alignment(int, int);

void alignment_for_duplicate(int id) {
    int i;
    for (i = 4; i < 16; i++)
        if (present(i) && (short)record_id(i) == id) {
            adjust_alignment(0, 25);
            break;
        }
}

int usable_skill(int slot, int index) {
    int skill = learned(slot, index);
    int id = (u8)skill;
    if (id != 255 && (u8)(skill - 64) < 42)
        return id;
    return -1;
}

int usable_skill_count(int slot) {
    int i, count = 0;
    if (slot < 4)
        return -1;
    for (i = 0; i < 3; i++)
        if (usable_skill(slot, i) >= 0)
            count++;
    return count;
}

extern int special_enemy(void);

int enemy_music(void) {
    if ((short)record_id(16) >= 291)
        return 27;
    if (special_enemy())
        return 19;
    return 12;
}
