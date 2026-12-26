/* Main. Schedule and process inclusive display priority ranges. */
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
extern Object objects[128];
typedef struct { unsigned low, high; } Range;
extern struct { Range ranges[4]; unsigned count; } pending_ranges;
extern void remove_display(Object *);
void process_ranges(void);

void schedule_range(unsigned low, unsigned high) {
    pending_ranges.ranges[pending_ranges.count].low = low;
    pending_ranges.ranges[pending_ranges.count].high = high;
    pending_ranges.count++;
    process_ranges();
}

void process_ranges(void) {
    Object *p;
    unsigned low, high;
    /* Pop the newest bounds before walking the priority-sorted list. */
    while (pending_ranges.count) {
        pending_ranges.count--;
        high = pending_ranges.ranges[pending_ranges.count].high;
        low = pending_ranges.ranges[pending_ranges.count].low;
        p = objects;
        while (p->priority <= high) {
            if (p->priority >= low)
                remove_display(p);
            /* Removal unlinks p but leaves its own next pointer intact. */
            p = p->next;
            if (!p)
                break;
        }
    }
}
