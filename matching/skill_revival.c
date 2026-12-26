typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern void add_status_bits(int slot, int mask);
extern void deactivate(int slot);
extern int eligible(int i);
extern void fall(int slot);
extern void fill_hp(int i);
extern void fill_mp(int i);
extern int formation(int position);
extern int full_hp(int slot);
extern int full_mp(int slot);
extern int hp_percent(int slot, int percent);
extern int incapacitated(int i);
extern void mask_status(int slot, int mask);
extern int mp_to_max(int i, int delta);
extern int random_byte(void);
extern int record_id(int i);
extern void remember(int id);
extern void remove_from_formation(int slot);
extern void set_hp(int i, int v);
extern void set_mp(int i, int v);
extern int status(int i);

void revive_partial(Action *hit) {
    int target = hit->target;
    if ((status(target) & 0xc000) == 0x4000) {
        if (random_byte() & 31) {
            mask_status(target, 256);
            fill_hp(target);
            hp_percent(target, -75);
            remember((short)record_id(target));
            hit->message = 229;
            if (target >= 16)
                hit->message = 230;
        } else {
            hit->message = 149;
            add_status_bits(target, 0x8000);
        }
        hit->result = 1;
    } else
        hit->result = 0;
}

void revive_full(Action *hit) {
    int target = hit->target;
    u16 flags = status(target);
    if (flags & 0xc000) {
        hit->result = 1;
        if ((flags & 0x8000) && !(random_byte() & 63)) {
            hit->message = 149;
            add_status_bits(target, 0x8000);
            if (target >= 4 && target < 16) {
                int id = record_id(target);
                if ((u16)(id-32) >= 3 && (u16)id != 139) {
                    remove_from_formation(target);
                    deactivate(target);
                }
            }
        } else {
            mask_status(target, 256);
            fill_hp(target);
            remember((short)record_id(target));
            hit->message = 229;
            if (target >= 16)
                hit->message = 230;
        }
    } else
        hit->result = 0;
}

/* Spend the caster only when at least one resource changed. */
void sacrifice_restore(Action *hit) {
    int actor = hit->source;
    int i, slot, count = 0;
    if (actor >= 16) {
        for (i = 16; i < 24; i++) {
            if (eligible(i)) {
                if (!full_hp(i)) {
                    fill_hp(i);
                    count++;
                }
                if (!full_mp(i)) {
                    fill_mp(i);
                    count++;
                }
            }
        }
    } else {
        for (i = 0; i < 6; i++) {
            slot = formation(i);
            if (slot >= 0 && !incapacitated(slot)) {
                if (!full_hp(slot)) {
                    fill_hp(slot);
                    count++;
                }
                if (!full_mp(slot)) {
                    fill_mp(slot);
                    count++;
                }
            }
        }
    }
    if (count) {
        hit->message = 217;
        if (actor >= 16)
            hit->message = 218;
        add_status_bits(actor, 0x4000);
        set_hp(actor, 0);
        set_mp(actor, 0);
        remember((short)record_id(actor));
        if (actor >= 4 && actor < 16)
            fall(actor);
        hit->result = 1;
    } else
        hit->result = 0;
}

void give_mp(Action *hit) {
    int target = hit->target, actor = hit->source;
    if (!incapacitated(target) && !full_mp(target)) {
        mp_to_max(target, 10);
        hit->result = 1;
        remember((short)record_id(actor));
    } else
        hit->result = 0;
}
