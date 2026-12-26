/* Main. Change a single update callback and count pending removals. */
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

int set_object_callback(Object *p, Callback update) {
    if (!p)
        return -1;
    if (p->use_alternate == 1)
        return -2;
    p->saved_selector = p->use_alternate;
    p->use_alternate = 1;
    p->alternate = update;
    return 0;
}

int restore_object_callback(Object *p) {
    if (!p)
        return -1;
    /* This guard checks the saved selector, even on repeated restores. */
    if (p->saved_selector == 1)
        return -2;
    p->use_alternate = p->saved_selector;
    p->alternate = 0;
    return 0;
}

int count_pending_removals(void) {
    int i, count = 0;
    Object *p = objects;
    for (i = 0; i < 128; i++, p++) {
        if (p->removing)
            count++;
    }
    return count;
}
