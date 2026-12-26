/* OV0. Handle the two result paths selected by start_hit. */
typedef unsigned char u8;
typedef unsigned short u16;
#define S(p,n) (*(short *)((p)+(n)))
#define INDEX S(p,4236)
#define STEP S(p,4100)
typedef struct { int source, target, message, result, index, reserved, damage; } Action;
extern Action action_pair;
#define HIT action_pair
extern short targets[];
extern const u8 skills[][6], items[][4], failed_text[];
extern const u16 skill_messages[], item_messages[];
extern int selected_skill(int), command(int), ranked_slot(int), enemy_side(int), record_id(int);
extern void remember(int), item_field(int,int,void *), execute_skill(Action *,int), execute_item(Action *,int);
extern void set_message_fields(void), prepare_text(u8 *,const void *), prepare_message(u8 *,int);
extern void display_alt(u8 *,short), message_item(int), refresh_groups(u8 *), result_name(u8 *,short,short);

/* Step 7 runs the mapped skill (31..63), including item-sourced skills. */
void item_result(u8 *ctx, short actor) {
    u8 *p = *(u8 **)(ctx+52);
    int id = selected_skill((short)actor);
    short action = command((short)actor);
    short target = ranked_slot(INDEX);
    int side = enemy_side((short)actor);
    short kind;
    short index;
    u16 message;
    if (action == 8)
        item_field(id,12,&id);
    kind = skills[id][2];
    target = ranked_slot(INDEX);
    if (id == 31) {
        HIT.source = (short)actor;
        HIT.target = (short)target;
    } else if (kind == 128 || kind == 130) {
        HIT.source = (short)actor;
        HIT.target = targets[(short)actor];
    } else {
        HIT.source = (short)actor;
        HIT.target = (1-(short)side)*16;
    }
    execute_skill(&HIT,id);
    if (id == 61) {
        result_name(ctx,(short)actor,1);
        prepare_message(ctx,233);
        display_alt(ctx,1);
    } else if (HIT.result == 1) {
        if (HIT.message == -1) {
            index = 2*(id-31);
            message = skill_messages[(short)index] + side;
            if (message == 65535) {
                STEP = 10;
                return;
            }
            message &= 0x7fff;
        } else
            message = HIT.message;
        if (message != 65535) {
            set_message_fields();
            prepare_message(ctx,message);
            display_alt(ctx,1);
        }
    } else {
        if (HIT.message == -1)
            prepare_text(ctx,failed_text);
        else {
            set_message_fields();
            prepare_message(ctx,HIT.message);
        }
        display_alt(ctx,1);
    }
    STEP = 10;
}

/* Step 8 runs the inventory item itself. Names follow the 525 caller. */
void skill_result(u8 *ctx, short actor) {
    u8 *p = *(u8 **)(ctx+52);
    int id = selected_skill((short)actor);
    int kind = items[id-176][3];
    int side = enemy_side((short)actor);
    u16 message;
    if (kind == 128 || kind == 130 || kind == 131) {
        HIT.source = (short)actor;
        HIT.target = targets[(short)actor];
        remember((short)record_id(HIT.target));
    } else {
        HIT.source = (short)actor;
        HIT.target = (1-(short)side)*16;
    }
    execute_item(&HIT,id);
    if (HIT.result == 1) {
        message_item(id);
        if (id == 225)
            refresh_groups(ctx);
        set_message_fields();
        item_field(id,12,&id);
        if (HIT.message == -1)
            message = item_messages[(short)(id-128)];
        else
            message = HIT.message;
        if (message != 65535) {
            prepare_message(ctx,message);
            display_alt(ctx,1);
        }
    } else {
        if (HIT.message == -1)
            prepare_text(ctx,failed_text);
        else {
            set_message_fields();
            prepare_message(ctx,HIT.message);
        }
        display_alt(ctx,1);
    }
    STEP = 10;
}
