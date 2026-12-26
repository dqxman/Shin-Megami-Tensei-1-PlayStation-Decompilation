/* Main. Button masks in each controller packet are active low. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef struct {
    u16 previous, held, repeat, pressed;
    u8 ticks, reload, enabled, reserved;
} Controller;
typedef struct {
    u8 status, type;
    u16 buttons;
    u8 data[30];
} Packet;

extern Controller controllers[2];
extern Packet packets[2];
extern void reset_controller(int);
extern int pad_ready(int);

void poll_controllers(void) {
    int i;
    for (i = 0; i < 2; i++) {
        Controller *base = controllers;
        int id = i << 4;
        int port = i;
        Packet *packet = &packets[i];
        Controller *pad;

        /* Keep the base separate from the byte offset on GCC 2.8.1. */
        __asm__ ("" : "=r" (base) : "0" (base));
        pad = (Controller *)(i * sizeof(*pad) + (unsigned)base);
        if (packet->status) {
            reset_controller(i);
            continue;
        }
        /* Preserve the port across the SDK call. Both constraints emit no code. */
        __asm__ volatile ("" : : "r" (port));
        switch (packet->type >> 4) {
        case 2: case 4: case 5: case 7:
        default:
            if (pad_ready(id & 0xf0) && pad->enabled)
                break;
            /* Fall through. */
        case 1: case 3: case 6: case 8:
            reset_controller(port);
            continue;
        }

        pad->held = ~packet->buttons;
        pad->pressed = pad->held & ~pad->previous;
        if (pad->previous != pad->held)
            pad->reload = 2;
        if (pad->held & pad->previous) {
            if (pad->ticks >= 4) {
                pad->ticks = pad->reload;
                pad->reload = 4;
                pad->repeat = pad->held;
            } else {
                pad->repeat = 0;
                pad->ticks++;
            }
        } else {
            pad->ticks = 0;
            pad->reload = 2;
            pad->repeat = pad->pressed;
        }
        pad->previous = pad->held;
    }
}
