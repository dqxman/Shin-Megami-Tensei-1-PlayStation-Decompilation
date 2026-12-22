/* English v1.1, 0x80046FF0. Names are descriptive. Arguments whose
 * meanings are still uncertain are named by position. The test linker
 * resolves the disc paths and playback function to the original addresses. */
extern const char atlus[], opening1[], opening2[], game_over[];
extern const char terminal[], kongo[], ending[];
extern int play_stream(const char *, int, int, int, int, int, int);

int select_movie(unsigned movie, int option) {
    const char *path;
    int arg2, arg3 = 1, arg4 = 0, arg5 = 0;
    switch (movie) {
    case 0: path = atlus;     arg2 = 218; break;
    case 1: path = opening1;  arg2 = 285; break;
    case 2: path = opening2;  arg2 = 830; break;
    case 3: path = game_over; arg2 = 377; arg5 = 24; break;
    case 4: path = terminal;  arg2 = 61; arg3 = 0; arg4 = 16; arg5 = 20; break;
    case 5: path = kongo;     arg2 = 274; break;
    case 6: path = ending;    arg2 = 349; break;
    default: return -1;
    }
    return play_stream(path, arg2, arg3, arg4, arg5, 0, option);
}
