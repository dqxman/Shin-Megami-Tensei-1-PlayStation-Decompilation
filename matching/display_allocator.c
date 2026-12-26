/* Main. Allocate a display object and insert it in priority order. */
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
extern void init_sprite(void *);
extern void init_type_2(void *);
extern void init_type_3(void *);
extern void init_type_4(void *);
extern void init_type_5(void *);
extern void init_type_6(void *);
extern void init_type_7(void *);
extern void init_type_8(void *);
extern void init_type_9(void *);
extern void init_type_10(void *);

Object *allocate_display(Callback update, Callback secondary, Object *parent,
                         unsigned priority, int kind, int size) {
    Object *prev = *display_root;
    Object *obj = 0;
    void *data;
    /* Leave the queue untouched if the payload cannot be allocated. */
    if (read_index != write_index) {
        if (size > 0) {
            data = allocate_data(size);
            if (!data)
                return obj;
        } else {
            data = 0;
        }
        obj = available[read_index++];
        reset_object(obj);
        obj->data = data;
        obj->parent = parent;
        obj->update = update;
        obj->secondary = secondary;
        obj->priority = priority;
        obj->kind = kind;
        /* Insert after ties. The tail sentinel must have higher priority. */
        while (priority >= prev->next->priority)
            prev = prev->next;
        obj->prev = prev;
        obj->next = prev->next;
        prev->next->prev = obj;
        prev->next = obj;
        switch (kind) {
        case 0: break;
        case 1: init_sprite(obj->data); break;
        case 2: init_type_2(obj->data); break;
        case 3: init_type_3(obj->data); break;
        case 4: init_type_4(obj->data); break;
        case 5: init_type_5(obj->data); break;
        case 6: init_type_6(obj->data); break;
        case 7: init_type_7(obj->data); break;
        case 8: init_type_8(obj->data); break;
        case 9: init_type_9(obj->data); break;
        case 10: init_type_10(obj->data); break;
        }
        obj->active = 1;
        read_index &= 127;
    }
    return obj;
}
