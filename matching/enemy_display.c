/* OV0. Enemy display creation and per-frame callback. */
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
typedef struct {
    short width, height;
    u8 u, v;
    short page, palette;
    short extra;
} Image;
typedef struct {
    short x, y, width, height, page, palette, mode, enabled;
    u8 u, v, red, green, blue, pad;
    short order;
} Draw;
#define PAGE(i) (16 | (((704 - 64*(i).page) & 1023) >> 6))
#define PALETTE(i) ((((480 + ((short)(i).palette >> 4)) * 64) | ((i).palette & 15)))
extern Object **display_root;
extern short display_enabled;
extern Object *allocate_display(Callback, Callback, Object *, unsigned, int, int);
extern Image image_info(int);
extern void init_sprite(Sprite *), setup_sprite(Sprite *,Draw *);
extern int image_index(short), status(int), present(int), special_enemy(void);
extern void draw_sprite(Sprite *);
void update_enemy_display(Object *);

Object *create_enemy_display(short index, short x, short y, short delay, int unused, int priority) {
    Draw draw;
    Image image;
    Object *obj = allocate_display(update_enemy_display,0,*display_root,priority,0,sizeof(Sprite));
    Sprite *p;
    if (!obj)
        return 0;
    p = obj->data;
    display_enabled = 1;
    p->slot = index+16;
    p->delay = delay;
    p->step = 0;
    p->state = 0;
    image = image_info((short)index);
    draw.x = p->x = x;
    draw.y = p->y = y+16;
    draw.width = image.width;
    draw.height = 0;
    draw.u = image.u;
    draw.v = image.v;
    draw.page = PAGE(image);
    draw.palette = PALETTE(image);
    draw.mode = 0;
    draw.enabled = 1;
    draw.order = 26;
    draw.blue = draw.green = draw.red = 128;
    init_sprite(p);
    setup_sprite(p,&draw);
    p->flags &= ~1;
    p->flags &= ~2;
    p->flags &= ~4;
    p->flags &= ~8;
    p->flags &= ~16;
    p->flags &= ~32;
    return obj;
}

void update_enemy_display(Object *obj) {
    Sprite *p = obj->data;
    Sprite *sprite = p;
    Image image;
    short steps[] = {7,4,3,2};
    short index;
    if (sprite->state == 3)
        index = 19;
    else
        index = image_index(sprite->slot);
    image = image_info((short)index);
    sprite->u = image.u;
    sprite->v = image.v;
    sprite->page = PAGE(image);
    sprite->palette = PALETTE(image);
    switch (p->state) {
    case 0:
        p->step = 0;
        sprite->height = 0;
        sprite->offset_y = p->y-70;
        sprite->offset_x = p->x-160;
        {
            short active = present(p->slot);
            if ((status(p->slot) & 0xc000) || !(short)active)
                p->state = 2;
            else
                p->state = 1;
        }
        break;
    case 1:
        if (p->delay < 0) {
            sprite->height += steps[p->step];
            sprite->offset_y -= steps[p->step];
            p->step++;
            if (sprite->height >= 16)
                p->state = 2;
        } else {
            p->delay--;
        }
        break;
    case 3:
        sprite->offset_y -= 6;
        if (sprite->offset_y < -86)
            p->state = 2;
        break;
    case 2:
        break;
    }
    if (obj->active > 0 && !special_enemy() && display_enabled)
        draw_sprite(sprite);
}
