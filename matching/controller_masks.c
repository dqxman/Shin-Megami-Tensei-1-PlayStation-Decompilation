/* Main. Return a complete button mask or the packet address for one port. */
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

int pressed_buttons(int port) {
    Controller *base = controllers;
    return base[port].pressed;
}

int repeat_buttons(int port) {
    Controller *base = controllers;
    return base[port].repeat;
}

Packet *controller_packet(int port) {
    return &packets[port];
}
