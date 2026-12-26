/* Main. Read the TIM descriptor and submit pixels before the optional palette. */
typedef struct { short x, y, w, h; } Rect;
typedef struct {
    unsigned mode;
    Rect *palette;
    unsigned *colors;
    Rect *pixels;
    unsigned *data;
} TimImage;

extern TimImage cached_tim;
extern int open_tim(unsigned *);
extern TimImage *read_tim(TimImage *);
extern int load_image(Rect *, unsigned *);
extern int draw_sync(int);

void upload_tim_cached(unsigned *file) {
    TimImage image;
    open_tim(file);
    read_tim(&image);
    load_image(image.pixels, image.data);
    if ((image.mode >> 3) & 1) {
        image.palette->w *= image.palette->h;
        image.palette->h = 1;
        load_image(image.palette, image.colors);
    }
    draw_sync(0);
    cached_tim = image;
}

void upload_tim_at(unsigned *file, const Rect *position, Rect *palette) {
    TimImage image;
    open_tim(file);
    read_tim(&image);
    image.pixels->x = position->x;
    image.pixels->y = position->y;
    load_image(image.pixels, image.data);
    if ((image.mode >> 3) & 1) {
        load_image(palette, image.colors);
    }
    draw_sync(0);
}

void upload_tim(unsigned *file) {
    TimImage image;
    open_tim(file);
    read_tim(&image);
    load_image(image.pixels, image.data);
    if ((image.mode >> 3) & 1) {
        image.palette->w *= image.palette->h;
        image.palette->h = 1;
        load_image(image.palette, image.colors);
    }
    draw_sync(0);
}
