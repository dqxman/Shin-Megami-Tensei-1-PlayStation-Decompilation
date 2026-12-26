/* OV0. Select a target and charge the action once, before the accuracy check. */
typedef unsigned char u8;
#define S(p,n) (*(short *)((p)+(n)))
#define STEP S(p,4100)
#define PHASE S(p,4102)
#define INDEX S(p,4236)
extern int selected_skill(int), command(int), ranking_mode(void), status(int);
extern int random_opponent(int), ranked_slot(int), change_count(int,int);
extern int mp(int), skill_cost(int), passes_accuracy(int,int), enemy_side(int);
extern void set_mp(int,int), prepare_text(u8 *,const void *), prepare_message(u8 *,int);
extern void display_alt(u8 *,short), insert_name(const void *), item_field(int,int,void *);
extern const void *unit_name(short);
extern const u8 sealed_text[];

void start_hit(u8 *ctx, short actor) {
    u8 *p = *(u8 **)(ctx+52);
    int id = selected_skill((short)actor);
    short action = command((short)actor);
    short mode = ranking_mode();
    unsigned short flags = status((short)actor);
    short target;
    int message;
    if (!mode)
        target = random_opponent((short)actor);
    else
        target = ranked_slot(INDEX);
    if (action == 8) {
        if (!INDEX)
            change_count(id,-1);
    } else if (action == 7 && id < 64) {
        short failure = 0;
        short current = mp((short)actor);
        short cost = skill_cost(id);
        if (!INDEX && (short)actor < 16) {
            short remaining = current - cost;
            if (remaining < 0)
                failure = 1;
            else
                set_mp((short)actor,remaining);
        }
        if (flags & 4)
            failure = 2;
        if (failure) {
            if (failure == 2)
                prepare_text(ctx,sealed_text);
            else
                prepare_message(ctx,151);
            display_alt(ctx,1);
            STEP = 11;
            return;
        }
    }
    if (!passes_accuracy((short)actor,(short)target)) {
        if (!(short)enemy_side((short)actor))
            message = 332;
        else
            message = 333;
        insert_name(unit_name((short)target));
        prepare_message(ctx,message);
        display_alt(ctx,1);
        STEP = 10;
    } else if (action == 4 || action == 5 || action == 10) {
        PHASE = 0;
        STEP = 5;
    } else {
        if (action == 8)
            item_field(id,12,&id);
        if (id >= 128)
            STEP = 8;
        else if (id >= 31 && id <= 63)
            STEP = 7;
        else {
            PHASE = 0;
            STEP = 5;
        }
    }
}
