/* Resident display and name fields used in the action loop. */
typedef unsigned char u8;
typedef unsigned short u16;
#define PTR(p,n) (*(u8 **)((p)+(n)))
u8 *turn_panel, *party;
extern int record_id(int);
extern const u16 *demon_text(int);
extern const void *name_buffer[];

void mark_actor(int position, int value) {
    u8 *p = (u8 *)(1188 * (short)position + (unsigned)PTR(turn_panel, 52));
    p[212] = value;
}

void clear_actor(int position) {
    mark_actor((short)position, 0);
}

void clear_actors(void) {
    short i;
    for (i = 0; i < 6; i++)
        mark_actor((short)i, 0);
}

const u16 *human_name(int index) {
    return (const u16 *)(party + (0xba8 + 18*index));
}

const void *unit_name(short index) {
    if ((short)index < 0)
        index = 0;
    if ((short)index < 4)
        return human_name((short)index);
    return demon_text((short)record_id((short)index));
}

void insert_name(const void *name) {
    name_buffer[0] = name;
}

int effects_setting(void) {
    return *(short *)(party + 4904);
}

int sprite_state(u8 *ctx) {
    return PTR(ctx,52)[833];
}

void set_sprite_frames(u8 *ctx, int first, int last) {
    u8 *p = PTR(ctx,52);
    p[834] = first;
    p[835] = last;
}

extern void spawn_effect(int,int,int,int,int,int,int,int,int);

void position_effect(short pos, short delay, int type, short effect) {
    short col = (short)pos % 3;
    short row = (short)pos / 3;
    short x = 17 + (short)col * 96;
    short y = 152 + (short)row * 36;
    spawn_effect((short)x, (short)y,
                 96, 36, (short)effect, 55, (short)delay, 5, type);
}
