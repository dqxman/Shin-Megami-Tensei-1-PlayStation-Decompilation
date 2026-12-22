/* English v1.1, 0x8003022C. This is one callback, not the entire battle engine.
 * Keep the reloads because helper calls may change the global pointer. */
typedef unsigned char u8;
extern u8 *battle_context;
extern const char battle_start_label[];
extern void update_field_motion(u8 *);
extern void update_field_objects(u8 *);
extern void debug_print(const char *);

void battle_start(void) {
    update_field_motion(battle_context);
    update_field_objects(battle_context);
    u8 *state = battle_context;
    if (*(short *)(state + 0x5bb2) == 0)
        *(unsigned *)(state + 8) |= 0x20;
    debug_print(battle_start_label);
}
