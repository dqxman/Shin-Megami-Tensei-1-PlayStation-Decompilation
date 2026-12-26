/* Resident message record used by battle setup. */
unsigned char *message;

int read_group_mode(void) {
    return *(short *)(message + 40);
}
