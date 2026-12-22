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
    int i;
    const Family *f = families + family;
    const u8 *line = f->start + f->stride * row;
    int v = draw();
    /* Original expects a valid row ending in a reachable 255. */
    for (i = 0;; i++)
        if (line[i] && line[i] >= v)
            return i;
}

int pattern(int id) {
    return (signed char)REC(id)[17];
}

int choice(int id) {
    return choose_column(1, (short)pattern(id));
}

int skill_at(int id, int offset) {
    return REC(id)[18 + offset];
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
