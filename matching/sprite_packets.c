/* Main. Two sprite packets and two corresponding draw-mode packets. */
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
    short x, y, width, height, page, palette, mode, enabled;
    u8 u, v, red, green, blue, pad;
    short order;
} Draw;
extern unsigned *ordering_table;
extern void set_draw_mode(DrawMode *, int, int, int, void *);
extern void set_semitrans(Packet *, int), set_shading(Packet *, int);
extern void add_primitive(unsigned *, void *);

void setup_sprite(Sprite *p, Draw *draw) {
    int i;
    p->offset_x = draw->x-160;
    p->offset_y = draw->y-70;
    for (i = 0; i < 2; i++) {
        Packet *q;
        set_draw_mode(&p->modes[i],1,1,draw->page,0);
        q = &p->packets[i];
        q->x = p->offset_x;
        q->y = p->offset_y;
        q->u = draw->u;
        q->v = draw->v;
        q->width = draw->width;
        q->height = draw->height;
        q->red = draw->red;
        q->green = draw->green;
        q->blue = draw->blue;
        set_semitrans(q,draw->mode);
        set_shading(q,draw->enabled);
        q->palette = draw->palette;
    }
    p->u = draw->u;
    p->v = draw->v;
    p->width = draw->width;
    p->height = draw->height;
    p->page = draw->page;
    p->palette = draw->palette;
    p->order = draw->order;
}

void draw_sprite(Sprite *p) {
    Packet *q = &p->packets[p->buffer];
    DrawMode *mode = &p->modes[p->buffer];
    /* Set bits preserve the corresponding values in the selected packet. */
    if (!(p->flags & 1)) {
        q->x = p->offset_x;
        q->y = p->offset_y;
    }
    if (!(p->flags & 2)) {
        q->width = p->width;
        q->height = p->height;
    }
    if (!(p->flags & 4)) {
        q->u = p->u;
        q->v = p->v;
    }
    if (!(p->flags & 16))
        q->palette = p->palette;
    /* Alternating offsets can override even a preserved position. */
    if (!(p->flags & 32) && p->remaining) {
        if (!p->phase) {
            q->x = p->offset_x + p->dx;
            q->y = p->offset_y + p->dy;
        } else {
            q->x = p->offset_x - p->dx;
            q->y = p->offset_y - p->dy;
        }
        if (p->remaining != -1) {
            if (p->remaining > 0)
                p->remaining--;
        }
        p->phase ^= 1;
    }
    set_draw_mode(mode,1,1,p->page,0);
    /* Prepend the mode last so it runs before its sprite. */
    add_primitive(&ordering_table[p->order],q);
    add_primitive(&ordering_table[p->order],mode);
    p->buffer ^= 1;
}
