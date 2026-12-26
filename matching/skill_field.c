typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern void add_battle_flags(int flags);
extern void add_party_effects(int mask);
extern int battle_flags(void);
extern void clear_flag(unsigned n);
extern int current_area(void);
extern int dungeon_mode(void);
extern int flag(unsigned n);
extern u8 *location_1(void);
extern void mask_party_effects(int mask);
extern int party_effects(void);
extern int phase_index(void);

typedef struct { signed char area[4]; } ExitList;
typedef struct { signed char area[3]; } ReturnList;
extern const ExitList exit_limits[];
extern const ReturnList return_limits[];

void phase_effect(Action *hit) {
    if (dungeon_mode() && phase_index()) {
        add_party_effects(256);
        hit->result = 1;
    } else
        hit->result = 0;
}

void exit_area(Action *hit) {
    ExitList blocked = exit_limits[0];
    unsigned i;
    int area;
    if (!dungeon_mode())
        goto fail;
    area = current_area() & 63;
    for (i = 0; i < 4; i++)
        if (blocked.area[i] == area)
            goto fail;
    if (area == 15 && !flag(92))
        goto fail;
    clear_flag(12);
    if (flag(230))
        goto fail;
    clear_flag(255);
    mask_party_effects(0xff7f);
    hit->result = 1;
    return;
fail:
    hit->result = 0;
}

void return_area(Action *hit) {
    ReturnList blocked = return_limits[0];
    unsigned i;
    int area;
    if (*(int *)(location_1()+20) == -1 || !dungeon_mode())
        goto fail;
    area = current_area() & 63;
    for (i = 0; i < 3; i++)
        if (blocked.area[i] == area)
            goto fail;
    if (area == 15 && !flag(92))
        goto fail;
    if (flag(230))
        goto fail;
    clear_flag(12);
    clear_flag(255);
    mask_party_effects(0xff7f);
    hit->result = 1;
    return;
fail:
    hit->result = 0;
}

void escape_skill(Action *hit) {
    if (battle_flags() & 256)
        hit->result = 0;
    else {
        add_battle_flags(0x2000);
        hit->result = 1;
    }
}

void suppress_encounters(Action *hit) {
    if (party_effects() & 128)
        hit->message = 150;
    else
        add_party_effects(128);
    hit->result = 1;
}

/* Separate table destinations. The caller handles the presentation of ID 61. */
void skill_61(Action *hit) {
}

void skill_62(Action *hit) {
}

void skill_63(Action *hit) {
}
