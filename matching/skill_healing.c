typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern int formation(int position);
extern int full_hp(int slot);
extern int incapacitated(int i);
extern int intelligence(int i);
extern int luck(int i);
extern int magic(int i);
extern void mask_status(int slot, int mask);
extern int present(int i);
extern int random_byte(void);
extern int record_id(int i);
extern void remember(int id);
extern int rounded_div(int value, int d);
extern int skill_effect(int id);
extern int status(int i);

extern u8 *party;

int restore_hp(int slot, int amount) {
    u8 *p = party + 124 * slot;
    *(short *)(p+22) += amount;
    if (*(short *)(p+22) > *(short *)(p+24))
        *(short *)(p+22) = *(short *)(p+24);
    return *(short *)(p+22);
}

int healing_amount(Action *hit, int shift) {
    int amount;
    if (shift != -1) {
        int actor = hit->source;
        int value = (u16)luck(hit->target) / 4;
        value += rounded_div((u16)magic(actor), 2);
        value += rounded_div((u16)intelligence(actor), 4);
        amount = ((value * 2) << shift) + (random_byte() & 7);
    } else
        amount = 999;
    return amount;
}

void heal_target(Action *hit, int shift) {
    int target = hit->target;
    if (!incapacitated(target)) {
        remember((short)record_id(target));
        if (!full_hp(target)) {
            restore_hp(target, healing_amount(hit, shift));
            hit->result = 1;
            return;
        }
    }
    hit->result = 0;
}

void heal_light(Action *hit) {
    heal_target(hit, 0);
}

void heal_strong(Action *hit) {
    heal_target(hit, 2);
}

void heal_max(Action *hit) {
    heal_target(hit, -1);
}

void heal_group(Action *hit, int shift) {
    Action one = *hit;
    int i, count = 0;
    if (hit->source >= 16) {
        for (i = 16; i < 24; i++) {
            if (present(i)) {
                one.target = i;
                heal_target(&one, shift);
                if (one.result)
                    count++;
            }
        }
    } else {
        for (i = 0; i < 6; i++) {
            one.target = formation(i);
            if (one.target >= 0) {
                heal_target(&one, shift);
                if (one.result)
                    count++;
            }
        }
    }
    if (!count)
        hit->result = 0;
}

void group_heal_light(Action *hit) {
    heal_group(hit, 0);
}

void group_heal_strong(Action *hit) {
    heal_group(hit, 2);
}

void cure_target(Action *hit, int id) {
    short mask = skill_effect(id);
    int target = hit->target;
    if (!incapacitated(target)) {
        remember((short)record_id(target));
        {
            u16 flags = status(target);
            if ((u16)(flags & mask)) {
                mask_status(target, (u16)~mask);
                hit->result = 1;
                return;
            }
        }
    }
    hit->result = 0;
}

void cure_47(Action *hit) {
    cure_target(hit, 47);
}

void cure_49(Action *hit) {
    cure_target(hit, 49);
}

void cure_50(Action *hit) {
    cure_target(hit, 50);
}

void cure_51(Action *hit) {
    cure_target(hit, 51);
}

void group_cure(Action *hit) {
    Action one = *hit;
    int i, count = 0;
    if (hit->source >= 16) {
        for (i = 16; i < 24; i++) {
            if (present(i)) {
                one.target = i;
                cure_target(&one, 47);
                if (one.result)
                    count++;
            }
        }
    } else {
        for (i = 0; i < 6; i++) {
            one.target = formation(i);
            if (one.target >= 0) {
                cure_target(&one, 47);
                if (one.result)
                    count++;
            }
        }
    }
    if (!count)
        hit->result = 0;
}
