/* OV2, PS1. Target ABI is little-endian MIPS O32. */
typedef unsigned char u8;

typedef struct {
    int id[3];
    short kind, race;
    int result;
} Mix;

extern int race(int), group(int), alignment(int), level(int), first(int);
extern const signed char mates[];
extern const short recipe2[], recipe3[];

typedef struct {
    const u8 *entry[7];
} TableList;

extern const TableList addresses;

int alignment_band(int id) {
    int a = alignment(id);
    if (a < 112)
        return 0;
    if (a < 144)
        return 1;
    return 2;
}

void reject(Mix *m) {
    m->result = 255;
    m->kind = 6;
}

void slime(Mix *m) {
    m->result = 245;
}

void cerberus(Mix *m) {
    m->result = 139;
    m->kind = 0;
}

int find_level(unsigned min, int r, int cap) {
    int i;
    int start = first(r);
    /* The caller supplies a nonempty race range. The last record is tested first. */
    i = first(r + 1) - 1;
    do {
        if ((unsigned)level(i) >= min)
            return i;
    } while (--i >= start);
    if (cap)
        return start;
    return -1;
}

int capped(int min, int r) {
    return find_level(min, r, 1);
}

int strict(int min, int r) {
    return find_level(min, r, 0);
}

void swap_ids(Mix *m, int a, int b) {
    int t = m->id[a];
    m->id[a] = m->id[b];
    m->id[b] = t;
}

int recipe(int n, const short *p, Mix *m) {
    /* Each row holds n required IDs and one result. The terminator is a single -1. */
    for (;;) {
        const short *entry;
        int j;
        if (*p == -1)
            break;
        entry = p;
        for (j = 0; j < n; j++) {
            short required = *entry++;
            int i = 0;
            while (i < n && m->id[i] != required)
                i++;
            if (i == n)
                break;
        }
        if (j == n) {
            m->result = *entry;
            return 1;
        }
        p += n + 1;
    }
    return 0;
}

int recipe_two(Mix *m) {
    return recipe(2, recipe2, m);
}

int recipe_three(Mix *m) {
    return recipe(3, recipe3, m);
}

int has_pascal(Mix *m, int n) {
    int i;
    if (n > 3)
        n = 3;
    for (i = 0; i < n; i++)
        if (m->id[i] == 308)
            return 1;
    return 0;
}

int all_undead(Mix *m) {
    int i;
    for (i = 0; i < 3; i++)
        if (m->id[i] >= 0 && race(m->id[i]) != 33)
            return 0;
    return 1;
}

int high_group(Mix *m) {
    int i;
    for (i = 0; i < 3; i++)
        if (m->id[i] >= 0 && group(m->id[i]) >= 9)
            return 1;
    return 0;
}

int is_element(int id) {
    return race(id) == 10;
}

const u8 *table(int k) {
    TableList local = addresses;
    return local.entry[k];
}

int element_pair(int x, int y) {
    return table(2)[8 * (x - 62) + y - 62];
}

int partners(int x, int y) {
    return mates[x - 62] == y;
}
