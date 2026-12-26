typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern void add_group_effects(int slot, int mask);
extern int adjust_attack(int, int);
extern int adjust_defense(int, int);
extern int adjust_magic(int, int);
extern int adjust_speed(int, int);
extern int group_effects(int slot);
extern int max_mp(int i);
extern int mp(int i);
extern int mp_to_max(int i, int delta);
extern int record_id(int i);
extern void remember(int id);

typedef void (*Handler)(Action *);
extern Handler const skill_handlers[], special_handlers[];

/* Normal IDs are biased by 31. The special caller already supplies an index. */
void execute_skill(Action *hit, int id) {
    id -= 31;
    if (id >= 0) {
        hit->message = -1;
        hit->result = 1;
        skill_handlers[id](hit);
    }
}

void special_skill(int *packet, int index) {
    Action *hit = (Action *)packet;
    hit->message = -1;
    hit->result = 1;
    special_handlers[index](hit);
}

void drain_mp(Action *hit) {
    if (!(short)max_mp(hit->target)) {
        hit->result = 0;
    } else {
        int amount = (short)mp(hit->target) / 4;
        mp_to_max(hit->source, amount);
        mp_to_max(hit->target, -amount);
        remember((short)record_id(hit->target));
    }
}

void stage_result(int failed, Action *hit) {
    if (failed) {
        hit->message = 150;
        hit->result = 0;
    }
}

void lower_attack(Action *hit) {
    remember((short)record_id(hit->target));
    stage_result(adjust_attack(hit->target, -1), hit);
}

void lower_defense(Action *hit) {
    remember((short)record_id(hit->target));
    stage_result(adjust_defense(hit->target, -1), hit);
}

void lower_speed(Action *hit) {
    remember((short)record_id(hit->target));
    stage_result(adjust_speed(hit->target, -1), hit);
}

void raise_attack(Action *hit) {
    stage_result(adjust_attack(hit->source, 1), hit);
}

void raise_defense(Action *hit) {
    stage_result(adjust_defense(hit->source, 1), hit);
}

void raise_speed(Action *hit) {
    stage_result(adjust_speed(hit->source, 1), hit);
}

void raise_magic(Action *hit) {
    stage_result(adjust_magic(hit->source, 1), hit);
}

void grant_barrier(Action *hit, short mask, int message) {
    short flags = group_effects(hit->source);
    if ((short)(flags & mask)) {
        hit->message = 150;
        hit->result = 0;
    } else {
        add_group_effects(hit->source, (short)mask);
        if (message >= 0) {
            hit->message = message;
            if (hit->source >= 16)
                hit->message = message + 1;
        }
    }
}

void special_barrier(Action *hit) {
    grant_barrier(hit, 4, 203);
}

void magic_barrier(Action *hit) {
    grant_barrier(hit, 1, 205);
}

void physical_barrier(Action *hit) {
    grant_barrier(hit, 2, 207);
}
