/* Main. The archive queue processes up to 32 completed or inactive slots. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef struct Request Request;
struct Request {
    int state;
    u16 slot, temporary;
    int polls;
    u16 retries;
    short index;
    void *buffer, *provided, *destination;
    void **result;
    unsigned size, bytes;
    unsigned reserved[2];
    unsigned sectors;
    u8 keep, pad, position[4], padding[2];
    void (*callback)(Request *);
};
typedef struct {
    unsigned write, read;
    Request entries[32];
} Queue;
extern Queue archive_queue;
extern unsigned offsets[];
unsigned first_sector;
extern void sector_position(unsigned, u8 *);
extern void *allocate_data(int);
extern void release(void *);
extern int start_read(u8 *, unsigned, void *, int);
extern int poll_read(u8 *);
extern void stop_read(void);
extern void retry_read(void);
extern void reset_read(void);

void process_archive(void) {
    unsigned i;
    int status;
    u8 response[8];
    for (i = 0; i < 32; i++) {
        Request *r = &archive_queue.entries[archive_queue.read];
        switch (r->state) {
        case 1:
            sector_position(first_sector + (offsets[r->index] >> 11), r->position);
            r->sectors = (offsets[r->index + 1] - offsets[r->index]) >> 11;
            r->bytes = r->size = r->sectors << 11;
            r->buffer = r->provided;
            if (!r->buffer) {
                r->buffer = allocate_data(r->size);
                if (!r->buffer) {
                    r->state = 1;
                    return;
                }
            }
            r->destination = r->buffer;
            if (r->temporary)
                r->buffer = allocate_data(r->bytes + 32);
            r->state = 2;
            /* Fall through. */
        case 2:
            if (!start_read(r->position, r->sectors, r->buffer, 128)) {
                r->state = 8;
                return;
            }
            r->state = 3;
            r->polls = 0;
            /* Fall through. */
        case 3:
            r->polls++;
            status = poll_read(response);
            if (r->polls >= 240 || status == -1) {
                if (!r->provided) {
                    release(r->destination);
                    r->destination = 0;
                }
                if (r->temporary) {
                    release(r->buffer);
                    r->buffer = 0;
                }
                r->state = 9;
                r->retries++;
                stop_read();
                return;
            }
            if (status != 0)
                return;
            if (r->temporary) {
                r->state = 6;
                return;
            }
            r->state = 5;
            /* Fall through. */
        case 5:
        finish:
            if (r->result)
                *r->result = r->buffer;
            if (r->callback)
                r->callback(r);
            if (r->keep)
                break;
            r->state = 4;
            break;
        case 6:
            release(r->buffer);
            r->buffer = 0;
            r->state = 5;
            r->buffer = r->destination;
            goto finish;
        case 8:
            retry_read();
            return;
        case 9:
            if (poll_read(response) == -1) {
                r->state = 1;
                reset_read();
            }
            return;
        case 4: case 7:
        default:
            break;
        }
        if (++archive_queue.read == 32)
            archive_queue.read = 0;
    }
}
