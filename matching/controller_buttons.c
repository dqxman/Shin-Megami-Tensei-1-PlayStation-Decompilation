/* Main. The button argument is a bit index in one of the three masks. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef struct {
    u16 previous, held, repeat, pressed;
    u8 ticks, reload, enabled, reserved;
} Controller;

extern Controller controllers[2];

int button_held(int port, int button) {
    Controller *base = controllers;
    return (base[port].held >> button) & 1;
}

int button_pressed(int port, int button) {
    Controller *base = controllers;
    return (base[port].pressed >> button) & 1;
}

int button_repeat(int port, int button) {
    Controller *base = controllers;
    return (base[port].repeat >> button) & 1;
}

void set_controller_enabled(int port, int enabled) {
    Controller *base = controllers;
    base[port].enabled = enabled;
}
