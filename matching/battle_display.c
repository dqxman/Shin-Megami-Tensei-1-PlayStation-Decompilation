/* OV0. Display records and battle messages. */
typedef unsigned char u8;
#define PTR(p, n) (*(u8 **)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
extern int battle_flags(void), two_groups(void), enemy_music(void);
extern void start_track(int), show_single(u8 *, short), show_split(u8 *, short);
extern short audio_state[], previous_track;
extern int current_track(int);
extern void fade_track(int, int, int, int);

void reset_battle_audio(int mode) {
    audio_state[3] = 0;
    audio_state[1] = 0;
    audio_state[0] = 0;
    audio_state[2] = 0;
    audio_state[9] = 0;
    audio_state[5] = mode;
    audio_state[6] = 0;
}

void begin_battle_audio(void) {
    int old;
    previous_track = old = current_track(0);
    if (old != -1)
        fade_track(old, 35, 0, 4);
    if (audio_state[5]) {
        audio_state[7] = 11;
        start_track(11);
    }
    fade_track(11, 0, 28, 1);
}

void select_battle_audio(u8 *context) {
    u8 *display = PTR(context, 52);
    if (!S(display, 4238)) {
        S(display, 4238) = 1;
        audio_state[7] = enemy_music();
        start_track(audio_state[7]);
    }
}

void delay_battle_audio(u8 *context) {
    if (audio_state[8] <= 20) {
        if (audio_state[8] == 20)
            select_battle_audio(context);
        audio_state[8]++;
    }
}

void mark_enemy_display(u8 *context, int slot) {
    u8 *p = PTR(context, 52);
    p += 4 * (short)(slot - 16);
    S(PTR(PTR(p, 12), 52), 130) = 3;
}

int reserved_slot(int slot, u8 *context) {
    u8 *display = PTR(context, 52);
    short i;
    for (i = 0; i < 16; i++) {
        u8 *p = display;
        p += 2 * i;
        if (S(p, 4166) == (short)slot)
            return 1;
    }
    return 0;
}

int reserved_position(int position, u8 *context) {
    u8 *display = PTR(context, 52);
    short i;
    for (i = 0; i < 16; i++) {
        u8 *p = display;
        p += 2 * i;
        if (S(p, 4198) == (short)position)
            return 1;
    }
    return 0;
}

void display_groups(u8 *context) {
    if (two_groups())
        show_split(context, 0);
    else
        show_single(context, 0);
}

void refresh_groups(u8 *context) {
    if (two_groups())
        show_split(context, 1);
    else
        show_single(context, 1);
}

extern const void *battle_string(int);
extern void prepare_text(u8 *, const void *);
extern void render_text(u8 *, u8 *, int), render_alt(u8 *, u8 *, int);
extern void text_update(void);

void display_text(u8 *context, int mode) {
    u8 *display = PTR(context, 52);
    u8 *message = display + 4088;
    if (battle_flags() & 0x4000) {
        prepare_text(context, battle_string(328));
        mode = 2;
    }
    render_text(PTR(message, 4), display + 3988, (short)mode);
    *(void (**)(void))context = text_update;
}

void display_alt(u8 *context, short mode) {
    u8 *display = PTR(context, 52);
    u8 *message = display + 4088;
    if (battle_flags() & 0x4000) {
        prepare_text(context, battle_string(328));
        render_text(PTR(message, 4), display + 3988, 2);
    } else {
        render_alt(PTR(message, 4), display + 3988, (short)mode);
    }
    *(void (**)(void))context = text_update;
}

void route_battle_text(u8 *context, short mode) {
    if (battle_flags() & 0x200)
        display_text(context, (short)mode);
    else
        display_alt(context, (short)mode);
}

extern void expand_text(int, u8 *), draw_text(u8 *, int, int, int, int, int, int);
extern int text_width(u8 *);

void draw_command_help(u8 *context) {
    u8 *display = PTR(context, 52);
    u8 *panel = PTR(PTR(display, 3884), 52);
    u8 *buf = display + 3892;
    if (S(display, 3888)) {
        short lines;
        expand_text(S(display, 3890), buf);
        draw_text(buf, 28, 138, 5, 0, 22, 8);
        lines = (short)text_width(buf) / 21;
        {
            int height = 17;
            if (lines)
                height = 29;
            S(panel, 606) = height;
        }
        S(PTR(display, 3884), 60) = 1;
    } else {
        S(PTR(display, 3884), 60) = 0;
    }
}

extern int enemy_side(int), get_effect(void), can_inflict(int, int), max_mp(int);
extern void prepare_message(u8 *, int), set_effect(int), insert_name(const void *);
extern const void *unit_name(short);
extern int action_pair[];

void reflect_effect(u8 *context) {
    int message = 367;
    int effect;
    if (!(short)enemy_side(action_pair[1]))
        message = 366;
    insert_name(unit_name((short)action_pair[1]));
    prepare_message(context, message);
    display_alt(context, 1);
    action_pair[1] = action_pair[0];
    effect = get_effect();
    if ((unsigned short)effect && (unsigned short)effect != 65535) {
        set_effect(65535);
        if (can_inflict(action_pair[1], (unsigned short)effect) &&
            (!(effect & 4) || (short)max_mp(action_pair[1])))
            set_effect((unsigned short)effect);
    }
}
