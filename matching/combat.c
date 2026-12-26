/* Resident party positioning and OV0 turn queue. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
#define H(p, n) (*(u16 *)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
#define POS(i) S(party, 0xbf0 + 2 * (i))
extern u8 *party, *work;

typedef struct {
    u8 value[16];
} MoonPhases;

extern const MoonPhases moon;
extern const u8 affinities[];
extern int eligible(int);

int find_position(int slot) {
    int i;
    for (i = 0; i < 6; i++)
        if (POS(i) == slot)
            return i;
    return -1;
}

int back_row(int slot) {
    int p = find_position(slot);
    return p < 0 ? -1 : p >= 3;
}

int phase_value(void) {
    MoonPhases phases = moon;
    return phases.value[(H(party, 0x128e) >> 4) & 15];
}

int turn_slot(int index) {
    u8 *p = work;
    p += 4 * (short)index;
    return S(p, 12);
}

int last_turn(void) {
    short last = -1, i;
    for (i = 0; i < 15; i++) {
        if ((short)turn_slot(i) == -1)
            break;
        last++;
    }
    return last;
}

int count_live(int start, int count) {
    int i;
    int n = 0;
    for (i = start; i < start + count; i++)
        if (eligible(i))
            n++;
    return n;
}

int living_enemies(void) {
    return count_live(16, 8);
}

int affinity_nibble(int row, int col) {
    unsigned x = affinities[8 * row + col / 2];
    if (!(col & 1))
        x >>= 4;
    return x & 15;
}

int scale_effect(int value, int code) {
    if (code == 13)
        return value / 2;
    if (code >= 14)
        return value;
    if (code <= 8)
        return value * code / 8;
    return value * (100 + 50 * (code - 8)) / 100;
}

extern int command(int), agility(int), rounded_div(int, int);
extern int experience_code(int), drop_code(int), money_code(int), mag_code(int), drop_item(int);
extern int slot_group(int);
extern int level_byte(int), status(int);
extern int random_byte(void);
extern const u16 conflicts[];

#define UNIT(i) (party + 124 * (i))
#define W(p, n) (*(int *)((p) + (n)))

int extra_code(int id) {
    return mag_code(id);
}

int reward_scale(int code, int base) {
    if (!code)
        return 0;
    if (code >= 8)
        return base / 8 * (code - 7);
    return base * code;
}

int experience(int level, int id) {
    int code = experience_code(id);
    int enemy = level_byte(id);
    int xp = reward_scale(code, enemy * 4);
    level -= enemy;
    if (level >= 0) {
        level /= 4;
        if (level)
            xp /= level;
    } else {
        /* Two's-complement magnitude before dividing the level gap by four. */
        level = ~level;
        level = (level + 1) / 4;
        if (level) {
            if (level > 5)
                level = 5;
            xp <<= level;
        }
    }
    if (!xp)
        xp = 1;
    return xp;
}

int money_reward(int id) {
    int code = money_code(id);
    return reward_scale(code, level_byte(id) * 8);
}

int mag_reward(int id) {
    int reward;
    if (id >= 185) {
        int code = mag_code(id);
        reward = reward_scale(code, level_byte(id) * 4);
    } else {
        reward = 0;
    }
    return reward;
}

int item_roll(int id) {
    int n = drop_code(id);
    if (n) {
        n = n * n / 2;
        if (random_byte() <= (unsigned)n)
            return drop_item(id);
    }
    return -1;
}

int extra_roll(int id) {
    if (id < 185) {
        int n = extra_code(id);
        if (n) {
            n = n * n / 2;
            return random_byte() <= (unsigned)n;
        }
    }
    return 0;
}

void add_money(int delta) {
    u8 *p = party;
    W(p, 0xba0) = (int)((u32)W(p, 0xba0) + (u32)delta);
    if (W(p, 0xba0) > 999999)
        W(p, 0xba0) = 999999;
    else if (W(p, 0xba0) < 0)
        W(p, 0xba0) = 0;
}

int add_mag(int delta) {
    u8 *p = party;
    W(p, 0xba4) = (int)((u32)W(p, 0xba4) + (u32)delta);
    if (W(p, 0xba4) > 99999)
        W(p, 0xba4) = 99999;
    else if (W(p, 0xba4) < 0)
        W(p, 0xba4) = 0;
    return W(party, 0xba4);
}

int raw_hp_delta(int i, int delta) {
    u8 *p = UNIT(i);
    S(p, 22) += delta;
    return S(p, 22);
}

int hp_delta(int i, int delta) {
    u8 *p = UNIT(i);
    S(p, 22) += delta;
    if (S(p, 22) < 0)
        S(p, 22) = 0;
    else if (i < 16 && S(p, 22) > 999)
        S(p, 22) = 999;
    return S(p, 22);
}

int hp_to_max(int i, int delta) {
    u8 *p;
    hp_delta(i, delta);
    p = UNIT(i);
    if (S(p, 22) > S(p, 24))
        S(p, 22) = S(p, 24);
    return S(p, 22);
}

/* Both MP helpers return the current HP. */
int mp_delta(int i, int delta) {
    u8 *p = UNIT(i);
    S(p, 26) += delta;
    if (S(p, 26) < 0)
        S(p, 26) = 0;
    else if (S(p, 26) > 999)
        S(p, 26) = 999;
    return S(p, 22);
}

int mp_to_max(int i, int delta) {
    u8 *p = UNIT(i);
    S(p, 26) += delta;
    if (S(p, 26) < 0)
        S(p, 26) = 0;
    else if (S(p, 26) > S(p, 28))
        S(p, 26) = S(p, 28);
    return S(p, 22);
}

int can_inflict(int target, unsigned effect) {
    const u16 *mask = conflicts;
    if (!(u16)effect)
        return 0;
    for (;;) {
        if (effect & 0x8000)
            goto found;
        effect <<= 1;
        mask++;
    }
found:
    return !(*mask & status(target));
}

void fill_hp(int i) {
    u8 *p = UNIT(i);
    if (S(p, 22) < S(p, 24))
        S(p, 22) = S(p, 24);
}

void fill_mp(int i) {
    u8 *p = UNIT(i);
    if (S(p, 26) < S(p, 28))
        S(p, 26) = S(p, 28);
}

int attack_stage(int i) {
    u8 *p = work;
    p += 2 * slot_group(i);
    return S(p, 126);
}

int defense_stage(int i) {
    u8 *p = work;
    p += 2 * slot_group(i);
    return S(p, 132);
}

int magic_stage(int i) {
    u8 *p = work;
    p += 2 * slot_group(i);
    return S(p, 144);
}

int initiative(int slot) {
    int action = command(slot);
    int speed = (u16)agility(slot);
    int bonus = 0;
    if (slot < 16 && !back_row(slot))
        bonus = rounded_div(speed, 2);
    speed = 2 * speed + bonus + (random_byte() & 15);
    if (action == 7)
        speed += (unsigned)phase_value() / 2;
    return speed;
}

extern int present(int), formation(int), incapacitated(int), random15(void);
extern int get_gear(int, unsigned), record_id(int), affinity_row(int);
extern void item_field(int, int, void *);

int command(int slot) {
    u8 *p = UNIT(slot);
    return (signed char)p[21];
}

void set_skill(int slot, int skill) {
    u8 *p = UNIT(slot);
    p[102] = skill;
}

int selected_skill(int slot) {
    u8 *p = UNIT(slot);
    return p[102];
}

int battle_flags(void) {
    return H(work, 0);
}

void set_battle_flags(int flags) {
    H(work, 0) = flags;
}

void add_battle_flags(int flags) {
    H(work, 0) |= flags;
}

void set_battle_mode(int mode) {
    H(work, 2) = mode;
}

int battle_mode(void) {
    return H(work, 2);
}

int group_effects(int slot) {
    u8 *p = work;
    p += 2 * slot_group(slot);
    return S(p, 120);
}

void add_group_effects(int slot, int mask) {
    if (!slot_group(slot))
        H(work, 120) |= mask;
    else {
        H(work, 122) |= mask;
        H(work, 124) |= mask;
    }
}

typedef struct { short slot, key; } Pair;

/* Stable insertion sort. Equal keys retain their initial turn order. */
void sort_pairs(u16 start, u16 end, Pair *v) {
    int i, j, key;
    Pair tmp;
    for (i = start + 1; i < end; i++) {
        tmp = v[i];
        j = i - 1;
        key = v[i].key;
        while (j >= start && key < v[j].key) {
            v[j + 1] = v[j];
            j--;
        }
        v[j + 1] = tmp;
    }
}

void build_queue(void) {
    Pair *v = (Pair *)(work + 12);
    Pair *next = v;
    short *positions = (short *)(party + 0xbf0);
    int i, slot, count = 0;
    u16 mode = battle_mode();
    if (!(battle_flags() & 0x2000) && mode != 0xc000) {
        for (i = 0; i < 6; i++) {
            slot = *positions++;
            if (slot < 0 || (status(slot) & 0xf070))
                continue;
            next->slot = slot;
            next->key = -initiative(slot);
            next++;
            count++;
        }
    }
    if (mode != 0x8000) {
        for (i = 16; i < 24; i++) {
            if (!present(i))
                continue;
            /* An enemy uses two draws. Only the second score enters the queue. */
            initiative(i);
            next->slot = i;
            next->key = -initiative(i);
            next++;
            count++;
        }
    }
    next->slot = -1;
    sort_pairs(0, (u16)count, v);
}

int can_queue(int slot) {
    if (present(slot) && !(status(slot) & 0xf070))
        return 1;
    return 0;
}

int resolve_affinity(int slot, int col) {
    int i, equip, value, best = 1000;
    if (slot < 4) {
        for (i = 0; i < 4; i++) {
            equip = get_gear(slot, i + 2);
            if (equip < 0)
                continue;
            item_field(equip, 7, &equip);
            value = affinity_nibble(equip + 36, col);
            if (value >= 13)
                return value;
            if (value < best)
                best = value;
        }
        if (best == 1000)
            return 8;
        return best;
    }
    return affinity_nibble(affinity_row((short)record_id(slot)), col);
}

extern int accuracy(int, int);
extern int magic_effect(int), evasion(int), intelligence(int), luck(int);
extern int special_enemy(void), dungeon_mode(void), exit_blocked(void);

void set_effect(int effect) {
    H(work, 0xd4) = effect;
}

int get_effect(void) {
    return H(work, 0xd4);
}

int passes_accuracy(int a, int b) {
    int mode = W(work, 0xd8);
    int action, diff, q;
    if (mode == 0)
        return 0;
    if (mode == -1)
        return 1;
    if (status(b) & 0x3070)
        return 1;
    action = command(a);
    if (action == 8)
        return 1;
    if (action == 11 || action == 7) {
        int bonus;
        u16 iq;
        int magic;
        bonus = rounded_div((u16)luck(b), 4);
        iq = intelligence(b);
        magic = magic_effect(a);
        diff = bonus + (u16)iq - (u16)magic;
    } else {
        diff = (u16)evasion(b);
        if (action == 4 || action == 10)
            diff -= (u16)accuracy(a, 0);
        else
            diff -= (u16)accuracy(a, 1);
    }
    diff += 24;
    if (diff < 0)
        return 1;
    q = rounded_div(diff, 4);
    diff = rounded_div(q, 2);
    return (unsigned)random_byte() >= (unsigned)(q * diff);
}

typedef struct {
    u8 pad[0xac];
    Pair rank[7];
} Ranking;

#define RANK (((Ranking *)work)->rank)

void rank_party(int actor) {
    int i, slot, n = 0;
    unsigned mode = W(work, 0xd8);
    RANK[0].slot = -1;
    if (mode + 1 < 2)
        return;
    if (mode == 0x8000) {
        for (i = 0; i < 6; i++) {
            slot = formation(i);
            if (slot >= 0 && !incapacitated(slot)) {
                RANK[n].slot = slot;
                n++;
            }
        }
    } else {
        for (i = 0; i < 6; i++) {
            slot = formation(i);
            if (slot >= 0 && !incapacitated(slot)) {
                int score;
                RANK[n].slot = slot;
                score = random_byte();
                if (back_row(slot) == 1)
                    score = score * 75 / 100;
                RANK[n].key = -score;
                n++;
            }
        }
        sort_pairs(0, n, RANK);
    }
    RANK[n].slot = -1;
}

int escape_result(void) {
    typedef struct { u8 pad[0xbf0]; short position[6]; } Formation;
    int count, total, i, slot, opponent;
    if (special_enemy() || (battle_flags() & 256))
        return 0x145;
    if (dungeon_mode() && exit_blocked())
        return 0x146;
    if (battle_mode() == 0x8000)
        return 0x144;
    total = count = 0;
    for (i = 0; i < 6; i++) {
        slot = ((Formation *)party)->position[i];
        if (slot < 0 || incapacitated(slot))
            continue;
        count++;
        total += (u16)agility(slot) + (u16)luck(slot);
    }
    /* This check requires at least one occupied enemy slot. */
    for (i = 0; i < 8; i++) {
        slot = i + 16;
        if (present(slot)) {
            opponent = (u16)agility(slot) + (u16)luck(slot);
            break;
        }
    }
    opponent *= count;
    opponent += random_byte() & 7;
    if (opponent >= total && (random_byte() & 15))
        return 0x145;
    return 0x144;
}

extern const u8 magic_factors[];
extern int attack(int, int), defense(int);
extern const u8 factors[];

int physical_base(int a, int b) {
    int action = command(a);
    int power, stage;
    int guard;
    if (a >= 4)
        power = (u16)attack(a, 0);
    else if (action == 4)
        power = (u16)attack(a, 0);
    else {
        if ((unsigned)random_byte() < 64) {
            int gear = get_gear(a, 6);
            if (gear >= 0) {
                u16 effect;
                item_field(gear, 6, &gear);
                effect = gear;
                if (can_inflict(b, effect))
                    set_effect(effect);
            }
        }
        power = (u16)attack(a, 1);
    }
    power *= 4 + rounded_div(power, 4);
    stage = attack_stage(a);
    power = power * factors[stage + 4] / 8;
    stage = defense_stage(b) + 4;
    guard = (u16)defense(b) * factors[stage] / 8;
    power = rounded_div(power, guard) - 1;
    if (power < 0)
        power = 0;
    if (!power)
        set_effect(0);
    return power;
}

int random_opponent(int actor) {
    u16 list[8];
    unsigned result;
    short n = 0, i, slot;
    if ((short)actor < 16) {
        for (i = 16; i < 24; i++)
            if (present(i) && !incapacitated(i)) {
                list[n] = i;
                n++;
            }
    } else {
        for (i = 0; i < 6; i++) {
            slot = formation(i);
            if (slot != -1 && !incapacitated(slot)) {
                list[n] = slot;
                n++;
            }
        }
    }
    /* The caller ensures at least one valid opponent. */
    /* Sign-extend the slot. The empty GCC barrier keeps the high half
       ready before the saved registers are restored. It emits no code. */
    result = (unsigned)list[random15() % n] << 16;
    __asm__ volatile ("" : : "r" (result));
    return (int)result >> 16;
}

extern int talk_target(void), current_slot(void), free_slot(void);
extern void mark_slot(int, int), deactivate(int), adjust_count(int);
extern void clean_group(void), clean_ui(void), reinforce(int, int), copy_enemy(int, int);

void talk_result(void) {
    int slot;
    switch (S(work, 0xa2)) {
    case 0:
        break;
    case 1:
        add_battle_flags(0x80);
        break;
    case 2:
        set_battle_mode(0xc000);
        break;
    case 3:
        set_battle_mode(0x8000);
        break;
    case 4:
        add_battle_flags(0x2000);
        S(work, 4) = -1;
        break;
    case 5:
        slot = talk_target();
        mark_slot(slot, 0x4000);
        deactivate(slot);
        adjust_count(-1);
        if (living_enemies())
            break;
        /* fall through */
    case 6:
    case 7:
        add_battle_flags(0x200);
        clean_group();
        clean_ui();
        S(work, 4) = -1;
        break;
    case 8:
        if (living_enemies() < 8)
            reinforce(current_slot(), 1);
        break;
    case 9:
        add_battle_flags(0x400);
        slot = free_slot();
        if (slot != -1)
            copy_enemy(slot, (short)record_id(current_slot()));
        S(work, 4) = -1;
        break;
    case 10:
        break;
    }
}

extern int attack_column(int), skill_power(int), skill_effect(int), max_mp(int);
extern int magic_attack(int);
extern void special_skill(int *, int);
typedef struct { u8 id[10]; } SpecialSkills;
extern const SpecialSkills special;

void status_attempt(int *ctx, int id) {
    int b = ctx[1], a = ctx[0];
    int numerator, divisor, value, code;
    ctx[2] = -1;
    numerator = (u16)intelligence(a) * skill_power(id);
    divisor = (u16)intelligence(b);
    if (!divisor)
        divisor = 1;
    value = numerator / divisor;
    set_effect(65535);
    code = resolve_affinity(b, attack_column(a));
    value = scale_effect(value, code);
    if (code == 13 || code == 14) {
        b = a;
        ctx[1] = ctx[0];
        ctx[2] = 0x16e;
        if (b < 16)
            ctx[2] = 0x16f;
    } else if (code == 15 || !code) {
        value = 0;
        set_effect(0);
    }
    if (value && (unsigned)(random_byte() & 31) < (unsigned)value) {
        int effect = skill_effect(id);
        if (can_inflict(b, (u16)effect) && (!(effect & 4) || (short)max_mp(b)))
            set_effect((u16)effect);
    }
}

void skill_base(int *ctx) {
    SpecialSkills list = special;
    int a = ctx[0], b = ctx[1];
    int id = selected_skill(a);
    int effect = skill_effect(id);
    int base = skill_power(id);
    u16 mask = effect;
    /* With zero power the original uses incoming s1. This local deliberately
       has no initializer. Only the pinned PS1 build models that path. */
    int value;
    unsigned i;
    if (base) {
        if (id >= 87) {
            value = physical_base(a, b);
            if (id == 103 || id == 105)
                value = value * 150 / 100;
            if ((unsigned)random_byte() < 64 && can_inflict(b, mask))
                set_effect(mask);
        } else {
            int resist;
            value = base;
            value = value * magic_factors[magic_stage(a) + 4] / 8;
            value *= (u16)magic_attack(a);
            resist = rounded_div((u16)defense(b), 8) + (u16)magic_attack(b);
            value = rounded_div(value, resist) - 1;
            if (value < 0)
                value = 0;
            if (!value) {
                ctx[6] = 0;
                return;
            }
            if (can_inflict(b, mask) && (!(effect & 4) || (short)max_mp(b)))
                set_effect(mask);
        }
    }
    for (i = 0; i < 10; i++) {
        if (id == list.id[i]) {
            ctx[6] = value;
            special_skill(ctx, i);
            if (i != 4)
                value = 65535;
        }
    }
    ctx[6] = value;
}

/* Main. Clear the active flag without changing status or HP. */
void deactivate(int slot) {
    u8 *p = party + 124 * slot;
    S(p, 12) = 0;
}

extern const u8 dungeon_state[];

int dungeon_mode(void) {
    return dungeon_state[0];
}

int hp_percent(int slot, int percent) {
    u8 *p = UNIT(slot);
    return hp_delta(slot, S(p, 22) * percent / 100);
}

/* Resident formation flags at offset 12 are separate from status at 14. */
void mark_in_formation(int slot) {
    u8 *p = UNIT(slot);
    S(p, 12) = (short)0xc000;
}

void clear_formation_mark(int slot) {
    u8 *p = UNIT(slot);
    H(p, 12) &= 0xbfff;
}

void remove_from_formation(int slot) {
    int i;
    for (i = 0; i < 6; i++) {
        u8 *p = party + 2 * i;
        if (S(p, 0xbf0) == slot) {
            S(p, 0xbf0) = -1;
            clear_formation_mark(slot);
            break;
        }
    }
}

extern int flag(unsigned);

int roster_capacity(void) {
    int limit = 6;
    if (flag(237))
        limit = 8;
    if (flag(238))
        limit += 2;
    if (flag(239))
        limit += 2;
    return limit;
}

int free_slot(void) {
    int i;
    int capacity = roster_capacity();
    for (i = 4; i < 4 + capacity; i++)
        if (!present(i))
            return i;
    return -1;
}

/* Formation changes and their alignment effects. */
extern int slot_alignment(int), adjust_alignment(int, int);
extern void write_position(int, int), mask_status(int, int), set_status(int, int);

void formation_alignment(int slot) {
    int delta;
    int value = slot_alignment(slot);
    if (value == 0)
        delta = -25;
    else if (value == 2)
        delta = 25;
    else
        return;
    adjust_alignment(0, delta);
    adjust_alignment(1, delta);
}

void place_in_formation(int slot, int position) {
    formation_alignment(slot);
    mark_in_formation(slot);
    write_position(position, slot);
}

void fall(int slot) {
    remove_from_formation(slot);
    mask_status(slot, 0xf000);
}

void dismiss_slot(int slot) {
    int delta;
    remove_from_formation(slot);
    deactivate(slot);
    delta = (u16)status(slot) ? 100 : 25;
    adjust_alignment(0, delta);
    adjust_alignment(1, delta);
    set_status(slot, 0);
}

int roster_count(void) {
    int i, count = 0;
    for (i = 0; i < 12; i++)
        if (present(i + 4))
            count++;
    return count;
}

/* Resident formation position, status masks and raw alignment values. */
void write_position(int position, int slot) {
    u8 *p = party + 2 * position;
    S(p, 0xbf0) = slot;
}

void mask_status(int slot, int mask) {
    u8 *p = UNIT(slot);
    H(p, 14) &= mask;
}

void add_status_bits(int slot, int mask) {
    u8 *p = UNIT(slot);
    H(p, 14) |= mask;
}

void set_slot_alignment(int slot, int value) {
    u8 *p = UNIT(slot);
    H(p, 98) = value;
}

int slot_alignment(int slot) {
    u8 *p = UNIT(slot);
    return H(p, 98);
}

int mag_balance(void) {
    return W(party, 0xba4);
}

/* Main. The slot byte at offset 11 travels with the entire record. */
typedef struct { u32 words[31]; } UnitRecord;

void copy_unit(int source, int dest) {
    UnitRecord *from = (UnitRecord *)UNIT(source);
    UnitRecord *to = (UnitRecord *)UNIT(dest);
    *to = *from;
}

/* OV0. The pointer at +52 leads to the enemy display and counter. */
extern u8 *battle_context;
extern int two_groups(void);

void adjust_count(int delta) {
    u8 *display = *(u8 **)(battle_context + 52);
    H(display, 0x1014) += delta;
}

void clean_group(void) {
    int i;
    for (i = 16; i < 24; i++) {
        set_status(i, 0x4000);
        deactivate(i);
    }
}

void clean_ui(void) {
    u8 *display = *(u8 **)(battle_context + 52);
    short i;
    for (i = 0; i < 8; i++) {
        u8 *p = display + 4 * i;
        H(*(u8 **)(p + 12), 60) = 0;
    }
}

void reinforce(int slot, int count) {
    int base = 16;
    if (count >= 0)
        adjust_count((short)count);
    if (two_groups() && slot >= 20)
        base = 20;
    /* The scan covers eight records even from 20. Only a decrement
       to zero ends it early, so an initial zero scans the full range. */
    for (slot = base; slot < base + 8; slot++) {
        if (!eligible(slot)) {
            copy_unit(base, slot);
            set_status(slot, 0);
            fill_hp(slot);
            fill_mp(slot);
            count = (unsigned)count - 1;
            if (!count)
                break;
        }
    }
}
