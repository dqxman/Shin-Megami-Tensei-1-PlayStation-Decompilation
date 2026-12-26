/* OV0. Equipment, attack types and command restrictions. */
typedef unsigned char u8;
typedef unsigned short u16;
extern int command(int), selected_skill(int), get_gear(int, int), skill_affinity(int);
extern void item_field(int, int, void *);
extern int count_from_row(int), normal_count(int), record_id(int), target_type(int);
extern int usable_skill_count(int), count_skills(int, int), status(int);
extern int filter_bag(int, void *), command_error(void);

int attack_column(int slot) {
    int value, skill;
    switch (command(slot)) {
    case 4:
        item_field(get_gear(slot, 0), 7, &value);
        return value;
    case 5:
        item_field(get_gear(slot, 6), 7, &value);
        return value;
    case 7:
    case 11:
        skill = selected_skill(slot);
affinity:
        return skill_affinity(skill);
    case 8:
        item_field(selected_skill(slot), 12, &value);
        skill = value;
        if (skill < 128)
            goto affinity;
        return 65535;
    case 6:
    case 9:
    case 12:
        return 65535;
    default:
        return 0;
    }
}

int command_available(int slot, int action, int *error) {
    int weapon;
    *error = -1;
    switch (action) {
    case 4:
        if (get_gear(slot, 0) < 0) {
            *error = 354;
            return 0;
        }
        break;
    case 5:
        weapon = get_gear(slot, 1);
        if (weapon < 0 || (get_gear(slot, 6) < 0 && (unsigned)(weapon - 78) >= 2)) {
            *error = 354;
            return 0;
        }
        break;
    case 11:
        if (!usable_skill_count(slot)) {
            *error = 357;
            return 0;
        }
        break;
    case 7:
        if (!count_skills(slot, 64)) {
            *error = 143;
            return 0;
        }
        if (status(slot) & 0x704) {
            *error = 144;
            return 0;
        }
        break;
    case 8:
        if (!filter_bag(1024, 0)) {
            *error = 115;
            return 0;
        }
        break;
    case 9:
    case 10:
    case 12:
        break;
    case 6:
        weapon = command_error();
        if (weapon) {
            *error = weapon;
            return 0;
        }
        break;
    }
    return 1;
}

int action_count(int slot) {
    int value = selected_skill(slot);
    int row, action = command(slot);
    switch (action) {
    case 4:
    case 5:
        if (action == 4)
            value = 0;
        else
            value = 1;
        value = get_gear(slot, value);
        item_field(value, 4, &value);
        return count_from_row(value);
    case 7:
    case 11:
skill:
        row = target_type(value);
        if ((unsigned)row >= 128)
            return -1;
        return count_from_row(row);
    case 8:
        if (value < 64)
            return 1;
        item_field(value, 12, &value);
        if (value < 0)
            return -1;
        if (value < 64)
            goto skill;
        return 1;
    case 10:
        return normal_count((short)record_id(slot));
    case 6:
    case 9:
    case 12:
        return -1;
    default:
        return 0;
    }
}

extern int group_effects(int), party_effects(void);
extern void mask_party_effects(int);
extern u8 *work;
#define EFFECT (*(u16 *)(work + 212))

int block_action(int *ctx) {
    int target = ctx[1], actor = ctx[0], damage = ctx[6];
    u16 effect = EFFECT;
    int flags, action, value;
    ctx[2] = -1;
    flags = group_effects(target);
    action = command(actor);
    if (damage < 0 || effect == 65535)
        return 0;
    if ((flags & 4) && actor >= 4 && action == 11)
        goto cancel;
    value = selected_skill(actor);
    if (action == 7) {
        if (flags & 1)
            goto blocked;
    } else if ((action == 4 || action == 10) && (flags & 2)) {
        goto blocked;
    }
    if (target < 16 && (party_effects() & 1) && action == 7) {
        mask_party_effects(0xfffe);
        goto blocked;
    }
    if (action == 7 || action == 11 || action == 8) {
        if (action == 8)
            item_field(value, 12, &value);
        if (value >= 128)
            return 0;
        if (((flags & 8) && skill_affinity(value) == 2) ||
            ((flags & 16) && skill_affinity(value) == 3))
            goto cancel;
    }
    return 0;
blocked:
    ctx[2] = 366;
    return 1;
cancel:
    ctx[6] = 0;
    EFFECT = 0;
    return 1;
}
