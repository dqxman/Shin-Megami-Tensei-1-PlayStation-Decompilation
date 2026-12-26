/* Main. A word-sized output length and a one-byte marker precede the stream. */
typedef unsigned char u8;

unsigned rle_size(const unsigned *src) {
    return *src;
}

unsigned decode_rle(u8 *dst, const unsigned *src) {
    unsigned written = 0;
    unsigned size = *src;
    const u8 *p = (const u8 *)(src + 1);
    u8 marker = *p++;

    do {
        if (*p == marker) {
            u8 value, count;
            unsigned i;
            p++;
            value = *p++;
            count = *p++;
            for (i = 0; i < count; i++) {
                *dst++ = value;
                written++;
            }
        } else {
            *dst++ = *p++;
            written++;
        }
    } while (written < size);
    return written;
}
