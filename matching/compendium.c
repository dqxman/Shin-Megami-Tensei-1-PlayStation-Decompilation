/* English v1.1 data accessors. The test linker supplies original table addresses. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define REC(i) (records + 26 * (i))
extern const u8 *records;
extern const u8 extras[];

typedef struct {
    u8 type, power, target, cost;
    u16 effect;
} Skill;

extern const Skill skills[];
extern const u16 *const items[], *const names[], *const magic[], *const races[];
extern int rounded_div(int, int), choose_column(int, int), exchange(int);

int base_hp(int id) {
    return *(const short *)(REC(id) + 2);
}

int base_mp(int id) {
    return *(const short *)(REC(id) + 4);
}

int race_id(int id) {
    if (id < 0)
        return -1;
    if (id >= 295)
        return extras[id - 294];
    return (s8)REC(id)[0];
}

int exchange_group(int id) {
    return exchange(race_id(id));
}

int affinity_row(int id) {
    return (s8)REC(id)[15];
}

int attack_pattern(int id) {
    return (s8)REC(id)[16];
}

int formation_code(int id) {
    return REC(id)[14] >> 4;
}

int record_low(int id) {
    return REC(id)[14] & 15;
}

int experience_code(int id) {
    return REC(id)[21] >> 4;
}

int drop_code(int id) {
    return REC(id)[21] & 15;
}

int money_code(int id) {
    return REC(id)[23] >> 4;
}

int mag_code(int id) {
    return REC(id)[23] & 15;
}

int drop_item(int id) {
    return REC(id)[22];
}

int alignment_byte(int id) {
    return REC(id)[13];
}

int skill_affinity(int id) {
    return skills[id].type & 15;
}

int skill_flags(int id) {
    return skills[id].type & 240;
}

int skill_cost(int id) {
    return skills[id].cost;
}

int skill_effect(int id) {
    return skills[id].effect;
}

int skill_power(int id) {
    return skills[id].power;
}

const u16 *item_text(int id) {
    return items[id];
}

const u16 *demon_text(int id) {
    return names[id];
}

const u16 *skill_text(int id) {
    return magic[id];
}

const u16 *race_text(int id) {
    return races[id];
}

void derive_stats(int level, const s8 *s, u16 *out) {
    int bonus = level - 20;
    if (bonus >= 0) bonus++;
    else bonus = 0;
    out[2] = 3 * (u16)s[0] + rounded_div(s[3], 4) + bonus;
    out[3] = s[4] + rounded_div(s[0], 4);
    bonus = level / 2 - 10;
    if (bonus >= 0) bonus++;
    else bonus = 0;
    out[6] = 2 * s[3] + rounded_div(s[0], 4) + bonus;
    out[7] = s[4] + rounded_div(s[1], 8);
    out[8] = s[2] + rounded_div(s[1], 8);
    out[9] = s[1] + rounded_div(s[2], 8);
}

void refresh_stats(u8 *slot) {
    derive_stats(slot[30], (const s8 *)(slot + 54), (u16 *)(slot + 78));
}

int count_from_row(int row) {
    if (row == 15)
        return 0x8000;
    return choose_column(2, row);
}

int normal_count(int id) {
    return count_from_row(attack_pattern(id) & 15);
}
