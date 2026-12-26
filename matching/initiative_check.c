/* Compare battle initiative and return the mode consumed by build_queue. */
extern int phase_value(void), highest_party_stat(int), highest_enemy_stat(int), random_byte(void);

int opening_advantage(void) {
    short phase = phase_value();
    int party = highest_party_stat(5) / 2 + highest_party_stat(4) + (short)phase;
    int enemy = highest_enemy_stat(5) / 2 + highest_enemy_stat(4);
    int difference;
    short magnitude;
    enemy += ((short)(phase ^ 15) - 7) & 255;
    difference = (short)(party - enemy);
    magnitude = (party - enemy) & 0x7fff;
    if (!magnitude)
        return 0;
    if (difference < 0)
        magnitude = (magnitude ^ 0x7fff) + 1;
    if (((unsigned)random_byte() & 63) < (short)magnitude)
        return difference < 0 ? 0xc000 : 0x8000;
    return 0;
}
