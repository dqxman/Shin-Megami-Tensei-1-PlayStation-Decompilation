/* Main. Archive block copies and the two slots used by the request queue. */
typedef struct {
    int current, previous;
} ArchiveSlot;

extern ArchiveSlot archive_slots[2];
extern void *allocate_data(int);
extern void *copy_bytes(void *, const void *, int);
extern void *fill(void *, int, int);

void *copy_archive_block(const unsigned *block, int include_header) {
    unsigned count = block[0];
    const unsigned *length = &block[count + 1];
    unsigned size = *length;
    void *dest;

    if (include_header == 1)
        size += (count + 2) * sizeof(*block);
    else
        block = length + 1;
    dest = allocate_data(size);
    copy_bytes(dest, block, size);
    return dest;
}

void reset_archive_slots(void) {
    fill(archive_slots, -1, sizeof(archive_slots));
}

int archive_slot_matches(int id, int slot) {
    ArchiveSlot *base = archive_slots;
    return id == base[slot].current;
}

void set_archive_slot(int id, int slot) {
    ArchiveSlot *base = archive_slots;
    base[slot].previous = base[slot].current;
    base[slot].current = id;
}
