/* Main. Apply alternate display callbacks and restore the prior selector. */
typedef struct Object Object;
typedef void (*Callback)(Object *);
struct Object {
    Callback update, secondary, alternate;
    Object *parent, *prev, *next;
    unsigned priority;
    unsigned field28, use_alternate, saved_selector, state;
    short removable;
    unsigned short removing;
    unsigned field48;
    void *data;
    int kind;
    short active, pad2;
};
extern Object objects[128];
/* Only the flag words of these two payloads are accessed here. */
typedef struct { unsigned char pad[112]; unsigned flags; } Sprite;
typedef struct { unsigned char pad[224]; unsigned flags; } Type7;
typedef struct { unsigned low, high; Callback update; } Override;
typedef struct { unsigned low, high; } Range;
extern struct { Override ranges[4]; unsigned count; } overrides;
extern struct { Range ranges[4]; unsigned count; } restores;

void install_alternate(void) {
    Object *p;
    unsigned low, high;
    /* Pop newest first. An active override keeps its original selector. */
    while (overrides.count) {
        overrides.count--;
        high = overrides.ranges[overrides.count].high;
        low = overrides.ranges[overrides.count].low;
        p = objects;
        while (p->priority <= high) {
            if (p->priority >= low && p->use_alternate != 1) {
                p->alternate = overrides.ranges[overrides.count].update;
                p->saved_selector = p->use_alternate;
                p->use_alternate = 1;
                if (p->kind == 7)
                    ((Type7 *)p->data)->flags |= 0x20;
                if (p->kind == 1)
                    ((Sprite *)p->data)->flags |= 0x20;
            }
            p = p->next;
            if (!p)
                break;
        }
    }
}

void restore_alternate(void) {
    Object *p;
    unsigned low, high;
    /* Restore the selector and clear the flag even if it was set earlier. */
    while (restores.count) {
        restores.count--;
        high = restores.ranges[restores.count].high;
        low = restores.ranges[restores.count].low;
        p = objects;
        while (p->priority <= high) {
            if (p->priority >= low && p->use_alternate == 1) {
                p->use_alternate = p->saved_selector;
                p->alternate = 0;
                if (p->kind == 7)
                    ((Type7 *)p->data)->flags &= ~0x20;
                if (p->kind == 1)
                    ((Sprite *)p->data)->flags &= ~0x20;
            }
            p = p->next;
            if (!p)
                break;
        }
    }
}
