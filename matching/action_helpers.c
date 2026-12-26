/* OV0. Skill effect selection and battle formation entry. */
typedef unsigned char u8;
extern short effect_id, targets[];
extern int battle_position(int), level(int);
extern void place_in_formation(int,int), add_money(int), insert_name(const void *);
extern const void *unit_name(short);

/* Unlisted skills leave the caller's current effect unchanged. */
void skill_visual(short skill) {
    switch ((short)skill) {
    case 7:
    case 85:
        effect_id = 1;
        break;
    case 11:
    case 83:
        effect_id = 2;
        break;
    case 15:
        effect_id = 3;
        break;
    case 78:
    case 82:
        effect_id = 4;
        break;
    case 79:
        effect_id = 5;
        break;
    case 80:
        effect_id = 8;
        break;
    case 81:
        effect_id = 7;
        break;
    case 3:
    case 86:
        effect_id = 0;
        break;
    }
}

/* Prefer the requested formation position. A full formation keeps that position. */
void result_name(u8 *ctx, short actor, short free_entry) {
    struct Panel { u8 pad[4134]; short slots[24]; };
    short position = targets[(short)actor];
    struct Panel *p = *(struct Panel **)(ctx+52);
    short slot = p->slots[(short)actor];
    short i;
    if ((short)battle_position((short)position) != -1) {
        for (i = 0; i < 6; i++) {
            if ((short)battle_position((short)i) == -1) {
                position = i;
                break;
            }
        }
    }
    place_in_formation((short)slot, (short)position);
    if (!(short)free_entry)
        add_money(-32 * (short)level((short)slot));
    insert_name(unit_name((short)slot));
}
