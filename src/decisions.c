/* English v1.1. Offsets describe the original PS1 guest address space. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define FN(n) __attribute__((used,noinline,section(".fn." #n))) n
#define S(p,o) (*(short *)((p)+(o)))
#define H(p,o) (*(u16 *)((p)+(o)))
#define W(p,o) (*(int *)((p)+(o)))
#define UNIT(i) (party+124*(i))
#define REC(i) (records+26*(i))
#define OCC(i) H(UNIT(i),12)
#define STATUS(i) H(UNIT(i),14)
#define ID(i) S(UNIT(i),16)
#define CLASS(i) S(UNIT(i),18)
#define LEVEL(i) UNIT(i)[30]
#define CMD(i) UNIT(i)[21]
#define GROUP S(work,0x9e)
#define PROFILE H(work,0xa0)
#define CHANNEL S(work,0x9c)
#define KIND (*(volatile short *)(store+26))
#define AMOUNT (*(volatile short *)(store+28))
#define ITEM S(store,22)
#define ARG(c) W(c,0x60)
#define ALT(c) W(c,0x64)
typedef struct {const u8 *start;int stride;} Family;
extern const Family families[];
extern const u8 skill_table[],resources[],chances[],points[],classes[];
extern u8 *party,*work,*records,*store;
extern short targets[],counter;
extern int draw(void),flag(int),on_list(int),live(void),item_count(int);
extern void clear_flag(int),adjust_alignment(int,int),give_money(int),give_mag(int),adjust_item(int,int);

int FN(choose_column)(int family,int row){
    const Family *f=families+family;
    const u8 *line=f->start+f->stride*row;
    int v=draw();
    /* Original expects a valid row ending in a reachable 255. */
    for(int i=0;;i++)if(line[i] && line[i]>=v)return i;
}
int FN(pattern)(int id){return (signed char)REC(id)[17];}
int FN(choice)(int id){return choose_column(1,pattern(id));}
int FN(skill_at)(int id,int offset){return REC(id)[18+offset];}
int FN(target_type)(int skill){return skill_table[6*skill+2];}
int FN(can_act)(int slot){return !(STATUS(slot)&0xf078);}
int FN(full_hp)(int slot){return S(UNIT(slot),22)>=S(UNIT(slot),24);}
int FN(support_target)(int skill){
    int type=target_type(skill);
    for(int i=16;i<24;i++){
        if(!OCC(i) || (STATUS(i)&0xc000))continue;
        if(type==0x80 ? !full_hp(i) : STATUS(i)!=0)return i;
    }
    return -1;
}
void FN(enemy_commands)(void){
    for(int i=16;i<24;i++){
        if(!OCC(i)||!can_act(i))continue;
        int id=ID(i),col=choice(id);
        if(!col){CMD(i)=10;continue;}
        int skill=skill_at(id,col-1),type=target_type(skill);
        int valid=skill<118 && !(skill>=106 && skill<=114);
        if(valid){
            CMD(i)=skill<64?7:11;
            if(skill<64 && (STATUS(i)&4))valid=0;
            int target=0;
            if(type==0x80 || type==0x82){
                target=support_target(skill);
                if(target<0)valid=0;
                else targets[i]=target;
            }
            /* Even a blocked spell can leave a selected skill in memory. */
            if(target>=0)UNIT(i)[102]=skill;
        }
        if(!valid)CMD(i)=10;
        if(!flag(248) && valid && skill==117){
            if(counter)CMD(i)=10;
            if(++counter>=3)counter=0;
        }
    }
}

int FN(talk_profile)(int id){return REC(id)[25];}
int FN(group_base)(void){return GROUP?20:16;}
int FN(first_active)(void){
    int start=group_base(),n=S(work,6)?4:8;
    for(int j=0;j<n;j++)if(OCC(start+j))return start+j;
    return start;
}
int FN(score_a)(void){return S(work,0xa4+2*GROUP);}
int FN(score_b)(void){return S(work,0xa8+2*GROUP);}
static int clip(int v){return v<0?0:v>31?31:v;}
void FN(change_a)(int d){S(work,0xa4+2*GROUP)=clip(score_a()+d);}
void FN(change_b)(int d){S(work,0xa8+2*GROUP)=clip(score_b()+d);}
void FN(change_selected)(int d){if(CHANNEL)change_b(d);else change_a(d);}
int FN(talk_resource)(void){return resources[PROFILE>>4];}
int FN(alignment_band)(int slot){
    int a=H(UNIT(slot),98);
    return a<0x7000?0:a<0x9000?1:2;
}
int FN(compatible)(int left,int right){
    int a=alignment_band(left),b=alignment_band(right);
    return !((a==0 && b==2)||(a==2 && b==0));
}
int FN(find_in_roster)(int id){
    for(int i=4;i<16;i++)if(OCC(i)&&ID(i)==id)return i;
    return -1;
}
static void jump(u8 *ctx,int index){
    const u16 *table=*(const u16 **)(ctx+16);
    H(ctx,0x88)=H(ctx,0x8a)=table[index];
}
void FN(opening)(u8 *ctx){
    int slot=group_base();
    clear_flag(227);
    if(ID(slot)>=256 || CLASS(slot)<11)jump(ctx,ARG(ctx));
    if((LEVEL(0)<LEVEL(slot) || !compatible(0,slot)) && (PROFILE&0xf0)<0x50)
        PROFILE+=0x50;
}
void FN(roster_branch)(u8 *ctx){
    /* The original tests the high nibble of a value already masked to 0..15. */
    int phase=(H(party,0x128e)>>4)&15;
    if((phase&0xf0)==0x80)jump(ctx,ARG(ctx));
    if(find_in_roster(ID(group_base()))>=0){
        adjust_alignment(0,-25);
        adjust_alignment(1,-25);
        jump(ctx,ALT(ctx));
    }
}
void FN(chance_branch)(u8 *ctx){
    if(draw()<chances[ARG(ctx)])jump(ctx,ALT(ctx));
}
void FN(level_branch)(u8 *ctx){
    int slot=group_base(),a=LEVEL(0),b=LEVEL(slot);
    int pass;
    switch(ARG(ctx)){
    case 0:case 1:pass=a<b;break;
    case 2:pass=a<2*b+4;break;
    case 3:pass=CLASS(slot)==21;break;
    default:pass=on_list(slot);break;
    }
    if(pass)jump(ctx,ALT(ctx));
}
void FN(formation_branch)(u8 *ctx){
    int pass=0;
    switch(ARG(ctx)){
    case 0:pass=!OCC(1)||(STATUS(1)&0xf070);break;
    case 1:pass=live()>=(S(work,6)?4:8);break;
    case 2:pass=live()==1;break;
    }
    if(pass)jump(ctx,ALT(ctx));
}
/* The scripts must supply modes 0, 1 or 2 for the score checks. */
void FN(gate_a)(u8 *ctx){
    int m=ARG(ctx);
    unsigned t=(m==0?6:m==1?10:14)+(draw()&(m==2?7:3));
    if((unsigned)score_a()<t)jump(ctx,ALT(ctx));
}
void FN(gate_b)(u8 *ctx){
    int m=ARG(ctx);
    unsigned t=(m==0?7:m==1?13:16)+(draw()&(m==2?7:3));
    if((unsigned)score_b()<=t)jump(ctx,ALT(ctx));
}
int FN(gift_amount)(int base){
    int v=base*10+(draw()&15);
    return v?v:1;
}
int FN(request_amount)(int base){
    int v=base*(4+(draw()&3))+1;
    if(flag(234)){clear_flag(234);v*=2;}
    return v;
}
static int currency(int id,int kind){
    int lvl=REC(id)[6];
    if(kind)return lvl*4;
    return lvl?lvl*8:1;
}
void FN(receive_gift)(void){
    KIND=-1;AMOUNT=-1;
    int slot=group_base(),id=ID(slot),row=classes[CLASS(slot)];
    if(!row)return;
    int k=choose_column(3,row-1);
    KIND=k;
    if(k>=2){
        int item=k==2?178:k==3?REC(id)[22]:180;
        ITEM=item;
        if(item_count(item)!=99){adjust_item(item,1);return;}
        k=k==3;
    }
    KIND=k;
    int amount=gift_amount(currency(id,k));
    AMOUNT=amount;
    if(k)give_mag(amount);else give_money(amount);
}
void FN(choose_request)(void){
    KIND=-1;AMOUNT=-1;
    int slot=group_base(),id=ID(slot),row=classes[CLASS(slot)];
    if(!row)return;
    int k=choose_column(4,row-1);
    KIND=k;
    if(k<2)AMOUNT=request_amount(currency(id,k));
    else if(k==3){KIND=5;AMOUNT=draw()%12;}
    else {
        if(k==4)ITEM=180;
        AMOUNT=0;
    }
}
void FN(pay_request)(u8 *ctx){
    int k=KIND,n=AMOUNT;
    if(k==0 || k==1){
        if(W(party,k?0xba4:0xba0)<n){jump(ctx,ARG(ctx));return;}
        if(k)give_mag(-n);else give_money(-n);
        change_selected(2);
    }else if(k>=2 && k<=5){
        int item=k==2?178:k==5?228+n:180;
        int gain=k==2?3:k==5?points[n]:5;
        ITEM=item;
        if(!item_count(item)){jump(ctx,ARG(ctx));return;}
        adjust_item(item,-1);
        change_selected(gain);
    }
}
void FN(finish_talk)(int result){
    if((result==1 || result==2)&&flag(233)){
        clear_flag(233);
        result=2;
    }
    clear_flag(228);
    S(work,0xa2)=result;
    if(result==1)change_a(-2);
    if(result==2)change_b(-2);
}
