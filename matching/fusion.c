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

int group_check(Mix *m) {
    int i;
    for (i = 0; i < 3; i++)
        if (m->id[i] >= 0 && (unsigned)(group(m->id[i]) - 23) < 2)
            return 1;
    return 0;
}

int repeats(Mix *m, int n) {
    int i;
    if (n > 3)
        n = 3;
    for (i = 0; i < n; i++)
        if (m->id[i] >= 0 && m->result == m->id[i])
            return 1;
    return 0;
}

int shift(int x, int n) {
    int r = race(x);
    int lo = first(r);
    int hi = first(r + 1) - 1;
    x += n;
    if (x < lo) {
        int gap = lo - 1;
        gap -= x;
        return hi - gap;
    }
    if (x > hi) {
        int offset = lo - 1;
        return offset + x - hi;
    }
    return x;
}

void classify(int n, Mix *m) {
    int r, kind = m->kind;
    if ((n == 2 && (unsigned)(kind - 2) < 3) || (unsigned)(kind - 5) < 2)
        return;
    m->kind = 0;
    r = race(m->result);
    if (r >= 25)
        m->kind = 7;
    else if (r == 10)
        m->kind = 1;
}

typedef struct { int offset[4]; } Shifts;
extern const Shifts changes;

int shift_amount(int e, int x) {
    Shifts delta = changes;
    const u8 *p = table(1);
    unsigned k = e - 62;
    unsigned value = p[race(x) * 4 + (k >> 1)];
    if (!(k & 1))
        value >>= 4;
    return delta.offset[value & 15];
}

typedef struct { short id, key; } Key;
extern void sort_keys(unsigned short, unsigned short, Key *);
extern void pair(Mix *), triple(Mix *);
extern int *state;
extern int random_byte(void);
extern const u8 law[], chaos[];

int preview(int a, int b, int c, Mix *m) {
    m->kind = 0;
    if (*state == 2) {
        m->id[0] = a;
        m->id[1] = b;
        m->id[2] = b;
        pair(m);
    } else {
        m->id[0] = a;
        m->id[1] = b;
        m->id[2] = c;
        triple(m);
    }
    classify(*state, m);
    m->race = race(m->result);
    return ((u8)m->kind & 15) | ((alignment_band(m->result) & 15) << 4);
}

/* Signed pointer comparisons reflect the original 32-bit PS1 address space. */
void order_three(Mix *m) {
    Key keys[3], *p;
    int i, *id;
    p = keys;
    id = m->id;
    do {
        int x = *id;
        int value = 10900;
        if (x >= 0) {
            int d;
            value = 100 * level(x);
            d = race(x) - 39;
            if (d < 0)
                d = -d;
            value += d;
        }
        p->key = value;
        p->id = x;
        p++;
        id++;
    } while ((int)p < (int)(keys + 3));
    sort_keys(0, 3, keys);
    for (i = 0; i < 3; i++)
        m->id[i] = keys[i].id;
}

void one_element(Mix *m) {
    int i, element;
    for (i = 0; i < 3; i++)
        if (is_element(m->id[i]))
            break;
    element = m->id[i];
    swap_ids(m, i, 2);
    m->id[2] = -1;
    pair(m);
    if (m->result == 255) {
        reject(m);
        return;
    }
    m->result = shift(m->result, -1);
    if (m->result == element) {
        slime(m);
        return;
    }
    m->id[0] = m->result;
    m->id[1] = element;
    pair(m);
}

void two_elements(Mix *m) {
    int i, a, b, x;
    for (i = 0; i < 3; i++)
        if (!is_element(m->id[i]))
            break;
    swap_ids(m, i, 2);
    /* Keep the three reads in the original order before the partner test. */
    a = ((volatile int *)m->id)[0];
    b = ((volatile int *)m->id)[1];
    x = ((volatile int *)m->id)[2];
    if (partners(a, b)) {
        int n;
        if (race(x) >= 25) {
            reject(m);
            return;
        }
        n = shift_amount(a, x) + shift_amount(b, x);
        if (!n)
            slime(m);
        else
            m->result = shift(x, ~n);
    } else {
        x = m->id[2];
        m->id[2] = -1;
        pair(m);
        m->id[0] = m->result - 1;
        m->id[1] = x;
        m->id[2] = -1;
        pair(m);
    }
}

void human(int r, Mix *m) {
    int candidate;
    int i, id, best, min;
    const u8 *list;
    i = race(m->id[0]) == r;
    min = (unsigned)level(m->id[i]) / 2 + (random_byte() & 31);
    list = r == 23 ? law : chaos;
    best = 294;
    i = 0;
    while ((candidate = list[i++]) != 255) {
        int k = strict(min, candidate);
        if (k >= 0) {
            int l = level(k);
            if (l < best) {
                best = l;
                id = k;
            }
        }
    }
    if (best == 294)
        reject(m);
    else {
        m->result = id;
        m->kind = 5;
    }
}

void three_elements(Mix *m) {
    int a, b, c, base;
    const u8 *t;
    int last;
    order_three(m);
    a = m->id[0];
    b = m->id[1];
    c = m->id[2];
    if (a < 66) {
        base = 62;
        t = table(5);
    } else if (c >= 66) {
        base = 66;
        t = table(6);
    } else
        goto mixed;
    m->result = t[(4 * t[4 * (a - base) + (b - base)] + (c - base)) + 16];
    return;
mixed:
    if (b < 66)
        swap_ids(m, 0, 2);
    last = m->id[2];
    m->id[2] = -1;
    pair(m);
    if (m->result == 255)
        return;
    m->id[0] = m->result;
    m->id[1] = last;
    pair(m);
    if (m->result != 255)
        m->result = shift(m->result, -1);
}

extern int flag(unsigned);
typedef struct { u8 id, flag; } Rule;
typedef struct { Rule rows[16]; } InputRules;
typedef struct { Rule rows[30]; } OutputRules;
typedef struct { u8 row[13][4]; } FamilyList;
extern const InputRules needs;
extern const OutputRules gates;
extern const FamilyList pools;

int inputs_allowed(Mix *m, int n) {
    InputRules rules = needs;
    int i;
    if (n > 3)
        n = 3;
    for (i = 0; i < n; i++) {
        int x = m->id[i];
        Rule *row;
        if (x < 0)
            continue;
        for (row = rules.rows; row->id != 255; row++)
            if (row->id == x) {
                if (!row->flag)
                    return 0;
                if (!flag(row->flag))
                    return 0;
            }
    }
    return 1;
}

int output_allowed(int id) {
    Rule *rows;
    OutputRules rules = gates;
    for (rows = rules.rows; rows->id != 255; rows++) {
        if (rows->id == id) {
            if (rows->flag && flag(rows->flag))
                return 1;
            return 0;
        }
    }
    return 1;
}

void family(Mix *m) {
    FamilyList list = pools;
    int x = m->id[0], y = m->id[1];
    int g = group(x);
    int first_level = level(x);
    int second_level = level(y);
    const u8 *row = list.row[g];
    int mid = (first_level + second_level) / 2;
    int i, best = 294, id;
    for (i = 0; i < 4; i++) {
        u8 r = row[i];
        int k;
        if (r == 255)
            break;
        k = strict(mid + 3, row[i]);
        if (k >= 0) {
            int l = level(k);
            if (l < best) {
                best = l;
                id = k;
            }
        }
    }
    if (best == 294)
        reject(m);
    else
        m->result = id;
}

typedef struct { u8 id[10]; } DarkResults;
extern const DarkResults transforms;

void dark(Mix *m) {
    int x = m->id[0], y = m->id[1];
    int a = race(x), b = race(y);
    if (x == 245 || y == 245) {
        if (a == 23 || a == 24 || b == 23 || b == 24)
            reject(m);
        else if (x == 245)
            m->result = y;
        else
            m->result = x;
    } else if (a >= 25 && b >= 25) {
        if (a == b) {
            DarkResults list = transforms;
            int r = list.id[a - 25];
            if (r == 255) {
                if (x >= y)
                    x = y;
                m->result = shift(x, 1);
            } else
                m->result = capped(((unsigned)level(x) + level(y)) / 2 + 2, r);
        } else {
            if ((unsigned)level(x) < (unsigned)level(y))
                x = y;
            m->result = shift(x, 1);
        }
    } else {
        int l, k;
        if (b >= 25) {
            int t = x;
            x = y;
            y = t;
        }
        l = level(x);
        k = level(y);
        if (l < k) {
            if ((l + k) % 7 == 0) {
                m->result = shift(y, -1);
                race(m->result);
            } else
                slime(m);
        } else if ((l + k) % 3 != 0)
            slime(m);
        else
            m->result = shift(x, -1);
    }
}

void pair(Mix *m) {
    int x = m->id[0], y = m->id[1];
    int a = race(x), b = race(y);
    if (has_pascal(m, 2))
        cerberus(m);
    else {
        if (!inputs_allowed(m, 2)) {
            reject(m);
            return;
        }
        if (recipe_two(m))
            return;
        if (a >= 25 || b >= 25) {
            dark(m);
            if (x == 245 || y == 245)
                return;
        } else {
            int l = level(x), k = level(y);
            int code = table(0)[a * 25 + b];
            if (code == 255)
                reject(m);
            else if (code & 64) {
                int amount;
                int kind;
                switch (code & 15) {
                case 0:
                    family(m);
                    break;
                case 1:
                    if (race(x) != 10) {
                        int t = x;
                        x = y;
                        y = t;
                    }
                    amount = shift_amount(x, y);
                    if (!amount) {
                        reject(m);
                        break;
                    }
                    /* Nonzero shift table entries are +1, -1 or -2. */
                    switch (amount) {
                    case 1: kind = 4; break;
                    case -1: kind = 2; break;
                    case -2: kind = 3; break;
                    }
                    m->kind = kind;
                    m->result = shift(y, amount);
                    break;
                case 2:
                    m->result = element_pair(x, y);
                    break;
                case 3:
                    human(23, m);
                    break;
                case 4:
                    human(24, m);
                    break;
                }
            } else if (code & 128)
                m->result = 62 + (code & 15);
            else
                m->result = capped((l + k) / 2 + 2, code);
        }
        if (!output_allowed(m->result)) {
            reject(m);
            return;
        }
    }
    if (repeats(m, 2))
        slime(m);
}

void ordinary_three(Mix *m) {
    int i, a, b, k, r, sum;
    int boost = 8;
    const u8 *t;
    int c, index;
    for (i = 0; i < 3; i++)
        if (race(m->id[i]) >= 25)
            boost -= 4;
    order_three(m);
    a = group(m->id[0]);
    b = group(m->id[1]);
    if (a >= 8 || b >= 8)
        goto invalid;
    t = table(3);
    k = t[a * 8 + b];
    if (k == 255) {
        int last = m->id[2];
        m->id[2] = -1;
        pair(m);
        if (m->result == 255)
            goto bad;
        m->id[0] = m->result;
        m->id[1] = last;
        pair(m);
        if (m->result == 255) {
bad:
            reject(m);
            return;
        }
        m->result = shift(m->result, -1);
        return;
    }
    if (group(m->id[2]) >= 8) {
invalid:
        slime(m);
        return;
    }
    t = table(4);
    c = group(m->id[2]);
    index = c * 22 + k;
    r = t[index];
    if (r == 255) {
        int id;
        do {
            id = random_byte();
        } while ((unsigned)(id - 70) >= 105 || !output_allowed(id));
        m->result = id;
        m->kind = 5;
        return;
    }
    sum = 0;
    for (i = 0; i < 3; i++)
        sum += level(m->id[i]);
    boost += sum / 3;
    m->result = capped(boost, r);
}

void triple(Mix *m) {
    Mix orig = *m;
    int i, n, a, b, c;
    if (has_pascal(m, 3)) {
        cerberus(m);
        goto restore;
    }
    if (!inputs_allowed(m, 3))
        goto bad;
    if (all_undead(m))
        goto undead;
    if (recipe_three(m))
        goto check;
    if (high_group(m))
        goto invalid;
    if (group_check(m))
        goto bad;
    a = is_element(m->id[0]);
    b = is_element(m->id[1]);
    c = is_element(m->id[2]);
    n = a + b + c;
    switch (n) {
    case 0: ordinary_three(m); break;
    case 1: one_element(m); break;
    case 2: two_elements(m); break;
    case 3: three_elements(m); break;
    }
restore:
    for (i = 0; i < 3; i++)
        m->id[i] = orig.id[i];
check:
    if (repeats(m, 3))
        slime(m);
    if (!output_allowed(m->result))
        goto bad;
    return;
undead:
    for (i = 0; i < 3; i++)
        if (m->id[i] == 236)
            goto invalid;
    m->result = 236;
    m->kind = 7;
    return;
invalid:
    slime(m);
    return;
bad:
    reject(m);
}

/* Main. Race intervals run from first(r) up to first(r + 1). */
extern const u8 race_starts[];

int first(int r) {
    return race_starts[r];
}
