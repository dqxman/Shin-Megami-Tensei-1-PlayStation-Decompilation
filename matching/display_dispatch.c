/* Main. Unlink display objects and run the update and drawing passes. */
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
Object **display_root;
extern Object objects[128];
#define END ((Object *)-1)
extern void draw_sprite(void *);
extern void draw_type_2(void *);
extern void draw_type_3(void *);
extern void draw_type_4(void *);
extern void draw_type_5(void *);
extern void draw_type_6(void *);
extern void draw_type_7(void *);
extern void draw_type_8(void *);
extern void draw_type_9(void *);
extern void draw_type_10(void *);

void remove_display(Object *obj) {
    Object *p;
    if (!obj || obj->removing)
        return;
    for (p = *display_root; p->next != END; p = p->next)
        if (p == obj)
            break;
    if (p != obj || !obj->removable)
        return;
    switch (obj->state) {
    case 0: obj->removing = 1; break;
    case 1: obj->removing = 2; break;
    case 2: return;
    }
    /* The callback sees the removal marker before the links change. */
    if (obj->secondary)
        obj->secondary(obj);
    obj->state = 2;
    obj->removable = 0;
    obj->next->prev = obj->prev;
    obj->prev->next = obj->next;
}

void dispatch_display(void) {
    int i;
    Object *p = objects;
    for (i = 0; i < 128; i++, p++) {
        if (p->state != 2)
            p->state = 0;
    }
    for (p = *display_root; p->next != END; p = p->next) {
        if (p->state != 2) {
            Callback cb;
            p->state = 1;
            cb = p->use_alternate != 1 ? p->update : p->alternate;
            if (cb)
                cb(p);
        }
    }
    /* Callbacks can unlink objects. Restart at the current head. */
    for (p = *display_root; p->next != END; p = p->next) {
        if (p->active > 0) {
            switch (p->kind) {
            case 0: break;
            case 1: draw_sprite(p->data); break;
            case 2: draw_type_2(p->data); break;
            case 3: draw_type_3(p->data); break;
            case 4: draw_type_4(p->data); break;
            case 5: draw_type_5(p->data); break;
            case 6: draw_type_6(p->data); break;
            case 7: draw_type_7(p->data); break;
            case 8: draw_type_8(p->data); break;
            case 9: draw_type_9(p->data); break;
            case 10: draw_type_10(p->data); break;
            }
        }
    }
}
