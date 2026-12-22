/* English v1.1. Little-endian PS1 guest pointers and integer widths.
 * The test harness supplies globals and external calls. See COMBAT.md.
 */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
#define FN(name) __attribute__((used,noinline,section(".fn." #name))) name
#define H(p,n) (*(u16 *)((p)+(n)))
#define S(p,n) (*(short *)((p)+(n)))
#define W(p,n) (*(u32 *)((p)+(n)))
#define SLOT(i) (party + 124*(i))
#define POS(i) S(party,0xbf0+2*(i))
#define STATUS(i) H(SLOT(i),14)
#define ACTIVE(i) (H(SLOT(i),12)!=0)
#define OUT(i) (STATUS(i)&0xc000)
#define CMD(i) ((s8)SLOT(i)[21])
#define STAT(i,n) ((u16)(s8)SLOT(i)[n])
#define SPEED(i) STAT(i,58)
#define LUCK(i) STAT(i,59)
#define RECORD(i) (records+26*(i))
#define EFFECT H(work,0xd4)
extern u8 *party,*work,*records;
extern const u8 moon[],affinities[],factors[],special[],skills[];
extern const u16 conflicts[];
extern int random15(void),rounded_div(int,int),slot_group(int);
extern void gear(int,int,int *),special_skill(int *,int);
extern int attack_column(int),dungeon_mode(void),exit_blocked(void);
extern int talk_target(void),current_slot(void),free_slot(void);
extern void mark_slot(int,int),deactivate(int),adjust_count(int),clean_group(void),clean_ui(void);
extern void reinforce(int,int),copy_enemy(int,int);
static int draw(void) { return random15()&255; }

/* Stable ordering. Ties preserve the original party and enemy slot order. */
typedef struct {short slot,key;} Pair;
void FN(sort_pairs)(unsigned start,unsigned end,Pair *v) {
    start &= 65535;
    end &= 65535;
    for(int i=start+1;i<(int)end;i++) {
        Pair p=v[i];
        int j=i;
        while (j>(int)start && p.key<v[j-1].key) {
            v[j]=v[j-1];
            j--;
        }
        v[j]=p;
    }
}
int FN(find_position)(int slot) {
    for(int i=0;i<6;i++) if(POS(i)==slot) return i;
    return -1;
}
int FN(back_row)(int slot) {
    int p=find_position(slot);
    return p<0 ? -1 : p>=3;
}
int FN(phase_value)(void) {return moon[(H(party,0x128e)>>4)&15];}
int FN(initiative)(int slot) {
    int speed=SPEED(slot);
    int bonus=(slot<16 && back_row(slot)==0)?rounded_div(speed,2):0;
    return 2*speed+bonus+(draw()&15)+(CMD(slot)==7?phase_value()/2:0);
}
void FN(build_queue)(void) {
    Pair *v=(Pair *)(work+12);
    int n=0,mode=H(work,2);
    if(!(H(work,0)&0x2000) && mode!=0xc000) {
        for(int i=0;i<6;i++) {
            int slot=POS(i);
            if(slot<0 || (STATUS(slot)&0xf070)) continue;
            v[n].slot=slot;
            v[n++].key=-initiative(slot);
        }
    }
    if(mode!=0x8000) for(int slot=16;slot<24;slot++) {
        if(!ACTIVE(slot))continue;
        (void)initiative(slot); /* Consumes one draw. Keep the second score. */
        v[n].slot=slot;
        v[n++].key=-initiative(slot);
    }
    v[n].slot=-1;
    sort_pairs(0,n,v);
}
int FN(turn_slot)(int index) { return S(work,12+4*(short)index); }
int FN(last_turn)(void) {
    int i=0;
    while(i<15 && turn_slot(i)!=-1)i++;
    return i-1;
}
int FN(count_live)(int start,int count) {
    int n=0;
    for(int i=start;i<start+count;i++) if(ACTIVE(i)&&!OUT(i))n++;
    return n;
}
int FN(living_enemies)(void) {return count_live(16,8);}
int FN(random_opponent)(int actor) {
    short list[8];
    int n=0;
    if((short)actor<16) {
        for(int i=16;i<24;i++) if(ACTIVE(i)&&!OUT(i))list[n++]=i;
    } else {
        for(int i=0;i<6;i++) {
            int j=POS(i);
            if(j!=-1 && !OUT(j))list[n++]=j;
        }
    }
    /* Original precondition is a nonempty opposing list. */
    return list[random15()%n];
}
void FN(rank_party)(void) {
    Pair *v=(Pair *)(work+0xac);
    unsigned mode=W(work,0xd8);
    v[0].slot=-1;
    if(mode+1<2)return;
    int n=0;
    for(int i=0;i<6;i++) {
        int j=POS(i);
        if(j<0 || OUT(j))continue;
        v[n].slot=j;
        if(mode!=0x8000) {
            int score=draw();
            if(back_row(j)==1)score=score*75/100;
            v[n].key=-score;
        }
        n++;
    }
    if(mode!=0x8000)sort_pairs(0,n,v);
    v[n].slot=-1;
}
int FN(passes_accuracy)(int a,int b) {
    unsigned mode=W(work,0xd8);
    if(mode==0)return 0;
    if(mode==~0u || (STATUS(b)&0x3070) || CMD(a)==8)return 1;
    int diff;
    if(CMD(a)==7 || CMD(a)==11)
        diff=rounded_div(LUCK(b),4)+STAT(b,55)-H(SLOT(a),96);
    else
        diff=H(SLOT(b),92)-H(SLOT(a),CMD(a)==4||CMD(a)==10?84:88);
    diff+=24;
    if(diff<0)return 1;
    int q=rounded_div(diff,4);
    return (unsigned)draw()>=(unsigned)(q*rounded_div(q,2));
}
int FN(escape_result)(void) {
    if(S(SLOT(16),16)>255 || (H(work,0)&256))return 0x145;
    if(dungeon_mode() && exit_blocked())return 0x146;
    if(H(work,2)==0x8000)return 0x144;
    int count=0,total=0,opp=0;
    for(int i=0;i<6;i++) {
        int s=POS(i);
        if(s<0 || OUT(s))continue;
        total+=SPEED(s)+LUCK(s);
        count++;
    }
    /* The original assumes at least one active enemy. */
    for(int i=16;i<24;i++) if(ACTIVE(i)) {opp=SPEED(i)+LUCK(i);break;}
    if(opp*count+(draw()&7)<total || !(draw()&15))return 0x144;
    return 0x145;
}

/* Damage and condition helpers. Attack codes are provisional. */
int FN(affinity_nibble)(int row,int col) {
    int x=affinities[8*row+col/2];
    return col&1?x&15:x>>4;
}
int FN(resolve_affinity)(int slot,int col) {
    if(slot>=4)return affinity_nibble((s8)RECORD(S(SLOT(slot),16))[15],col);
    int best=1000;
    for(int j=2;j<6;j++) {
        int equip=S(SLOT(slot),32+2*j);
        if(equip<0)continue;
        gear(equip,7,&equip);
        int val=affinity_nibble(equip+36,col);
        if(val>=13)return val;
        if(val<best)best=val;
    }
    return best==1000?8:best;
}
int FN(scale_effect)(int value,int code) {
    if(code==13)return value/2;
    if(code>=14)return value;
    if(code<=8)return value*code/8;
    return value*(100+50*(code-8))/100;
}
int FN(can_inflict)(int target,unsigned effect) {
    if(!(effect&65535))return 0;
    int i=0;
    while(!(effect&32768)){i++;effect<<=1;}
    return !(conflicts[i]&STATUS(target));
}
static int factor(int slot,int off,int start) {
    return factors[start+4+S(work,off+2*slot_group(slot))];
}
int FN(physical_base)(int a,int b) {
    int secondary=a<4 && CMD(a)!=4;
    if(secondary && draw()<64) {
        int gear_id=S(SLOT(a),44);
        if(gear_id>=0) {
            gear(gear_id,6,&gear_id);
            if(can_inflict(b,(u16)gear_id))EFFECT=gear_id;
        }
    }
    int atk=H(SLOT(a),secondary?86:82);
    int power=atk*(4+rounded_div(atk,4));
    power=power*factor(a,126,0)/8;
    int defense=H(SLOT(b),90)*factor(b,132,0)/8;
    int damage=rounded_div(power,defense)-1;
    if(damage<1){EFFECT=0;return 0;}
    return damage;
}
/* The original skips assignment to s1 on zero power. Make that caller
 * dependency explicit instead of relying on an uninitialized C variable. */
void FN(skill_base)(int *ctx,int inherited_s1) {
    int a=ctx[0],b=ctx[1],id=SLOT(a)[102];
    const u8 *skill=skills+6*id;
    int value=skill[1],effect=H(skill,4);
    if(value && id>=87) {
        value=physical_base(a,b);
        if(id==103 || id==105)value=value*150/100;
        if(draw()<64 && can_inflict(b,effect))EFFECT=effect;
    } else if(value) {
        int power=value*factor(a,144,16)/8;
        int resist=rounded_div(H(SLOT(b),90),8)+H(SLOT(b),94);
        value=rounded_div(power*H(SLOT(a),94),resist)-1;
        if(value<=0){ctx[6]=0;return;}
        if(can_inflict(b,effect) && (!(effect&4)||S(SLOT(b),28)))EFFECT=effect;
    }
    if(!skill[1])value=inherited_s1;
    for(int i=0;i<10;i++) if(id==special[i]) {
        ctx[6]=value;
        special_skill(ctx,i);
        if(i!=4)value=65535;
    }
    ctx[6]=value;
}
void FN(status_attempt)(int *ctx,int id) {
    int a=ctx[0],b=ctx[1];
    ctx[2]=-1;
    int div=STAT(b,55);
    int value=STAT(a,55)*skills[id*6+1]/(div?div:1);
    EFFECT=65535;
    int code=resolve_affinity(b,attack_column(a));
    value=scale_effect(value,code);
    if(code==13||code==14) {
        ctx[1]=b=a;
        ctx[2]=a<16?0x16f:0x16e;
    } else if(code==15 || !code) {value=0;EFFECT=0;}
    if(value && (unsigned)(draw()&31)<(unsigned)value) {
        int effect=H(skills+6*id,4);
        if(can_inflict(b,effect) && (!(effect&4)||S(SLOT(b),28)))EFFECT=effect;
    }
}
int FN(raw_hp_delta)(int i,int delta) {
    H(SLOT(i),22)+=(u16)delta;
    return S(SLOT(i),22);
}
int FN(hp_delta)(int i,int delta) {
    int hp=(short)(H(SLOT(i),22)+(u16)delta);
    if(hp<0)hp=0;
    if(i<16 && hp>999)hp=999;
    return H(SLOT(i),22)=hp;
}
int FN(hp_to_max)(int i,int delta) {
    int hp=hp_delta(i,delta);
    if(hp>S(SLOT(i),24))H(SLOT(i),22)=H(SLOT(i),24);
    return S(SLOT(i),22);
}
int FN(mp_delta)(int i,int delta) {
    int mp=(short)(H(SLOT(i),26)+(u16)delta);
    H(SLOT(i),26)=mp<0?0:mp>999?999:mp;
    return S(SLOT(i),22);
}
int FN(mp_to_max)(int i,int delta) {
    int mp=(short)(H(SLOT(i),26)+(u16)delta);
    S(SLOT(i),26)=mp<0?0:mp>S(SLOT(i),28)?S(SLOT(i),28):mp;
    return S(SLOT(i),22);
}

/* Rewards per defeated enemy. The shared high-code branch uses truncation. */
int FN(reward_scale)(int code,int base) {
    return code<8 ? code*base : (base/8)*(code-7);
}
int FN(experience)(int level,int id) {
    u8 *r=RECORD(id);
    int xp=reward_scale(r[21]>>4,r[6]*4);
    int diff=level-r[6];
    if(diff>=4)xp/=diff/4;
    if(diff<0) {
        int shift=(-diff)/4;
        xp<<=shift>5?5:shift;
    }
    return xp?xp:1;
}
int FN(money_reward)(int id) {
    u8 *r=RECORD(id);
    return reward_scale(r[23]>>4,r[6]*8);
}
int FN(mag_reward)(int id) {
    u8 *r=RECORD(id);
    return id<185?0:reward_scale(r[23]&15,r[6]*4);
}
int FN(item_roll)(int id) {
    int n=RECORD(id)[21]&15;
    if(!n || draw()>n*n/2)return -1;
    return RECORD(id)[22];
}
int FN(extra_roll)(int id) {
    if(id>=185)return 0;
    int n=RECORD(id)[23]&15;
    return n && draw()<=n*n/2;
}
void FN(add_money)(int delta) {
    int v=(int)(W(party,0xba0)+(unsigned)delta);
    W(party,0xba0)=v<0?0:v>999999?999999:v;
}
int FN(add_mag)(int delta) {
    int v=(int)(W(party,0xba4)+(unsigned)delta);
    return W(party,0xba4)=v<0?0:v>99999?99999:v;
}

/* Outcome effects after the interaction task. No dialogue is simulated. */
void FN(talk_result)(void) {
    switch(S(work,0xa2)) {
    case 1: H(work,0)|=0x80; break;
    case 2: H(work,2)=0xc000; break;
    case 3: H(work,2)=0x8000; break;
    case 4: H(work,0)|=0x2000; S(work,4)=-1; break;
    case 5: {
        int target=talk_target();
        mark_slot(target,0x4000);
        deactivate(target);
        adjust_count(-1);
        if(living_enemies())break;
    }
    /* fall through */
    case 6: case 7:
        H(work,0)|=0x200;
        clean_group();
        clean_ui();
        S(work,4)=-1;
        break;
    case 8:
        if(living_enemies()<8)reinforce(current_slot(),1);
        break;
    case 9: {
        H(work,0)|=0x400;
        int dest=free_slot();
        if(dest!=-1)copy_enemy(dest,S(SLOT(current_slot()),16));
        S(work,4)=-1;
        break;
    }
    }
}
