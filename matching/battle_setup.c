/* OV0. Allocate and initialize the shared battle state. */
typedef unsigned char u8;
typedef unsigned short u16;
extern u8 *work, *party;
extern u8 *allocate(int);
extern void zero(void *, int);
extern int read_group_mode(void);

void init_battle_work(void) {
    int i;
    short *p;
    zero(work = allocate(288), 288);
    p = (short *)work;
    for (i = 0; i < 2; i++)
        p[82+i] = p[84+i] = 8;
    {
        int empty = -1;
        p = (short *)work;
        for (i = 7; i >= 0; i--)
            p[43+i] = empty;
    }
    ((short *)work)[3] = read_group_mode();
}

extern int random_byte(void);
extern void mask_status(int, int);
extern const u16 recovery_masks[], recovery_chances[];

void round_recovery(void) {
    int i, j;
    for (i = 0; i < 6; i++) {
        u8 *row = party;
        int slot;
        row += 2*i;
        slot = *(short *)(row + 0xbf0);
        if (slot >= 0) {
            for (j = 0; j < 4; j++)
                if ((unsigned)random_byte() < recovery_chances[j])
                    mask_status(slot, recovery_masks[j]);
        }
    }
    /* Clear bit 6 on slots 0 and 1 even when absent from formation. */
    mask_status(0, 0xffbf);
    mask_status(1, 0xffbf);

    i = 0;
    {
        const u16 *chances = recovery_chances;
        for (; i < 8; i++) {
            int slot = i + 16;
            for (j = 0; j < 4; j++)
                if ((unsigned)random_byte() < chances[j])
                    mask_status(slot, recovery_masks[j]);
        }
    }

    /* Clear the two low effect bits in each of the three groups. */
    {
        short *p = (short *)work;
        for (i = 0; i < 3; i++)
            p[60+i] &= ~3;
    }
}
