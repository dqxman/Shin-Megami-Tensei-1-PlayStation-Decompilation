/* OV0. Command lists, selection, and help messages. */
typedef unsigned char u8;
#define PTR(p, n) (*(u8 **)((p) + (n)))
#define S(p, n) (*(short *)((p) + (n)))
extern const short main_commands[], human_commands[], demon_commands[];

const short *command_list(int slot) {
    if (!(short)slot)
        return main_commands;
    if ((short)slot >= 4)
        return demon_commands;
    return human_commands;
}

int menu_command(int slot, int index) {
    return command_list((short)slot)[(short)index];
}

extern int command_available(int, int, int *);
extern void enable_option(u8 *, int, int);

void enable_commands(u8 *menu, short slot) {
    const short *list = command_list((short)slot);
    int i, error;
    for (i = 0; i < 5; i++) {
        if (command_available((short)slot, list[i], &error))
            enable_option(menu, (short)i, 1);
        else
            enable_option(menu, (short)i, 0);
    }
}

void select_command(u8 *context, int slot, int action) {
    u8 *display = PTR(context, 52);
    const short *list = command_list((short)slot);
    short i;
    for (i = 0; i < 5; i++) {
        if (list[i] == (short)action) {
            S(display, 1624) = i;
            return;
        }
    }
    S(display, 1624) = 0;
}

extern int random15(void), saved_command(int), get_gear(int, int);
extern void set_group_slot(int, int), set_command(int, int);

void auto_command(short slot) {
    int error;
    set_group_slot((short)slot, (short)(16 + 4 * (random15() % 2)));
    if ((short)slot < 4) {
        if ((short)saved_command((short)slot) == 5 &&
            command_available((short)slot, 5, &error))
            set_command((short)slot, 5);
        else if (get_gear((short)slot, 0) >= 0)
            set_command((short)slot, 4);
        else
            set_command((short)slot, 9);
    } else {
        set_command((short)slot, 10);
    }
}

extern int command(int), selected_skill(int);
extern void adjust_reservation(u8 *, short, int);

void undo_command(u8 *context) {
    u8 *display = PTR(context, 52);
    short action = command(S(display, 4132));
    short skill = selected_skill(S(display, 4132));
    if (action == 8)
        adjust_reservation(context, skill, 1);
    if (action == 6 || (action == 7 && skill == 61)) {
        u8 *p = display;
        p += 2 * S(display, 4132);
        S(p, 4166) = -1;
        p = display;
        p += 2 * S(display, 4132);
        S(p, 4198) = -1;
    }
}

extern void copy_text(const void *, u8 *), expand_text(int, u8 *);
extern void close_text(void), remove_window(u8 *);
extern u8 *create_window(int, int, int, int, int, int, int, int);
extern int toggle_help(u8 *, short);

void prepare_text(u8 *context, const void *text) {
    copy_text(text, PTR(context, 52) + 3988);
}

void prepare_message(u8 *context, int id) {
    expand_text(id, PTR(context, 52) + 3988);
}

void end_message(u8 *context) {
    (void)context;
    close_text();
}

void create_help_window(u8 *context) {
    u8 *display = PTR(context, 52);
    u8 *window = create_window(24, 136, 272, 17, 2, -1, 0xf000000, 9);
    PTR(display, 3884) = window;
    S(window, 60) = 0;
    S(display, 3888) = 0;
    S(display, 3890) = 0;
}

void remove_help_window(u8 *context) {
    remove_window(PTR(PTR(context, 52), 3884));
}

void set_help_message(u8 *context, int id) {
    S(PTR(context, 52), 3890) = id;
}

/* The three five-entry command lists supply only actions 4 through 12. */
void command_help(u8 *context, int index) {
    u8 *display = PTR(context, 52);
    short id;
    switch ((short)menu_command(S(display, 4132), (short)index)) {
    case 4: id = 754; break;
    case 10: id = 757; break;
    case 5: id = 755; break;
    case 6: id = 82; break;
    case 7: id = 759; break;
    case 8: id = 681; break;
    case 9: id = 756; break;
    case 11: id = 758; break;
    case 12: id = 760; break;
    }
    set_help_message(context, id);
    toggle_help(context, 0);
}
