typedef unsigned char u8;
typedef unsigned short u16;
typedef struct { int source, target, message, result, index, reserved, damage; } Action;
extern void add_status_bits(int slot, int mask);
extern int change_base_stat();
extern void dismiss_slot(int slot);
extern void fill_hp(int i);
extern void fill_mp(int i);
extern int full_hp(int slot);
extern int full_mp(int slot);
extern int hp(int i);
extern int hp_to_max(int i, int delta);
extern int incapacitated(int i);
extern void item_field(int id, int k, void *dst);
extern int level(int i);
extern void mask_status(int slot, int mask);
extern int maximum_hp(int i);
extern int mp_to_max(int i, int delta);
extern int normalize_base_stat();
extern int random_byte(void);
extern int record_id(int i);
extern void refresh_row(int i);
extern void remember(int id);
extern int rounded_div(int value, int d);
extern void set_hp(int i, int v);
extern int status(int i);

typedef void (*ItemHandler)(Action *);
extern ItemHandler item_handlers[];

/* Field 12 holds the effect ID. The packet retains the zero-based table index. */
void execute_item(Action *hit, int id) {
    int effect, index;
    item_field(id, 12, &effect);
    index = effect - 128;
    if (index >= 0) {
        hit->message = -1;
        hit->result = 1;
        hit->index = index;
        item_handlers[index](hit);
    }
}

/* This item permits overhealing up to twice max HP, but never 999. */
void overcharge_hp(Action *hit) {
    int target = hit->target;
    int maximum = (short)maximum_hp(target);
    if (!incapacitated(target)) {
        int roll = random_byte();
        short current = hp(target);
        int bonus = rounded_div((short)level(target), 2);
        int value = 2*((roll & 7)+1) + (short)current + bonus;
        if (value >= 999 || value > 2*maximum) {
            value = maximum / 2;
            add_status_bits(target, 0x800);
        }
        set_hp(target, value);
    } else
        hit->result = 0;
}

void restore_both(Action *hit) {
    int target = hit->target;
    int amount = 0;
    if (!incapacitated(target)) {
        if (!full_hp(target)) {
            amount = rounded_div((short)maximum_hp(target), 8) + 8;
            hp_to_max(target, amount);
        }
        if (!full_mp(target)) {
            amount = 2*((random_byte() & 7)+1) + rounded_div((short)level(target), 4);
            mp_to_max(target, amount);
        }
    }
    if (!amount)
        hit->result = 0;
}

void restore_and_cure(Action *hit) {
    int target = hit->target;
    int changed = 0;
    if (!incapacitated(target)) {
        if (!full_hp(target)) {
            fill_hp(target);
            changed++;
        }
        if (!full_mp(target)) {
            fill_mp(target);
            changed++;
        }
        if (status(target) & 0x38ff) {
            mask_status(target, 0xc700);
            changed++;
        }
    }
    if (!changed)
        hit->result = 0;
}

void item_revive_partial(Action *hit) {
    int target = hit->target;
    if ((status(target) & 0xc000) == 0x4000) {
        if (random_byte() & 63) {
            int value;
            mask_status(target, 256);
            value = (short)maximum_hp(target) / 8;
            if (!value)
                value = 1;
            set_hp(target, value);
            remember((short)record_id(target));
            hit->message = 292;
        } else {
            add_status_bits(target, 0x8000);
            hit->message = 149;
        }
    } else
        hit->result = 0;
}

void item_revive_full(Action *hit) {
    int target = hit->target;
    if (incapacitated(target)) {
        if (random_byte() & 127) {
            mask_status(target, 256);
            fill_hp(target);
            remember((short)record_id(target));
            hit->message = 293;
        } else {
            add_status_bits(target, 0x8000);
            hit->message = 149;
            if (target >= 4) {
                int id = record_id(target);
                if ((u16)(id-32) >= 3 && (u16)id != 139)
                    dismiss_slot(target);
            }
        }
    } else
        hit->result = 0;
}

/* Six entries share this body. Valid stat selectors overwrite the
   fallback register in both stat helpers. */
void raise_stat_item(Action *hit) {
    int target = hit->target;
    int healed = 0, raised = 0;
    if (!incapacitated(target)) {
        int stat = hit->index - 8;
        if (normalize_base_stat(target, stat) < 40) {
            change_base_stat(target, stat, 1);
            refresh_row(target);
            raised = 1;
        }
        if (!full_hp(target)) {
            fill_hp(target);
            remember((short)record_id(target));
            healed = 1;
        }
    }
    if (!raised) {
        if (healed == 1)
            hit->message = 287;
        if (!healed)
            hit->result = 0;
    }
}
