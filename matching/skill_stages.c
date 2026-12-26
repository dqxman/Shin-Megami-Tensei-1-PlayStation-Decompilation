/* OV0. Enemy stages move together. The first enemy group determines clamping. */
typedef unsigned char u8;
extern u8 *work;
extern const signed char stage_limits[];
extern int slot_group(int);
typedef struct {u8 pad[120]; short stage[8][3];} StageWork;
#define STAGE(type, group) (((StageWork *)work)->stage[type][group])

int change_stage(int type, int slot, int amount) {
    int group = slot_group(slot);
    int low, high, value, limited;
    if (!group)
        STAGE(type,0) += amount;
    else {
        STAGE(type,1) += amount;
        STAGE(type,2) += amount;
    }
    low = stage_limits[type*2];
    high = stage_limits[type*2+1];
    if (group)
        group = 1;
    value = STAGE(type,group);
    limited = 0;
    if (value < low) {
        value = low;
        limited = 1;
    } else if (value > high) {
        value = high;
        limited = 1;
    }
    if (limited) {
        if (!group)
            STAGE(type,0) = value;
        else {
            STAGE(type,1) = value;
            STAGE(type,2) = value;
        }
    }
    return limited;
}

int adjust_attack(int slot, int amount) {
    return change_stage(1, slot, amount);
}

int adjust_defense(int slot, int amount) {
    return change_stage(2, slot, amount);
}

int adjust_speed(int slot, int amount) {
    return change_stage(3, slot, amount);
}

int adjust_magic(int slot, int amount) {
    return change_stage(4, slot, amount);
}
