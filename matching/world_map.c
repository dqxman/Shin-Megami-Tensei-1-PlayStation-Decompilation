/* Resident world map. Coordinates and direction selectors are signed. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define W(p, n) (*(int *)((p) + (n)))
#define PTR(p, n) (*(u8 **)((p) + (n)))
u8 *world;
extern int field_stage(void), choose_column(int, int), read_tile(int, int);
extern void release(void *);

void reset_world(void) {
    world = 0;
}

void release_world(void) {
    u8 *p = world;
    if (p) {
        release(p);
        world = 0;
    }
    world = 0;
}

int region_value(int index) {
    return choose_column(0, index);
}

void field_region(int x, int input_z, int *row, int *value) {
    struct Cell { u8 row, value; };
    struct Cell *cells;
    int z = input_z;
    u8 *p = PTR(world, 24);
    int stage = field_stage();
    if (stage == 3)
        p += 640;
    else if (stage)
        p += 192;
    x /= 8;
    z /= 8;
    cells = (struct Cell *)p;
    *row = cells[z * 16 + x].row;
    *value = region_value(cells[z * 16 + x].value & 15);
}

void find_map_point(int input_x, int input_z, int *out) {
    int x = input_x;
    int z = input_z;
    u8 *p = PTR(world, 16);
    int i = 0;
    if (!field_stage())
        z += 128;
    while (*p != 255) {
        if (p[0] == x && p[1] == z) {
            out[1] = 0;
            out[5] = p[2];
            out[7] = p[3];
            out[8] = i;
            return;
        }
        i++;
        p += 4;
    }
    out[8] = -1;
}

void find_map_exit(int input_x, int input_z, int *out) {
    int x = input_x;
    int z = input_z;
    u8 *p = PTR(world, 12);
    int i = 0;
    if (!field_stage())
        z += 128;
    while (*p != 255) {
        if (p[0] == x && p[1] == z) {
            out[1] = 1;
            out[2] = p[2];
            out[3] = p[3] & 63;
            out[4] = (p[3] >> 5) & 6;
            out[5] = p[4];
            out[8] = i;
            return;
        }
        i++;
        p += 5;
    }
    out[8] = -1;
}

extern const s8 directions[], terrain_a[], terrain_b[];

void select_direction(void) {
    int terrain = W(world, 60) & 15;
    if (terrain >= 7)
        terrain = 6;
    W(world, 68) = directions[terrain * 8 + W(world, 64)];
}

typedef struct { s8 data[9]; } Neighborhood;
typedef struct { s8 data[18]; } Offsets;
extern const Neighborhood order;
extern const Offsets steps;

void read_neighborhood(int x, int z) {
    Neighborhood map = order;
    int i, j;
    x--;
    z--;
    for (i = 0; i < 3; i++) {
        for (j = 0; j < 3; j++) {
            int tile = read_tile(x++, z);
            u8 *p = world;
            p += map.data[3*i + j] * 4;
            W(p, 28) = tile;
        }
        x -= 3;
        z++;
    }
}

void side_tiles(int x, int z, int *left, int *right) {
    read_neighborhood(x, z);
    if ((W(world, 60) & 15) == 10) {
        *left = *right = 11;
    } else {
        u8 *q, *p = world;
        p += 4 * ((W(p, 72) - 2) & 7);
        *left = W(p, 28) >> 4;
        q = world;
        q += 4 * ((W(q, 72) + 2) & 7);
        *right = W(q, 28) >> 4;
    }
}

int terrain_pair(int x, int z) {
    int left, right, value;
    side_tiles(x, z, &left, &right);
    if (left < 5)
        value = terrain_a[left*5 + right];
    else
        value = terrain_b[(left-5)*7 + right - 5];
    if (value < 0) {
        value = 9;
        if (left < 5)
            value = 4;
    }
    return value;
}

int destination_code(void) {
    return terrain_pair(W(world, 88), W(world, 92)) + 165;
}

void step_destination(void) {
    Offsets delta = steps;
    int index = W(world, 68);
    if (index >= 0) {
        W(world, 88) = W(world, 80) + delta.data[index*2];
        W(world, 92) = W(world, 84) + delta.data[index*2 + 1];
    }
}

int destination_tile(void) {
    return W(world, 76);
}

int on_terrain_ten(void) {
    return (W(world, 60) & 15) == 10;
}
