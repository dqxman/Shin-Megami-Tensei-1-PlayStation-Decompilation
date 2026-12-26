/* Main. Initial state of a 64-byte display object. */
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
extern void clear_bytes(void *, int);

void reset_object(Object *obj) {
    obj->update = 0;
    obj->secondary = 0;
    obj->alternate = 0;
    obj->parent = 0;
    obj->prev = 0;
    obj->next = 0;
    obj->priority = 0;
    obj->field28 = 0;
    obj->use_alternate = 0;
    obj->field36 = 0;
    obj->state = 0;
    obj->removable = 1;
    obj->removing = 0;
    obj->data = 0;
    obj->field48 = 0;
    clear_bytes(&obj->kind, 8);
}
