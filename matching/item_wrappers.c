/* Main. Item IDs in field 12 dispatch order, effects 144 through 150. */
typedef struct { int source, target, message, result, index, reserved, damage; } Action;
extern void party_item_effect(Action *, short, int);

void party_item_214(Action *hit) {
    party_item_effect(hit, 0x01, 303);
}

void party_item_218(Action *hit) {
    party_item_effect(hit, 0x02, 304);
}

void party_item_219(Action *hit) {
    party_item_effect(hit, 0x04, 305);
}

void party_item_220(Action *hit) {
    party_item_effect(hit, 0x08, 306);
}

void party_item_221(Action *hit) {
    party_item_effect(hit, 0x10, 307);
}

void party_item_222(Action *hit) {
    party_item_effect(hit, 0x20, 308);
}

void party_item_224(Action *hit) {
    party_item_effect(hit, 0x40, 309);
}
