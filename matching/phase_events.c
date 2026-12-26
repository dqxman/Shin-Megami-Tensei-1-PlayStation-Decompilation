/* Resident field updates. The event flags use the IDs of the original script. */
typedef unsigned char u8;
typedef unsigned short u16;
extern int flag(unsigned), status(int), dungeon_mode(void);
extern void set_flag(unsigned), clear_flag(unsigned), mask_party_effects(int);
extern int changed_phase(void), phase_counter(void), add_counter_127b(int, int);
extern void clear_bit_1296(unsigned);

void update_flag_249(void) {
    if (dungeon_mode())
        clear_flag(249);
    else if (!(status(0) & 0xf070))
        set_flag(249);
}

void update_phase(void) {
    int changed = changed_phase();
    if (!flag(85) && flag(81) && changed && add_counter_127b(1, 1) >= 32)
        set_flag(85);
    if (!flag(82) && flag(75) && changed) {
        if (phase_counter() == 128)
            update_flag_249();
        else
            clear_flag(249);
    }
    if (!flag(88) && flag(87) && changed && add_counter_127b(2, 1) >= 80) {
        set_flag(88);
        clear_bit_1296(54);
        clear_bit_1296(57);
        clear_bit_1296(58);
        clear_bit_1296(59);
    }
    if (!dungeon_mode()) {
        int phase = phase_counter() & 255;
        if (!(phase_counter() & 0xf0))
            mask_party_effects(0xfeff);
        else if (phase == 128)
            mask_party_effects(0xffbf);
    }
}

extern void field_position(int *), field_region(int, int, int *, int *);
extern int suppressed(int), gated_check(int, int), get_meter(void);

int field_meter_check(void) {
    int p[10], row, other;
    field_position(p);
    field_region(p[2], p[3], &row, &other);
    if (suppressed(row))
        return 0;
    return gated_check(get_meter(), 1);
}

int field_mode_code(void) {
    if (flag(47))
        return 21;
    return 4;
}

int flag_236_code(void) {
    if (!flag(236))
        return 210;
    return 235;
}

int flag_236_label(void) {
    if (!flag(236))
        return 92;
    return 94;
}
