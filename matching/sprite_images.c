/* Main. Sprite initialization and status-dependent image selection. */
typedef unsigned char u8;
typedef struct {
    unsigned tag;
    u8 red, green, blue, code;
    short x, y;
    u8 u, v;
    short palette, width, height;
} Packet;
typedef struct { unsigned words[3]; } DrawMode;
typedef struct {
    Packet packets[2];
    DrawMode modes[2];
    short buffer, page, palette, offset_x, offset_y, width, height;
    u8 u, v;
    short order;
    u8 pad[10];
    short dx, dy, remaining, phase;
    u8 pad2[12];
    unsigned flags;
    u8 pad3[4];
    short x, y, slot, step, delay, state;
} Sprite;
typedef struct {
    short width, height;
    u8 u, v;
    short page, palette;
    short extra;
} Image;
extern void init_packet(Packet *);
extern int status(int), hp(int), maximum_hp(int);
extern const Image images[];

void init_sprite(Sprite *p) {
    int i;
    for (i = 0; i < 2; i++)
        init_packet(&p->packets[i]);
    p->dx = 0;
    p->dy = 0;
    p->remaining = 0;
    p->buffer = 0;
    p->flags &= ~1;
    p->flags &= ~2;
    p->flags &= ~4;
    p->flags &= ~8;
    p->flags &= ~16;
    p->flags &= ~32;
}

Image image_info(int index) {
    Image image;
    image = *(images + index);
    return image;
}

int image_index(short slot) {
    int flags = (unsigned short)status(slot);
    short current = hp(slot);
    short maximum = maximum_hp(slot);
    /* Enemy low HP takes priority over lesser statuses. Party low HP comes last. */
    if (slot < 16) {
        if (flags & 0x8000)
            return 1;
        if (flags & 0x4000)
            return 1;
    } else {
        if (flags & 0x8000)
            return 2;
        if (flags & 0x4000)
            return 2;
    }
    if (slot >= 16 && current < (maximum >> 2))
        return 2;
    if (flags & 0x2000)
        return 4;
    if (flags & 0x1000)
        return 5;
    if (flags & 0x0800)
        return 16;
    if (flags & 0x0400)
        return 6;
    if (flags & 0x0200)
        return 7;
    if (flags & 0x0100)
        return 18;
    if (flags & 0x0080)
        return 9;
    if (flags & 0x0040)
        return 12;
    if (flags & 0x0020)
        return 13;
    if (flags & 0x0010)
        return 10;
    if (flags & 0x0008)
        return 11;
    if (flags & 0x0004)
        return 17;
    if (flags & 0x0002)
        return 14;
    if (flags & 0x0001)
        return 15;
    if (slot < 16 && current < (maximum >> 2))
        return 2;
    return 0;
}
