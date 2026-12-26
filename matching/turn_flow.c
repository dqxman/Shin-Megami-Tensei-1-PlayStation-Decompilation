/* OV0 battle turn controller. The display holds a phase and a queue cursor. */
typedef unsigned char u8;
typedef unsigned short u16;
#define S(p, n) (*(short *)((p)+(n)))
#define DISPLAY(ctx) (*(u8 **)((ctx)+52))
extern int status(int), random15(void);
extern void set_command(int, int), prepare_message(u8 *, int), display_text(u8 *, int);
extern void insert_name(const void *);
extern const void *unit_name(short);

int interrupt_action(u8 *ctx, short slot) {
    u8 *p = DISPLAY(ctx);
    int state = (u16)status((short)slot);
    if (state & 128)
        return 0;
    if ((state & 2) && random15() % 40 < 10) {
        set_command((short)slot, 9);
        insert_name(unit_name((short)slot));
        prepare_message(ctx, 371);
        display_text(ctx, 1);
        S(p, 4100) = 11;
        return 1;
    }
    if ((state & 1) && random15() % 40 < 20) {
        insert_name(unit_name((short)slot));
        prepare_message(ctx, 370);
        display_text(ctx, 1);
        S(p, 4100) = 11;
        return 1;
    }
    return 0;
}

extern void publish_party_commands(u8 *), enemy_commands(u8 *), build_queue(void);
extern int last_turn(void), turn_slot(int), can_act(int), execute_action(u8 *, short);
extern int actor_position(int), apply_formation(void), two_groups(void), living_enemies(void);
extern void clear_actor(int), refresh_row(int), hide_empty_groups(u8 *), clear_actors(void);
extern int human_survives(void), flag(unsigned), battle_flags(void);
extern void add_battle_flags(int), clear_battle_flags(int), set_battle_mode(int), round_recovery(void);
extern short audio_state[];
extern void resume_battle(void);

void run_turns(u8 *ctx) {
    u8 *p = DISPLAY(ctx);
    short slot, i;
    switch (S(p, 4098)) {
    case 0:
        S(p, 4132) = 0;
        publish_party_commands(ctx);
        enemy_commands(ctx);
        build_queue();
        S(p, 4130) = last_turn();
        S(p, 4098) = 1;
        /* fall through */
    case 1:
        slot = turn_slot(S(p, 4132));
        if ((short)can_act((short)slot)) {
            S(p, 4098) = 2;
            S(p, 4100) = 0;
        } else
            S(p, 4098) = 3;
        break;
    case 2:
        slot = turn_slot(S(p, 4132));
        if ((short)execute_action(ctx, (short)slot))
            S(p, 4098) = 3;
        break;
    case 3:
        slot = turn_slot(S(p, 4132));
        if ((short)slot < 16) {
            short pos = actor_position((short)slot);
            if (pos != -1)
                clear_actor((short)pos);
        }
        apply_formation();
        for (i = 0; i < 4; i++)
            refresh_row((short)i);
        if (two_groups() == 1)
            hide_empty_groups(ctx);
        if (!living_enemies()) {
            S(p, 4096) = 13;
            S(p, 4098) = 0;
            audio_state[0] = 3;
        } else if (!human_survives()) {
            add_battle_flags(0x2000);
            S(p, 4096) = 13;
            S(p, 4098) = 0;
            audio_state[0] = 2;
            clear_actors();
            if (!flag(254)) {
                audio_state[1] = 2;
                S(p, 4096) = 14;
            }
        } else if (battle_flags() & 0x2200) {
            S(p, 4098) = 0;
            S(p, 4096) = 13;
            break;
        } else if (++S(p, 4132) > S(p, 4130)) {
            S(p, 4132) = 0;
            round_recovery();
            set_battle_mode(0);
            clear_battle_flags(128);
            if (battle_flags() & 0x4000) {
                prepare_message(ctx, 328);
                display_text(ctx, 0);
                S(p, 4098) = 1;
                S(p, 4096) = 12;
            } else
                S(p, 4096) = 5;
        } else
            goto next_turn;
        if (S(p, 4240))
            *(void (**)(void))ctx = resume_battle;
        break;
next_turn:
        S(p, 4098) = 1;
    }
}
