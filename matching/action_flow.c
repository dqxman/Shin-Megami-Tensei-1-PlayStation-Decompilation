/* OV0. Per-actor action states and effect dispatch. */
typedef unsigned char u8;
typedef unsigned short u16;
#define S(p, n) (*(short *)((p)+(n)))
#define PTR(p, n) (*(u8 **)((p)+(n)))
#define STEP S(p,4100)
#define INDEX S(p,4236)
extern int command(int), action_count(int), interrupt_action(u8 *, short), enemy_side(int), status(int);
extern void set_ranking_mode(int), rank_party(int), rank_enemies(int), describe_action(u8 *,short,short);
extern void play_cue(int), action_effect(int,int), position_effect(short,short,int,short);
extern int effects_setting(void), actor_position(int);
extern u8 *create_action_sprite(int,int,int,int,int);
extern void set_sprite_frames(u8 *,int,int);
extern int sprite_state(u8 *);
extern void start_hit(u8 *,short), resolve_hit(u8 *,short), item_result(u8 *,short), skill_result(u8 *,short);
extern int consume_protection(int), hp_delta(int,int), living_enemies(void), human_survives(void);
extern void mask_status(int,int), set_message_fields(void), prepare_message(u8 *,int), display_alt(u8 *,short);
extern void mark_enemy_display(u8 *,int), insert_name(const void *), defeat(int);
extern const void *unit_name(short);
extern int ranking_mode(void), ranked_slot(int);
extern short hits[], effect_id, effect_x, targets[];
typedef struct { int source; short slot; u8 pad[18]; int damage; } Action;
extern Action action_pair;

int execute_action(u8 *ctx, short actor) {
    u8 *p = PTR(ctx, 52);
    short action = command((short)actor);
    short i;
    u16 side;
    int cue;
    int message;
    switch (STEP) {
    case 0:
        INDEX = 0;
        hits[0] = 0;
        set_ranking_mode(action_count((short)actor));
        if ((short)interrupt_action(ctx, (short)actor) == 1)
            return 0;
        /* The guest compares the low halfword by shifting it into the high half. */
        side = enemy_side((short)actor);
        if (status((short)actor) & 128)
            side = !((unsigned)side << 16);
        if (!((unsigned)side << 16))
            rank_enemies((short)actor);
        else
            rank_party((short)actor);
        describe_action(ctx, (short)actor, (short)side);
        break;
    case 1:
        if (S(p,4128) != 255)
            play_cue(S(p,4128));
        if (effect_id != 255 && !(short)effects_setting())
            action_effect(effect_id, 31);
        if (S(p,4124) != 255 && S(p,4124) >= 192) {
            action = actor_position(targets[(short)actor]);
            switch ((short)(S(p,4124)-192)) {
            case 0:
                position_effect((short)action, 0, 19, 1);
                break;
            case 15:
                for (i = 0; i < 6; i++)
                    position_effect((short)i, (short)(4*i), 19, 1);
                break;
            case 2:
                position_effect((short)action, 0, 19, 5);
                break;
            case 1:
                for (i = 0; i < 6; i++)
                    position_effect((short)i, (short)(4*i), 19, 5);
                break;
            case 3:
                for (i = 0; i < 6; i++)
                    position_effect((short)i, (short)(4*i), 19, 3);
                break;
            }
        } else if (S(p,4124) != 255) {
            PTR(p,0) = create_action_sprite(S(p,4124)+492,effect_x,80,26,0xf000000);
            set_sprite_frames(PTR(p,0),1,4);
            STEP = 2;
            break;
        }
        STEP = 3;
        break;
    case 2:
        if (sprite_state(PTR(p,0)) != 4)
            return 0;
        /* fall through */
    case 3:
    case 4:
        start_hit(ctx, (short)actor);
        break;
    case 5:
        resolve_hit(ctx, (short)actor);
        break;
    case 7:
        item_result(ctx, (short)actor);
        break;
    case 8:
        skill_result(ctx, (short)actor);
        break;
    case 9:
        action = action_pair.slot;
        if (consume_protection((short)action)) {
            mask_status((short)action, 0x3fff);
            hp_delta((short)action, action_pair.damage);
            set_message_fields();
            prepare_message(ctx,369);
            display_alt(ctx,1);
        } else {
            if ((short)enemy_side((short)action) == 1) {
                message = 344;
                mark_enemy_display(ctx, (short)action);
                cue = 83;
            } else {
                cue = (short)action < 4 ? 81 : 82;
                message = 341;
            }
            play_cue(cue);
            insert_name(unit_name((short)action));
            prepare_message(ctx,message);
            display_alt(ctx,1);
            defeat((short)action);
        }
        STEP = 10;
        break;
    case 10:
        if (!living_enemies() || !human_survives()) {
            STEP = 11;
            break;
        }
        STEP = 3;
        {
            u16 a = hits[0], b = INDEX;
            hits[0] = a+1;
            INDEX = b+1;
        }
        if (action == 4 && ranking_mode() != 0x8000) {
            if ((short)ranked_slot(INDEX) == -1)
                INDEX = 0;
            if (ranking_mode() <= hits[0])
                STEP = 11;
        } else {
            if (ranking_mode() <= INDEX)
                STEP = 11;
            if ((short)ranked_slot(INDEX) == -1)
                STEP = 11;
        }
        break;
    case 11:
        return 1;
    }
    return 0;
}
