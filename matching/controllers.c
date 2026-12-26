/* Main. The two ports share one two-byte command buffer. */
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
u8 command[2];
extern void clear_bytes(void *, int);
extern void init_buffers(u8 *, u8 *);
extern void set_command(int, u8 *, int);
extern void start_input(void);
void reset_controllers(void);

void init_controllers(void) {
    clear_bytes(packets, sizeof(packets));
    clear_bytes(command, sizeof(command));
    init_buffers((u8 *)&packets[0], (u8 *)&packets[1]);
    set_command(0, command, sizeof(command));
    set_command(16, command, sizeof(command));
    start_input();
    reset_controllers();
}

void reset_controller(int port) {
    Controller *base = controllers;
    Controller *pad = &base[port];
    pad->previous = 0xffff;
    pad->held = 0;
    pad->repeat = 0;
    pad->pressed = 0;
    pad->ticks = 0;
    pad->reload = 0;
}

void reset_controllers(void) {
    int port;
    for (port = 0; port < 2; port++) {
        reset_controller(port);
        controllers[port].enabled = 1;
    }
}
