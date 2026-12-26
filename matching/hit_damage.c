/* OV0. Apply the pending hit and report only the HP actually lost. */
typedef unsigned char u8;
typedef unsigned short u16;
#define S(p,n) (*(short *)((p)+(n)))
#define PTR(p,n) (*(u8 **)((p)+(n)))
#define TARGET ((short)action_pair.target)
#define DAMAGE action_pair.damage
typedef struct { int source, target, message, result, pad[2], damage; } Action;
extern Action action_pair;
extern short status_only;
extern int get_effect(void), special_enemy(void), hp(int), enemy_side(int);
extern int two_groups(void), enemy_group(int), find_position(int), command(int), battle_mode(void);
extern int raw_hp_delta(int,int), maximum_hp(int);
extern void flash_group(u8 *,int), flash_position(int,int), play_cue(int), insert_amount(int);
extern void set_hp(int,int), insert_name(const void *), prepare_message(u8 *,int), display_alt(u8 *,short);
extern const void *unit_name(short);
extern short status_messages[][2];

void apply_damage(u8 *ctx) {
    u8 *p = PTR(ctx,52);
    short target = TARGET;
    int message;
    if (status_only == 1) {
        u16 effect = get_effect();
        if (effect == 0x4000 || effect == 0x8000) {
            if (special_enemy() && (short)target >= 16)
                return;
            DAMAGE = (short)hp((short)target);
        } else {
            DAMAGE = 0;
            return;
        }
    }
    if ((short)enemy_side((short)target) == 1) {
        short groups = two_groups();
        short group = enemy_group((short)target);
        if (groups == 1 && group == 1)
            flash_group(PTR(p,8),0xffffff);
        else
            flash_group(PTR(p,4),0xffffff);
        S(p,4128) = 80;
    } else {
        flash_position((short)find_position((short)target),0x404040);
        S(p,4128) = 79;
    }
    play_cue(S(p,4128));
    if (command((short)target) == 9 && !status_only && battle_mode() != 0xc000) {
        DAMAGE /= 4;
        if (DAMAGE <= 0)
            DAMAGE = 1;
    }
    insert_amount(DAMAGE);
    raw_hp_delta((short)target,-DAMAGE);
    if ((short)hp((short)target) < 0) {
        DAMAGE += (short)hp((short)target);
        set_hp((short)target,0);
    }
    if ((short)hp((short)target) > (short)maximum_hp((short)target))
        set_hp((short)target,(short)maximum_hp((short)target));
    message = 334;
    if ((short)enemy_side(action_pair.target) == 1)
        message = 335;
    insert_name(unit_name(TARGET));
    prepare_message(ctx,message);
    display_alt(ctx,1);
}

/* The original leaves the message register untouched for an unknown effect. */
void describe_status(u8 *ctx, short actor) {
    short target = TARGET;
    short side = enemy_side(action_pair.target);
    short message;
    switch ((u16)get_effect()) {
    case 0x8000: message = status_messages[0][(short)side]; break;
    case 0x2000: message = status_messages[1][(short)side]; break;
    case 0x1000: message = status_messages[2][(short)side]; break;
    case 0x0800: message = status_messages[3][(short)side]; break;
    case 0x0400: message = status_messages[4][(short)side]; break;
    case 0x0200: message = status_messages[5][(short)side]; break;
    case 0x0100: message = status_messages[6][(short)side]; break;
    case 0x0080: message = status_messages[7][(short)side]; break;
    case 0x0040: message = status_messages[8][(short)side]; break;
    case 0x0020: message = status_messages[9][(short)side]; break;
    case 0x0010: message = status_messages[10][(short)side]; break;
    case 0x0008: message = status_messages[11][(short)side]; break;
    case 0x0004: message = status_messages[12][(short)side]; break;
    case 0x0002: message = status_messages[13][(short)side]; break;
    case 0x0001: message = status_messages[14][(short)side]; break;
    case 0x4000: message = status_messages[15][(short)side]; break;
    }
    insert_name(unit_name((short)target));
    prepare_message(ctx,(short)message);
    display_alt(ctx,1);
}
