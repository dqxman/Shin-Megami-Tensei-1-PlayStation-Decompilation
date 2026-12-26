/* Shop control state from OV4. Functions take validated menu inputs. */
typedef unsigned char u8;
#define W(b, o) (*(int *)((b) + (o)))
#define H(b, o) (*(short *)((b) + (o)))
#define PTR(b, o) (*(u8 **)((b) + (o)))
#define ITEM(c) W(c, 0x50)
#define QTY(c) W(c, 0x68)
extern u8 *party;
extern const u8 *stock_ptrs[];
extern int buy_value(int), sell_value(int), category(int), owned_count(int),
    change_count(int, int);
extern int any_regular(void), equipped_count(short *, int), get_gear(int, int);
extern void item_field(int, int, void *), add_money(int), set_gear(int, int, int);
extern void refresh(int), refresh_row(int), message_item(int), message_total(int);

const u8 *stock(int i) {
    return stock_ptrs[i];
}

int cash(void) {
    return W(party, 0xba0);
}

int has_cash(int n) {
    return W(party, 0xba0) >= n;
}

int swap_slot(int person, int slot, int item, int row) {
    int delta = -1, was;
    if (item == -1)
        delta = 1;
    was = get_gear(person, slot);
    if (was != -1)
        change_count(was, 1);
    change_count(item, delta);
    set_gear(person, slot, item);
    if (row)
        refresh_row(person);
    else
        refresh(person);
    return 1;
}

int wearing_any(void) {
    short id;
    for (id = 0; id < 256; id++)
        if (equipped_count(0, id))
            return 1;
    return 0;
}

int has_goods(void) {
    return any_regular() || wearing_any();
}

int commit_buy(u8 *c) {
    int unit = buy_value(ITEM(c));
    change_count(ITEM(c), QTY(c));
    add_money(-unit * QTY(c));
    return 1;
}

int commit_sell(u8 *c) {
    int unit = sell_value(ITEM(c));
    change_count(ITEM(c), -QTY(c));
    add_money(unit * QTY(c));
    return has_goods();
}

int worn_needed(u8 *c) {
    int count = owned_count(ITEM(c));
    return QTY(c) + equipped_count(0, ITEM(c)) - count;
}

int special_list(u8 *c) {
    int i = W(c, 0x48);
    if (i == 39 || i == 36 || i == 7 || i == 37 || i == 9 || i == 10 || i == 38)
        return 1;
    return 0;
}

int slot_for(int id) {
    int k = category(id);
    if (k & 1)
        return 0;
    if (k & 2)
        return 1;
    if (k & 4)
        return 6;
    if (k & 8)
        return 2;
    if (k & 16)
        return 3;
    if (k & 32)
        return 4;
    if (k & 64)
        return 5;
    return 0;
}

int affordable(int id, int qty) {
    unsigned unit = buy_value(id);
    return (unsigned)cash() >= unit * qty;
}

int gear_mask(int id) {
    return category(id) & 127;
}

int ceiling(int n, int d) {
    return n / d + (n % d != 0);
}

int sell_limit(int id) {
    int balance = cash();
    int price = sell_value(id);
    int bound = ceiling(999999 - balance, price);
    int owned = owned_count(id);
    if (owned <= bound)
        return owned;
    return bound;
}

int worn_lock(int id) {
    int bits = 0, cat = category(id);
    item_field(id, 6, &bits);
    if (cat != 4 && (bits & 256))
        return 1;
    return 0;
}

int quantity(u8 *p) {
    return H(p, 0x1b8);
}

int set_mode(u8 *p, int mode) {
    if (H(p, 0x1ba) != (short)mode) {
        H(p, 0x1ba) = mode;
        return 1;
    }
    return 0;
}

int default_qty(u8 *c) {
    return H(c, 0x34) == 2 ? sell_limit(ITEM(c)) : 1;
}

int line_total(u8 *c) {
    int unit = H(c, 0x34) == 1 ? buy_value(ITEM(c)) : sell_value(ITEM(c));
    u8 *dialog = PTR(c, 0x24);
    int count;
    if (dialog && H(dialog, 0x2c) == 1)
        count = (short)quantity(PTR(dialog, 0x34));
    else
        count = default_qty(c);
    return count * unit;
}

int set_quote(u8 *c, int unit) {
    message_item(ITEM(c));
    message_total(unit * QTY(c));
    return 1;
}

u8 *active_list(u8 *c) {
    u8 *list = PTR(c, 4);
    if (list && H(list, 0x2c) == 1)
        return PTR(list, 0x34);
    return 0;
}

int chosen(u8 *c) {
    return (c + H(active_list(c), 0x26))[0xd6c];
}

extern int wearer_code(int), alignment(int);
extern u8 *message;

/* Include worn items in the filter, but report the loose count. */

typedef struct { u8 id, count; } BagEntry;
typedef struct {
    u8 before_bag[0xc08];
    BagEntry bag[256];
} ShopInventory;

#define ITEMS (((ShopInventory *)party)->bag)

int filter_owned(int mask, BagEntry *out) {
    int i, count = 0;
    for (i = 0; i < 256; i++) {
        if (owned_count(ITEMS[i].id) && (category(ITEMS[i].id) & mask)) {
            if (out)
                *out++ = ITEMS[i];
            count++;
        }
    }
    return count;
}

int fits(int id, int person) {
    int gender = 0, side = 0;
    int sex, band, ok;
    item_field(id, 0, &gender);
    item_field(id, 1, &side);
    sex = (short)wearer_code(person);
    band = alignment(person);
    ok = 0;
    if ((sex == 0 && (gender & 128)) || (sex == 1 && (gender & 64))) {
        if ((band == 0 && (side & 1)) || (band == 1 && (side & 2)) ||
            (band == 2 && (side & 4)))
            ok = 1;
    }
    return ok;
}

int has_gear(int list) {
    const u8 *p = stock(list) + 1;
    int count = *stock(list) + 1;
    short i;
    for (i = 0; i < (short)count; i++)
        if (gear_mask(p[i]))
            return 1;
    return 0;
}

void message_total(int total) {
    W(message, 0) = total;
}

void message_item(int id) {
    H(message, 22) = id;
}
