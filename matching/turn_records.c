/* Resident battle command history and party checks. */
typedef unsigned char u8;
typedef unsigned short u16;
extern u8 *party;
extern int formation(int), present(int), status(int);
extern void set_command(int,int);

void publish_command(int slot, int action) {
    u8 *p = party;
    p += 124 * slot;
    p[20] = action;
}

int saved_command(int slot) {
    u8 *p = party;
    p += 124 * slot;
    return (signed char)p[20];
}

void reset_commands(void) {
    short i;
    for (i = 0; i < 16; i++) {
        int action = 10;
        if ((short)i < 4)
            action = 4;
        set_command((short)i, (u16)action);
        publish_command((short)i, (u16)action);
    }
}

int actor_position(int slot) {
    short n = 0, i;
    for (i = 0; i < 6; i++) {
        if (formation((short)i) == (short)slot)
            return (short)n;
        n++;
    }
    return -1;
}

int human_survives(void) {
    int i;
    for (i = 0; i < 4; i++)
        if (present(i) && !(status(i) & 0xe000))
            return 1;
    return 0;
}
