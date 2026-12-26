/* Battle target selection for actions against enemy groups. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { short slot, key; } Pair;
typedef struct { u8 pad[172]; Pair rank[9]; } Ranking;
extern u8 *work;
#define RANK (((Ranking *)work)->rank)
extern int group_slot(int), enemy_group(int), group_living(int), enemy_base(int), two_groups(void);
extern int incapacitated(int), intelligence(int), agility(int), luck(int), rounded_div(int, int);
extern int random_byte(void), level(int), status(int), hp(int);
extern void sort_pairs(u16, u16, Pair *);
extern u16 priority_masks[];

void rank_enemies(int actor) {
    int i, group, start, count, n = 0;
    int score, other;
    unsigned mode = *(unsigned *)(work + 216);
    RANK[0].slot = -1;
    if (mode + 1 < 2)
        return;
    group = enemy_group(group_slot(actor));
    if (!group_living(group))
        group ^= 1;
    start = enemy_base(group);
    count = two_groups() ? 4 : 8;
    if (mode == 0x8000) {
        for (i = start; i < start + count; i++) {
            if (!incapacitated(i))
                RANK[n++].slot = i;
        }
    } else {
        score = 2 * (u16)intelligence(actor) + rounded_div((u16)agility(actor), 2)
                + rounded_div((u16)luck(actor), 4);
        if (actor >= 4) {
            score += random_byte() & 7;
            other = 2 * (u16)intelligence(start) + rounded_div((u16)agility(start), 2)
                    + rounded_div((u16)luck(start), 4) + (random_byte() & 7);
        } else
            other = (short)level(start) / 2 + (random_byte() & 15) + 14;
        if (score > other) {
            for (i = start; i < start + count; i++) {
                int state = status(i), key = 0;
                if (state & priority_masks[0]) {
                    key = 9990;
                    if (state & priority_masks[1]) {
                        key = 19980;
                        if (state & priority_masks[2])
                            continue;
                    }
                }
                key += (short)hp(i);
                RANK[n].slot = i;
                RANK[n].key = key;
                n++;
            }
        } else {
            for (i = start; i < start + count; i++) {
                if (!incapacitated(i)) {
                    RANK[n].slot = i;
                    /* The first draw is discarded on this path. */
                    random_byte();
                    RANK[n].key = random_byte();
                    n++;
                }
            }
        }
        sort_pairs(0, (u16)n, RANK);
    }
    RANK[n].slot = -1;
}
