/* OV0. Prepare the action message and choose the animation, cue and screen X. */
typedef unsigned char u8;
typedef unsigned short u16;
struct Display {
    u8 pad[4100];
    short step;
    u8 pad2[22];
    short anim, other, cue;
};
extern short effect_id, effect_x, skill_messages[];
extern u8 gear_effects[][2], skill_effects[][3], item_effects[][2];
extern int selected_skill(int), status(int), command(int), get_gear(int,int);
extern int enemy_side(int), two_groups(void), group_living(int), fallback_group(int), effects_setting(void);
extern const void *unit_name(short);
extern const u16 *item_text(int), *skill_text(int);
extern void insert_name(const void *), insert_item(const void *), insert_skill(const void *);
extern void item_field(int,int,void *), skill_visual(short), result_name(u8 *,short,short), fall(int);
extern void prepare_message(u8 *,int), display_text(u8 *,int);

void describe_action(u8 *ctx, short actor, short side) {
    struct Display *p = *(struct Display **)(ctx+52);
    short skill = selected_skill((short)actor);
    int flags = status((short)actor);
    int message;
    int effect;
    int gear;
    short none = 255;
    effect_id = none;
    effect_x = -1;
    p->cue = 255;
    p->anim = 255;
    p->other = 255;
    insert_name(unit_name((short)actor));
    p->step = 1;
    /* The caller supplies one of the battle commands 4 through 12. */
    switch (command((short)actor)) {
    case 4:
        gear = get_gear((short)actor,0);
        p->anim = gear_effects[gear][0];
        p->cue = gear_effects[gear][1];
        message = 361;
        break;
    case 5:
        gear = get_gear((short)actor,1);
        p->anim = gear_effects[gear][0];
        p->cue = gear_effects[gear][1];
        message = 360;
        break;
    case 10:
        p->cue = gear_effects[0][1];
        message = 331;
        break;
    case 8:
        item_field((short)skill,12,&effect);
        if ((short)skill < 189 || (unsigned)(effect-32) < 24)
            side = enemy_side((short)actor);
        insert_item(item_text((short)skill));
        if (effect < 128) {
            p->anim = skill_effects[effect][(short)side];
            p->cue = skill_effects[effect][2];
            skill_visual((short)effect);
        } else {
            p->anim = item_effects[effect-128][0];
            p->cue = item_effects[effect-128][1];
        }
        message = 124;
        break;
    case 7:
    case 11:
        if ((short)skill < 64) {
            if ((u16)(skill-32) < 24)
                side = enemy_side((short)actor);
            if ((u16)(skill-32) < 3)
                effect_x = -2;
            insert_skill(skill_text((short)skill));
            message = 145;
            if (flags & 4)
                p->anim = 255;
            else {
                p->anim = skill_effects[(short)skill][(short)side];
                skill_visual((short)skill);
            }
        } else {
            message = skill_messages[(short)skill-64];
            p->anim = skill_effects[(short)skill][(short)side];
            skill_visual((short)skill);
        }
        p->cue = skill_effects[(short)skill][2];
        display_text(ctx,1);
        break;
    case 6:
        result_name(ctx,(short)actor,0);
        message = 233;
        p->step = 11;
        break;
    case 9:
        message = 371;
        p->step = 11;
        break;
    case 12:
        fall((short)actor);
        insert_name(unit_name((short)actor));
        message = 356;
        p->step = 11;
        break;
    }
    prepare_message(ctx,message);
    if (!two_groups())
        effect_x = 160;
    else if ((short)actor < 16) {
        if (group_living(0) && group_living(1) && effect_x == -2)
            effect_x = 160;
        else if (!(short)fallback_group((short)actor))
            effect_x = 115;
        else
            effect_x = 205;
    } else if ((short)actor < 20)
        effect_x = 115;
    else
        effect_x = 205;
    if ((short)effects_setting() == 1)
        p->anim = 255;
    display_text(ctx,1);
}
