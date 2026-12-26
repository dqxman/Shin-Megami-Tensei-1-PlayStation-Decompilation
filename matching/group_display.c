/* OV0. Initial placement and refresh of enemy display objects. */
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
typedef struct Object Object;
typedef void (*Callback)(Object *);
struct Object {
    Callback update, secondary, alternate;
    Object *parent, *prev, *next;
    unsigned priority;
    unsigned field28, use_alternate, field36, state;
    short removable;
    unsigned short removing;
    unsigned field48;
    void *data;
    int kind;
    short active, pad2;
};
typedef struct { u8 pad[12]; Object *enemies[8]; } Display;
extern int status(int), present(int);
extern void *fill(void *, int, unsigned);
extern Object *create_enemy_display(short, short, short, short, int, int);

void show_single(u8 *ctx, short refresh) {
    Display *p = *(Display **)(ctx+52);
    short live[8];
    short count = 0;
    short i, start;
    Sprite *sprite;
    fill(live,0,sizeof(live));
    for (i = 0; i < 8; i++) {
        short flags = status((short)i+16);
        if (!((short)flags & 0xc000) && present((short)i+16)) {
            live[(short)i] = 1;
            count++;
        }
    }
    /* All eight slots get objects. Only live slots advance the next position. */
    start = 160 - 8*(short)count;
    count = 0;
    for (i = 0; i < 8; i++) {
        if (!(short)refresh) {
            p->enemies[(short)i] = create_enemy_display((short)i,
                (short)(start+16*(short)count),16,(short)(3*(short)count),14,0x34000);
        } else {
            sprite = p->enemies[(short)i]->data;
            sprite->state = 0;
            sprite->x = start+16*(short)count;
            sprite->delay = 3*(short)count;
        }
        if (live[(short)i])
            count++;
    }
}

void show_split(u8 *ctx, short refresh) {
    Display *p = *(Display **)(ctx+52);
    short start[2];
    short live[2][4];
    short center[2];
    short count = 0;
    short group, i, index;
    Sprite *sprite;
    fill(live,0,sizeof(live));
    /* Each bank of four has its own center and starts at delay zero. */
    center[0] = 115;
    center[1] = 205;
    for (group = 0; group < 2; group++) {
        for (i = 0; i < 4; i++) {
            index = i+(short)(16+4*(short)group);
            if (!(status((short)index) & 0xc000) && present((short)index)) {
                live[(short)group][(short)i] = 1;
                count++;
            }
        }
        start[(short)group] = center[(short)group] - 8*(short)count;
        count = 0;
    }
    for (group = 0; group < 2; group++) {
        for (i = 0; i < 4; i++) {
            index = 4*(short)group+i;
            if (!(short)refresh) {
                p->enemies[(short)index] = create_enemy_display((short)index,
                    (short)(start[(short)group]+16*(short)count),16,(short)(3*(short)count),14,0x31000);
            } else {
                sprite = p->enemies[(short)index]->data;
                sprite->state = 0;
                sprite->x = start[(short)group]+16*(short)count;
                sprite->delay = 3*(short)count;
            }
            if (live[(short)group][(short)i])
                count++;
        }
        count = 0;
    }
}
