/* OV0. Advance one phase of a hit. The outer action loop owns STEP. */
typedef unsigned char u8;
typedef unsigned short u16;
#define S(p,n) (*(short *)((p)+(n)))
#define STEP S(p,4100)
#define PHASE S(p,4102)
#define INDEX ((short *)p)[4236/2]
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern Action action_pair;
#define HIT action_pair
extern short status_only, hit_flag;
extern int command(int), selected_skill(int), ranked_slot(int), incapacitated(int);
extern int physical_base(int,int), get_effect(void), status(int), block_action(int *);
extern int attack_column(int), resolve_affinity(int,int), scale_effect(int,int), hp_delta(int,int);
extern int hp(int), special_enemy(void), enemy_side(int);
extern void item_field(int,int,void *), set_effect(int), set_skill(int,int), skill_base(int *);
extern void set_message_fields(void), prepare_message(u8 *,int), display_alt(u8 *,short);
extern void refresh_groups(u8 *), insert_name(const void *), status_attempt(int *,int);
extern void reflect_effect(u8 *), apply_damage(u8 *), add_status_bits(int,int), describe_status(u8 *,short);
extern const void *unit_name(short);

void resolve_hit(u8 *ctx, short actor) {
    u8 *p = *(u8 **)(ctx+52);
    short action = command((short)actor);
    int id = selected_skill((short)actor);
    short target = ranked_slot(INDEX);
    int status_effect;
    int code, message;
    if (action == 8)
        item_field(id,12,&id);
    switch (PHASE) {
    /* The shared packet survives across calls until phase 7 selects the next step. */
    case 0:
        set_effect(0);
        HIT.source = (short)actor;
        HIT.target = (short)target;
        HIT.damage = 0;
        HIT.result = 1;
        hit_flag = 0;
        if (action == 4 || action == 5 || action == 10) {
            status_only = 0;
            PHASE = 1;
            if (incapacitated((short)target))
                STEP = 10;
        } else if ((id >= 21 && id <= 30) || (id >= 64 && id <= 72)) {
            status_only = 1;
            PHASE = 3;
        } else {
            status_only = 0;
            PHASE = 2;
        }
        break;
    case 1:
        HIT.damage = physical_base((short)actor,(short)target);
        if (!HIT.damage)
            PHASE = 8;
        else
            PHASE = 4;
        break;
    case 2:
        if (action == 8) {
            /* Temporarily expose the mapped skill to the damage calculator. */
            int saved = selected_skill((short)actor);
            id = saved;
            item_field(id,12,&id);
            set_skill((short)actor,(u16)id);
            skill_base((int *)&HIT);
            set_skill((short)actor,(u16)saved);
        } else {
            skill_base((int *)&HIT);
        }
        if (HIT.damage == 65535) {
            if (HIT.message != -1) {
                set_message_fields();
                prepare_message(ctx,HIT.message);
                display_alt(ctx,1);
            }
            if (HIT.result == 1 && (id == 116 || id == 117))
                refresh_groups(ctx);
            STEP = 11;
        } else if (!HIT.damage)
            PHASE = 8;
        else
            PHASE = 4;
        break;
    case 3:
        insert_name(unit_name((short)HIT.target));
        status_attempt((int *)&HIT,id);
        if (HIT.message != -1) {
            prepare_message(ctx,HIT.message);
            display_alt(ctx,1);
        }
        status_effect = get_effect();
        if ((u16)status_effect == 65535) {
            if (status(HIT.target) & 0xc000)
                STEP = 10;
            else
                PHASE = 8;
        } else if (!(u16)status_effect)
            PHASE = 9;
        else if (HIT.message != -1)
            PHASE = 10;
        else
            PHASE = 4;
        break;
    case 4:
        if (!block_action((int *)&HIT)) {
            if (status_only == 1)
                PHASE = 10;
            else
                PHASE = 5;
        } else if (HIT.message == 366) {
            reflect_effect(ctx);
            PHASE = 10;
        } else
            PHASE = 9;
        break;
    /* Affinity 0 nullifies the hit, 13/14 reflect it and 15 restores HP. */
    case 5:
        code = resolve_affinity(HIT.target,attack_column(HIT.source));
        HIT.damage = scale_effect(HIT.damage,code);
        switch (code) {
        /* The shared packet survives across calls until phase 7 selects the next step. */
    case 0:
            PHASE = 9;
            break;
        case 15:
            hp_delta(HIT.target,HIT.damage);
            PHASE = 9;
            break;
        case 13:
        case 14:
            reflect_effect(ctx);
            /* fall through */
        default:
            if (!HIT.damage)
                PHASE = 8;
            else
                PHASE = 10;
            break;
        }
        break;
    case 10: {
        int effect;
        if ((short)hp(HIT.target) <= 0 || (status(HIT.target) & 0xc000)) {
            STEP = 10;
            break;
        }
        apply_damage(ctx);
        effect = get_effect();
        if (!(u16)effect || (u16)effect == 65535)
            PHASE = 7;
        else if (special_enemy() && (effect & 0xf8c0) && HIT.target >= 16) {
            if (status_only == 1)
                PHASE = 9;
            else if ((short)hp(HIT.target) <= 0)
                PHASE = 7;
            else
                STEP = 10;
        } else {
            add_status_bits(HIT.target,(u16)effect);
            if ((short)hp(HIT.target) <= 0)
                PHASE = 7;
            else
                PHASE = 6;
        }
        break;
    }
    case 8:
        message = 338;
        if ((short)enemy_side(HIT.target) == 1)
            message = 337;
        insert_name(unit_name((short)HIT.target));
        prepare_message(ctx,message);
        display_alt(ctx,1);
        PHASE = 7;
        break;
    case 9:
        message = 340;
        if ((short)enemy_side(HIT.target) == 1)
            message = 339;
        insert_name(unit_name((short)HIT.target));
        prepare_message(ctx,message);
        display_alt(ctx,1);
        PHASE = 7;
        break;
    case 6:
        describe_status(ctx,(short)actor);
        PHASE = 7;
        break;
    case 7:
        if ((short)hp(HIT.target) <= 0 || (status(HIT.target) & 0xc000))
            STEP = 9;
        else
            STEP = 10;
        break;
    }
}
