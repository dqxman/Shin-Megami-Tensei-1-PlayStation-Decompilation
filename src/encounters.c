/* SMT I PSX, English 1.1. Target is little-endian MIPS-I, o32.
 * The section names let the test harness isolate the rebuilt entries.
 * All pointers refer to the test memory image. See BATTLE.md for the domains.
 */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
#define FN(name) __attribute__((used,noinline,section(".fn." #name))) name
#define H(p,n) (*(u16 *)((p)+(n)))
#define S(p,n) (*(short *)((p)+(n)))
#define W(p,n) (*(u32 *)((p)+(n)))
extern u8 *field, *party, *records, *work, *map_info;
extern const u8 enemies[], rates[], divisor;
extern const s8 offsets[];
extern int random15(void), tile(u8 *, u8 *), behind_check(void);
extern void dungeon_position(int *), field_position(int *);
extern void field_region(int, int, int *, int *);
extern int secondary(int);
extern void clear_memory(u8 *,int), slot_a(int,int), slot_b(int,int);
extern void finish_stats(int,u8 *,u8 *);

/* 8002D6C4. Orthogonal step and normalized facing required. The original
 * has no defined direction for a stationary point. */
int FN(relative_turn)(void) {
    int dx = S(field,0x5b80) - S(field,0x5b88);
    int dz = S(field,0x5b84) - S(field,0x5b8c);
    int dir = dz < 0 ? 0 : dx > 0 ? 1 : dz > 0 ? 2 : 3;
    return 1 + ((dir + 4 - (S(field,0x5b86) >> 10)) & 3);
}
int FN(take_battle_request)(void) {
    u32 flags = W(field,8);
    if (!(flags & 32)) return 0;
    W(field,8) = flags & ~32u;
    return 1;
}
int FN(tile_allows_check)(void) {
    short k = tile(field+0x5b90,field);
    return k != 11 && k != 13;
}
int FN(flag)(unsigned n) {
    return (party[0xe08+(n>>3)] >> (n&7)) & 1;
}

/* 8003A6DC. The second output is from a separate weighted lookup. */
int FN(area_type)(int x,int z) {
    u8 *cells = *(u8 **)(map_info+4);
    return cells[2*(z/4*32+x/4)+1];
}
int FN(area_parameter)(int x,int z) {
    u8 *cells = *(u8 **)(map_info+4);
    return cells[2*(z/4*32+x/4)];
}
void FN(dungeon_region)(int x,int z,int *row,int *other) {
    u8 *cells = *(u8 **)(map_info+0x20);
    int extra = 0;
    if (flag(0x2f)) {
        int k = area_type(x,z);
        if (k==10 || k==31) extra = 9;
    }
    u8 *cell = cells + 2*(z/4*32+x/4);
    *row = cell[1] + extra;
    *other = secondary(cell[0]&15);
}
int FN(area_rate)(int x,int z) { return rates[area_type(x,z)]; }
int FN(random_byte)(void) { return random15() & 255; }
int FN(rounded_div)(int value,int d) {
    if (!d) d=1;
    return value/d + (value%d >= d/2);
}
void FN(set_meter)(int n) { H(party,0xe2a)=n; }
void FN(add_meter)(int n) {
    int v=(int)((u32)H(party,0xe2a)+(u32)n);
    H(party,0xe2a) = v<0 ? 0 : v>2550 ? 2550 : v;
}
int FN(get_meter)(void) { return H(party,0xe2a); }
int FN(level_byte)(int id) { return records[26*id+6]; }
int FN(contains_lower)(int row,unsigned limit) {
    for(int i=0;i<16;i++)
        if ((unsigned)level_byte(enemies[row*16+i]) < limit) return 1;
    return 0;
}
/* 8004EEFC takes an unused row argument. This disc checks row ZERO. */
int FN(suppressed)(int unused) {
    (void)unused;
    return (H(party,0x128c)&128) && contains_lower(0,party[0x1e]);
}
int FN(meter_delta)(int rate,int param) {
    return (short)((rate+10+rounded_div(param+3,4))/divisor);
}
int FN(step_delta)(void) {
    int p[10],row,other;
    dungeon_position(p);
    if (!flag(255)) {
        dungeon_region(p[2],p[3],&row,&other);
        if (suppressed(row)) return 0;
        int rate=area_rate(p[2],p[3]);
        if (rate) return meter_delta(rate,area_parameter(p[2],p[3])&127);
    }
    set_meter(0);
    return 0;
}
void FN(step_meter)(void) {
    if (!flag(248)) add_meter((short)step_delta());
}
int FN(low_four_check)(int base,int param) {
    int scale=10+rounded_div(param+3,4);
    return base+scale*(random_byte()&15) >= 255;
}
int FN(gated_check)(int base,int param) {
    if (flag(255)) return 0;
    int scale=10+rounded_div(param+3,4);
    return base+scale*(random_byte()&15) >= 255;
}
int FN(alternate_check)(void) {
    int p[10],row,other;
    dungeon_position(p);
    dungeon_region(p[2],p[3],&row,&other);
    if (suppressed(row)) return 0;
    int rate=area_rate(p[2],p[3]);
    if (behind_check()) rate=rate*3/2;
    return gated_check(rate,area_parameter(p[2],p[3])&127);
}
int FN(meter_check)(int mode) {
    int p[10],row,other;
    if (flag(255)) return 0;
    if (mode==1) {
        dungeon_position(p);
        dungeon_region(p[2],p[3],&row,&other);
    } else {
        field_position(p);
        field_region(p[2],p[3],&row,&other);
    }
    if (suppressed(row)) return 0;
    int n=(short)get_meter();
    if (mode!=1) return low_four_check(n/10,1);
    if (behind_check()) n=(short)(3*n/2);
    return (unsigned)(10*random_byte()) < (unsigned)n;
}

/* Enemy and formation selection. */
int FN(pick_enemy)(int row) { return enemies[16*row+(random_byte()&15)]; }
int FN(size_code)(int id) { return records[26*id+14] >> 4; }
int FN(group_count)(int id) {
    int n = size_code(id);
    if (n>=8) return n-7;
    n+=offsets[random_byte()&7];
    return n<1 ? 1 : n>8 ? 8 : n;
}
void FN(init_enemy)(int slot,int id) {
    u8 *out=party+124*slot;
    u8 *src=records+26*id;
    clear_memory(out,124);
    out[11]=slot;
    H(out,16)=id;
    H(out,12)=0x8000;
    S(out,18)=(s8)src[0];
    H(out,22)=H(out,24)=H(src,2);
    H(out,26)=H(out,28)=H(src,4);
    out[30]=src[6];
    H(out,98)=src[13]<<8;
    slot_a(slot,10);
    slot_b(slot,10);
    for(int i=0;i<6;i++) out[54+i]=src[7+i];
    for(int i=0;i<6;i++) out[48+i]=out[54+i];
    H(out,98)=src[13]<<8;
    for(int i=0;i<3;i++) out[103+i]=src[18+i];
    finish_stats(out[30],out+54,out+78);
}

/* OV0. Shared battle scratch structure, distinct from the dungeon state. */
void FN(reset_round_fields)(void) {
    H(work,4)=0;
    H(work,0)&=0xff7f;
    for (int i=0;i<18;i++) H(work,0x78+2*i)=0;
}
int FN(two_groups)(void) { return H(work,6)!=0; }
int FN(slot_group)(int slot) {
    if(slot<16) return 0;
    if(slot>=20 && two_groups()) return 2;
    return 1;
}
