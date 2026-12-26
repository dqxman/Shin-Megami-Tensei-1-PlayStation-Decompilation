/* OV0. Battle help and reservation counts. */
typedef unsigned char u8;
typedef unsigned short u16;
extern int pressed(int, int);
extern void end_message(u8 *);

int toggle_help(u8 *context, short close) {
    u8 *p = *(u8 **)(context + 52);
    int result;
    if (!close) {
        if (pressed(0, 12))
            *(u16 *)(p + 3888) ^= 1;
        result = *(u16 *)(p + 3888) ^ 1;
    } else {
        end_message(context);
        result = 1;
        *(u16 *)(p + 3888) = 0;
    }
    *(u16 *)(p + 4088) = result;
    return result;
}

void adjust_reservation(u8 *context, short id, int delta) {
    u8 *display = *(u8 **)(context + 52);
    short i = 0;
    /* The original compares an unsigned byte with -1, so 255 is searchable. */
    int empty = -1;
    for (; i < 70; i++) {
        u8 *p = display + 2*i;
        int item = p[3586];
        if (item == empty)
            return;
        if (item == id) {
            p[3587] += delta;
            return;
        }
    }
}
