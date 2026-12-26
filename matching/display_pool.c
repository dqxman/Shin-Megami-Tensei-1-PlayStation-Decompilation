/* Main. Initialize the display pool and return removed objects to the queue. */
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
extern Object *available[128];
short read_index, write_index;
extern void *allocate_data(int);
extern void reset_object(Object *);
extern Object objects[128];
Object *endpoints[2];
typedef struct { unsigned low, high; } Range;
extern struct { Range ranges[4]; unsigned count; } pending_ranges;
extern void tail_callback(Object *);
extern void release(void *);

void pool_init(Callback update, int size) {
    Object *tail, *p;
    int i;
    for (i = 0; i < 128; i++) {
        reset_object(&objects[i]);
        available[i] = &objects[i];
    }

    /* Slots zero and one stay out of the free queue as list sentinels. */
    p = objects;
    tail = p + 1;
    p->update = update;
    p->prev = 0;
    p->next = tail;
    p->priority = 0;
    p->data = allocate_data(size);
    p++;
    p->update = tail_callback;
    p->prev = objects;
    p->next = (Object *)-1;
    p->priority = -1;

    pending_ranges.count = 0;
    read_index = 2;
    write_index = 0;
    display_root = endpoints;
    endpoints[0] = objects;
    display_root[1] = p;
}

void reclaim(void) {
    int i;
    Object *p = objects;
    for (i = 0; i < 128; p++, i++) {
        if (p->state == 2) {
            switch (p->removing) {
            case 2:
                /* Wait one more sweep before releasing the payload. */
                p->removing = 1;
                break;
            case 1:
                p->state = 0;
                p->removing = 0;
                release(p->data);
                p->data = 0;
                available[write_index++] = p;
                write_index &= 127;
                break;
            }
        }
    }
}
