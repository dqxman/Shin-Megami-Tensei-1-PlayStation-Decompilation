typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, index, reserved, damage; } Action;
extern void add_battle_flags(int flags);
extern void add_party_effects(int mask);
extern int alignment_band(int slot);
extern int battle_flags(void);
extern int eligible(int i);
extern void fill_hp(int i);
extern void fill_mp(int i);
extern int formation(int position);
extern int full_hp(int slot);
extern int full_mp(int slot);
extern int hp(int i);
extern int hp_to_max(int i, int delta);
extern int incapacitated(int i);
extern int level(int i);
extern void mask_status(int slot, int mask);
extern int mp(int i);
extern int party_effects(void);
extern int random_byte(void);
extern int record_id(int i);
extern void remember(int id);
extern int rounded_div(int value, int d);
extern void set_hp(int i, int v);
extern void set_mp(int i, int v);
extern void set_status(int i, int v);
extern int special_enemy(void);
extern int status(int i);

/* Losing HP on the other side of the alignment check does not count
   toward success. Only an actual heal or cure does. */
void alignment_item(Action *hit, int band) {
    int changed = 0;
    int i;
    for (i = 0; i < 6; i++) {
        int slot = formation(i);
        if (slot < 0 || incapacitated(slot))
            continue;
        if (alignment_band(slot) == band) {
            if (!full_hp(slot)) {
                fill_hp(slot);
                changed++;
            }
            if (status(slot) & 0x38ff) {
                mask_status(slot, 0xc700);
                changed++;
            }
        } else
            set_hp(slot, rounded_div((short)hp(slot), 2));
    }
    if (!changed)
        hit->result = 0;
}

void alignment_low_item(Action *hit) {
    alignment_item(hit, 0);
}

void alignment_high_item(Action *hit) {
    alignment_item(hit, 2);
}

void party_item_effect(Action *hit, short mask, int message) {
    u16 flags = party_effects();
    if ((u16)(flags & mask))
        hit->message = 150;
    else {
        add_party_effects((u16)mask);
        hit->message = message;
    }
}

void defeat_first_enemy(Action *hit) {
    int slot = 16;
    int i;
    if (!special_enemy()) {
        for (i = 0; i < 8; i++, slot++) {
            if (eligible(slot)) {
                set_status(slot, (status(slot) & 0x8000) | 0x4000);
                set_hp(slot, 0);
                set_mp(slot, 0);
                remember((short)record_id(slot));
                return;
            }
        }
    }
    hit->result = 0;
}

void random_item_effect(Action *hit) {
    int target = hit->target;
    if (!incapacitated(target)) {
        u16 roll = random_byte();
        if (roll < 16) {
            int changed = 0;
            if (!full_hp(target)) {
                fill_hp(target);
                changed++;
            }
            if (!full_mp(target)) {
                fill_mp(target);
                changed++;
            }
            if (!changed)
                hit->result = 0;
        } else if (roll < 80) {
            if (!full_hp(target))
                hp_to_max(target, (short)level(target));
            else
                hit->result = 0;
        } else if (roll < 176) {
            /* No change. The dispatcher keeps its initial success flag. */
        } else if (roll < 240) {
            set_hp(target, (short)hp(target)/4 + 1);
        } else {
            set_hp(target, (short)hp(target)/8 + 1);
            if (!target)
                set_mp(target, (short)mp(target)/8);
            else
                set_mp(target, (short)mp(target)/8 + 1);
        }
    } else
        hit->result = 0;
}

void end_battle_item(Action *hit) {
    if (!special_enemy() && !(battle_flags() & 0x100))
        add_battle_flags(0x200);
    else
        hit->result = 0;
}
