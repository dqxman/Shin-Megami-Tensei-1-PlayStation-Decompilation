typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern void add_battle_flags(int flags);
extern void add_status_bits(int slot, int mask);
extern void adjust_count(int delta);
extern int adjust_speed(int, int);
extern int alignment_band(int slot);
extern int change_base_stat();
extern void deactivate(int slot);
extern void grant_barrier(Action *, short, int);
extern int group_effects(int slot);
extern int group_living(int group);
extern int level(int i);
extern int living_enemies(void);
extern void mask_party_effects(int mask);
extern void message_item(int id);
extern int normalize_base_stat();
extern int party_effects(void);
extern int random_byte(void);
extern int record_id(int i);
extern void reinforce(int slot, int count);
extern void remember(int id);
extern int restore_hp(int, int);
extern void set_command(int slot, int action);
extern void set_effect(int effect);
extern void set_level(int i, int v);
extern void set_status(int i, int v);
extern void set_xp(int i, int xp);
extern int special_enemy(void);
extern int status(int i);
extern int threshold(int level);
extern int two_groups(void);

/* The original passes two or three registers to the stat helpers.
   All six valid indices overwrite the unused fallback register. */
void level_drain(Action *hit) {
    int value;
    int target = hit->target;
    if (group_effects(target) & 4) {
        hit->message = 339;
        if (target < 16)
            hit->message = 340;
    } else if (status(target) & 0x3000) {
        if (target < 4) {
            int effects = party_effects();
            int next, best, highest, i;
            if (effects & 12) {
                int item = -1;
                value = alignment_band(target);
                if ((effects & 4) && value == 2) {
                    mask_party_effects(0xfffb);
                    item = 219;
                }
                if ((effects & 8) && item < 0 && value == 0) {
                    mask_party_effects(0xfff7);
                    item = 220;
                }
                if (item >= 0) {
                    message_item(item);
                    hit->message = 312;
                    return;
                }
            }
            next = (short)level(target) - 1;
            if (next > 0) {
                set_level(target, next);
                set_xp(target, threshold(next));
                highest = best = 0;
                for (i = 0; i < 6; i++) {
                    value = normalize_base_stat(target, i);
                    if (highest < value) {
                        highest = value;
                        best = i;
                    }
                }
                change_base_stat(target, best, -1);
                remember((short)record_id(target));
                hit->message = 281;
                set_effect(65535);
            }
        }
    } else if (target < 4 || !special_enemy()) {
        add_status_bits(target, 0x1000);
    }
}

void special_lower_speed(Action *hit) {
    adjust_speed(hit->target, -1);
}

void absorb_damage(Action *hit) {
    if (group_effects(hit->target) & 4) {
        hit->message = 339;
        if (hit->target < 16)
            hit->message = 340;
    } else
        restore_hp(hit->source, hit->damage);
}

void barrier_eight(Action *hit) {
    grant_barrier(hit, 8, -1);
}

void barrier_sixteen(Action *hit) {
    grant_barrier(hit, 16, -1);
}

void special_guard(Action *hit) {
    set_command(hit->source, 9);
}

void sacrifice_enemy(Action *hit) {
    int actor = hit->source;
    deactivate(actor);
    set_status(actor, 0x4000);
    adjust_count(-1);
    if (!living_enemies())
        add_battle_flags(0x200);
}

void call_ally(Action *hit) {
    if (hit->source >= 16 && (random_byte() & 7)) {
        int count = group_living(hit->source < 20 ? 16 : 20);
        int max = two_groups() ? 4 : 8;
        if (count < max) {
            reinforce(hit->source, 1);
            remember((short)record_id(hit->source));
            hit->message = 313;
            return;
        }
    }
    hit->result = 0;
    hit->message = 284;
}
