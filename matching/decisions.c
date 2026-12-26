/* English v1.1. Offsets describe the original PS1 guest address space. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define S(p, o) (*(short *)((p) + (o)))
#define H(p, o) (*(u16 *)((p) + (o)))
#define UNIT(i) (party + 124 * (i))
#define REC(i) (records + 26 * (i))
#define GROUP S(work, 0x9e)
#define PROFILE H(work, 0xa0)
#define CHANNEL S(work, 0x9c)

typedef struct {
    const u8 *start;
    int stride;
} Family;

extern const Family families[];
extern const u8 skill_table[], resources[];
extern u8 *party, *work, *records;
/* Same address as records, accessed through an absolute relocation here. */
extern u8 *skill_records;
extern int draw(void), status(int), present(int), record_id(int);

/* OV0 stores the current negotiation channel and profile as halfwords. */
int get_channel(void) {
    return CHANNEL;
}

void set_channel(int value) {
    CHANNEL = value;
}

int get_profile(void) {
    return PROFILE;
}

void set_profile(int value) {
    PROFILE = value;
}

int choose_column(int family, int row) {
    /* Each valid row has a reachable final threshold. */
    unsigned v;
    const Family *base = families;
    const Family *f = base + family;
    const u8 *line;
    int i;
    i = f->stride * row;
    line = f->start + i;
    i = 0;
    v = draw();
    for (;;) {
        if (*line && *line >= v)
            return i;
        line++;
        i++;
    }
}

int pattern(int id) {
    return (signed char)REC(id)[17];
}

int choice(int id) {
    return choose_column(1, (short)pattern(id));
}

int skill_at(int id, int offset) {
    return (skill_records + 26 * id + offset)[18];
}

int target_type(int skill) {
    return skill_table[6 * skill + 2];
}

int can_act(int slot) {
    return !(status(slot) & 0xf078);
}

int full_hp(int slot) {
    u8 *unit = UNIT(slot);
    return S(unit, 22) >= S(unit, 24);
}

int talk_profile(int id) {
    return REC(id)[25];
}

int group_base(void) {
    if (!GROUP)
        return 16;
    return 20;
}

int score_a(void) {
    u8 *p = work;
    p += 2 * GROUP;
    return S(p, 0xa4);
}

void set_score_a(int value) {
    u8 *p = work;
    p += 2 * GROUP;
    S(p, 0xa4) = value;
}

int score_b(void) {
    u8 *p = work;
    p += 2 * GROUP;
    return S(p, 0xa8);
}

void set_score_b(int value) {
    u8 *p = work;
    p += 2 * GROUP;
    S(p, 0xa8) = value;
}

void change_a(int d) {
    int score = score_a() + d;
    if (score < 0)
        score = 0;
    else if (score > 31)
        score = 31;
    set_score_a(score);
}

void change_b(int d) {
    int score = score_b() + d;
    if (score < 0)
        score = 0;
    else if (score > 31)
        score = 31;
    set_score_b(score);
}

void change_selected(int d) {
    if (get_channel() == 0)
        change_a(d);
    else
        change_b(d);
}

int talk_resource(void) {
    return resources[(unsigned)get_profile() >> 4];
}

int alignment_band(int slot) {
    u8 *unit = UNIT(slot);
    unsigned a = H(unit, 98) >> 8;
    if (a < 112)
        return 0;
    if (a < 144)
        return 1;
    return 2;
}

int compatible(int left, int right) {
    int a = alignment_band(left), b = alignment_band(right);
    if (a == 0) {
        if (b == 2)
            return 0;
    } else if (a == 2 && b == 0)
        return 0;
    return 1;
}

int find_in_roster(int id) {
    int i;
    for (i = 4; i < 16; i++)
        if (present(i) && (short)record_id(i) == id)
            return i;
    return -1;
}

extern int flag(unsigned), two_groups(void);
extern void clear_flag(unsigned);
extern const u8 chances[];

void set_talk_result(int result) {
    S(work, 0xa2) = result;
}

int get_talk_result(void) {
    return S(work, 0xa2);
}

int gift_amount(int base) {
    base = base * 10 + (draw() & 15);
    if (!base)
        base = 1;
    return base;
}

int request_amount(int base) {
    base = base * (4 + (draw() & 3)) + 1;
    if (flag(234)) {
        clear_flag(234);
        return base * 2;
    }
    return base;
}

int first_active(void) {
    int j, start = group_base(), n = two_groups() ? 4 : 8;
    for (j = 0; j < n; j++)
        if (present(start + j))
            return start + j;
    return start;
}

void finish_talk(int result) {
    if (result < 3) {
        if (result > 0 && flag(233)) {
            clear_flag(233);
            result = 2;
        }
    }
    clear_flag(228);
    set_talk_result(result);
    switch (result) {
    case 1:
        change_a(-2);
        break;
    case 2:
        change_b(-2);
        break;
    }
}

void chance_branch(u8 *ctx) {
    u8 threshold = ((const signed char *)chances)[*(int *)(ctx + 0x60)];
    if ((unsigned)draw() < (u8)threshold) {
        u16 *line = *(u16 **)(ctx + 16);
        H(ctx, 136) = H(ctx, 138) = line[*(int *)(ctx + 0x64)];
    }
}

extern int eligible(int), level(int), wearer_code(int), live(void);
extern const u8 list_ids[];

int adjust_alignment(int slot, int delta) {
    if (!flag(251)) {
        u8 *p = UNIT(slot);
        int value = H(p, 98);
        value += delta;
        if (value < 0)
            value = 0;
        else if (value > 65535)
            value = 65535;
        p = UNIT(slot);
        H(p, 98) = value;
    }
    return alignment_band(slot);
}

/* Negotiation scripts use halfword jump destinations. */
#define ARG(ctx) (*(int *)((ctx) + 96))
#define ALT(ctx) (*(int *)((ctx) + 100))
#define JUMP(ctx, index) (H(ctx, 136) = H(ctx, 138) = (*(u16 **)((ctx) + 16))[index])

int phase_index(void) {
    return (H(party, 0x128e) >> 4) & 15;
}

int on_list(int id) {
    unsigned i;
    for (i = 0; i < 12; i++)
        if (list_ids[i] == id)
            return 1;
    return 0;
}

int support_target(int skill) {
    int i, type = target_type(skill);
    if (type == 128)
        type = 0;
    else if (type == 130)
        type = 1;
    for (i = 16; i < 24; i++) {
        if (!eligible(i))
            continue;
        if (type) {
            if ((u16)status(i))
                return i;
        } else if (!full_hp(i))
            return i;
    }
    return -1;
}

void roster_branch(u8 *ctx) {
    /* The original checks the high nibble even though phase_index returns 0..15. */
    if ((phase_index() & 0xf0) == 0x80)
        JUMP(ctx, ARG(ctx));
    if (find_in_roster((short)record_id(group_base())) >= 0) {
        adjust_alignment(0, -25);
        adjust_alignment(1, -25);
        JUMP(ctx, ALT(ctx));
    }
}

/* The script supplies a selector in 0..2 for both score gates. */
void gate_a(u8 *ctx) {
    unsigned threshold;
    switch (ARG(ctx)) {
    case 0: threshold = 6 + (draw() & 3); break;
    case 1: threshold = 10 + (draw() & 3); break;
    case 2: threshold = 14 + (draw() & 7); break;
    }
    if ((unsigned)score_a() < threshold)
        JUMP(ctx, ALT(ctx));
}

void gate_b(u8 *ctx) {
    unsigned threshold;
    switch (ARG(ctx)) {
    case 0: threshold = 6 + (draw() & 3); break;
    case 1: threshold = 12 + (draw() & 3); break;
    case 2: threshold = 15 + (draw() & 7); break;
    }
    threshold++;
    if ((unsigned)score_b() <= threshold)
        JUMP(ctx, ALT(ctx));
}

void formation_branch(u8 *ctx) {
    int state, limit;
    switch (ARG(ctx)) {
    case 0:
        state = status(1);
        if (!present(1) || (state & 0xf070))
            JUMP(ctx, ALT(ctx));
        break;
    case 1:
        limit = 8;
        if (two_groups())
            limit = 4;
        if (live() >= limit)
            JUMP(ctx, ALT(ctx));
        break;
    case 2:
        if (live() == 1)
            JUMP(ctx, ALT(ctx));
        break;
    }
}

void level_branch(u8 *ctx) {
    int slot = group_base();
    int a = (short)level(0);
    int b = (short)level(slot);
    switch (ARG(ctx)) {
    case 0:
    case 1:
        if (a < b)
            goto jump;
        break;
    case 2:
        if (a < 2 * b + 4)
            goto jump;
        break;
    case 3:
        if ((short)wearer_code(slot) == 21)
            goto jump;
        break;
    default:
        if (on_list(slot))
            goto jump;
    }
    return;
jump:
    JUMP(ctx, ALT(ctx));
}

void opening(u8 *ctx) {
    int slot = group_base();
    clear_flag(227);
    if ((short)record_id(slot) >= 256)
        JUMP(ctx, ARG(ctx));
    if ((short)wearer_code(slot) < 11)
        JUMP(ctx, ARG(ctx));
    if ((short)level(0) < (short)level(slot) || !compatible(0, slot)) {
        u16 profile = get_profile();
        if ((profile & 0xf0u) < 0x50)
            set_profile((u16)(profile + 0x50));
    }
}

extern void set_command(int, int), set_skill(int, int);
extern short targets[], counter;
extern int category(int), request_cash(int), request_mag(int), drop_item(int);
extern void set_kind(int), set_amount(int), message_item(int);
extern int get_kind(void), get_amount(void), has_cash(int), has_mag(int);
extern void give_money(int);
extern int give_mag(int), item_count(int), adjust_item(int, int);
extern const u8 points[];

void enemy_commands(u8 *context) {
    short i;
    for (i = 16; i < 24; i++) {
        int skill;
        short valid;
        int type, id, col;
        if (!present(i) || !(short)can_act(i))
            continue;
        id = (short)record_id(i);
        col = (short)choice(id);
        if (!col) {
            set_command(i, 10);
            continue;
        }
        skill = skill_at(id, col - 1);
        type = target_type(skill);
        valid = 1;
        if ((unsigned)(skill - 106) < 9 || skill >= 118)
            valid = 0;
        else {
            if (skill < 64) {
                if (status(i) & 4)
                    valid = 0;
                set_command(i, 7);
            } else
                set_command(i, 11);
            if (type == 128 || type == 130) {
                int target = support_target(skill);
                if (target == -1) {
                    valid = 0;
                    goto fallback;
                }
                targets[i] = target;
                set_skill(i, (u16)skill);
            } else
                set_skill(i, (u16)skill);
        }
fallback:
        if (!valid)
            set_command(i, 10);
        if (!flag(248) && valid && skill == 117) {
            if (counter)
                set_command(i, 10);
            if (++counter >= 3)
                counter = 0;
        }
    }
}

void receive_gift(void) {
    int slot, id, row, k;
    set_kind(-1);
    set_amount(-1);
    slot = group_base();
    id = (short)record_id(slot);
    row = category((short)wearer_code(slot));
    if (!row)
        return;
    k = choose_column(3, row - 1);
    set_kind(k);
    switch (k) {
    case 0:
cash:
        set_kind(0);
        k = gift_amount(request_cash(id));
        set_amount(k);
        give_money(k);
        break;
    case 1:
mag:
        set_kind(1);
        k = gift_amount(request_mag(id));
        set_amount(k);
        give_mag(k);
        break;
    case 2:
        message_item(178);
        if (item_count(178) == 99)
            goto cash;
        adjust_item(178, 1);
        break;
    case 3:
        k = drop_item(id);
        message_item(k);
        if (item_count(k) == 99)
            goto mag;
        adjust_item(k, 1);
        break;
    case 4:
        message_item(180);
        if (item_count(180) == 99)
            goto cash;
        adjust_item(180, 1);
        break;
    }
}

void choose_request(void) {
    int slot, id, row, k;
    set_kind(-1);
    set_amount(-1);
    slot = group_base();
    id = (short)record_id(slot);
    row = category((short)wearer_code(slot));
    if (!row)
        return;
    k = choose_column(4, row - 1);
    set_kind(k);
    switch (k) {
    case 0:
        set_amount(request_amount(request_cash(id)));
        break;
    case 1:
        set_amount(request_amount(request_mag(id)));
        break;
    case 3:
        set_kind(5);
        set_amount((unsigned)draw() % 12);
        break;
    case 4:
        message_item(180);
        /* fall through */
    case 2:
        set_amount(0);
        break;
    }
}

void pay_request(u8 *ctx) {
    int item;
    int amount, kind;
    kind = get_kind();
    amount = get_amount();
    switch (kind) {
    case 0:
        if (!has_cash(amount))
            goto failed;
        give_money(-amount);
        change_selected(2);
        break;
    case 1:
        if (!has_mag(amount))
            goto failed;
        give_mag(-amount);
        change_selected(2);
        break;
    case 2:
        item = 178;
        amount = 3;
        goto item;
    case 3:
    case 4:
        item = 180;
        amount = 5;
item:
        message_item(item);
        if (!item_count(item)) {
failed:
            JUMP(ctx, ARG(ctx));
            break;
        }
        adjust_item(item, -1);
        change_selected(amount);
        break;
    case 5:
        item = 228 + amount;
        amount = points[amount];
        goto item;
    }
}

/* Main. The negotiation result and quantity share the message buffer. */
extern u8 *store;
extern const u8 classes[];
extern int level_byte(int);

void set_kind(int value) {
    S(store, 0x1a) = value;
}

int get_kind(void) {
    return S(store, 0x1a);
}

void set_amount(int value) {
    S(store, 0x1c) = value;
}

int get_amount(void) {
    return S(store, 0x1c);
}

int request_cash(int id) {
    int amount = level_byte(id) * 8;
    if (!amount)
        amount = 1;
    return amount;
}

int request_mag(int id) {
    return level_byte(id) * 4;
}

int category(int code) {
    return classes[code];
}

int has_mag(int amount) {
    return *(int *)(party + 0xba4) >= amount;
}
