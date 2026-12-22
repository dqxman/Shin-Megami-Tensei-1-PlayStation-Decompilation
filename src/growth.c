/* Human progression and the accumulation step of the OV0 results path. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define FN(n) __attribute__((used,noinline,section(".fn." #n))) n
#define W(p,n) (*(int *)((p)+(n)))
#define S(p,n) (*(short *)((p)+(n)))
#define U(p,n) (*(u16 *)((p)+(n)))
#define P(p,n) (*(u8 **)((p)+(n)))
#define UNIT(i) (party+124*(i))
extern u8 *party,*work;
extern const int xp_table[];
extern const u8 max_spells[],*spell_rows[];
extern const u16 defaults[];
extern int intelligence(int),magic(int),rounded(int,int),skill_flags(int),present(int);
extern int formation(int),experience(int,int),money_reward(int),mag_reward(int),maximum_hp(int);
extern void zero(void *,int),remember(int),treasure(int),mode(void),fall(int),refresh(int);

int FN(level_of)(int xp){
    for(int i=1;i<100;i++)if(xp<xp_table[i])return i;
    return 99;
}
int FN(threshold)(int level){return xp_table[level-1];}
void FN(reset_unit)(u8 *p,int slot){
    zero(p,124);
    for(int j=0;j<12;j++)p[48+j]=5;
    for(int j=0;j<7;j++)S(p,32+j*2)=-1;
    p[30]=1;p[11]=slot;
    if(slot<4){
        S(p,18)=slot==1;
        S(p,16)=slot-32768;
        U(p,98)=defaults[slot];
    }
}
int FN(status)(int i){return U(UNIT(i),14);}
int FN(incapacitated)(int i){return !!(status(i)&0xc000);}
void FN(set_status)(int i,int v){S(UNIT(i),14)=v;}
int FN(hp)(int i){return S(UNIT(i),22);}
void FN(set_hp)(int i,int v){S(UNIT(i),22)=v;}
int FN(mp)(int i){return S(UNIT(i),26);}
void FN(set_mp)(int i,int v){S(UNIT(i),26)=v;}
int FN(max_mp)(int i){return S(UNIT(i),28);}
int FN(record_id)(int i){return S(UNIT(i),16);}
void FN(set_xp)(int i,int xp){W(UNIT(i),0)=xp;}
int FN(level)(int i){return UNIT(i)[30];}
void FN(set_level)(int i,int v){UNIT(i)[30]=v;}
int FN(eligible)(int i){return present(i)&&!incapacitated(i);}
int FN(marked)(int i){return !!(U(UNIT(i),12)&0x4000);}
int FN(known_count)(int i){
    if(!i)return 0;
    int half=rounded(intelligence(i)&65535,2);
    int n=(half+2*(short)level(i)+(magic(i)&65535))>>3;
    return n<max_spells[i]?n:max_spells[i];
}
void FN(learn)(int i){
    const u8 *row=spell_rows[i];
    u8 *dst=UNIT(i)+103;
    int n=known_count(i),j=0;
    for(;j<n;j++)dst[j]=row[j];
    dst[j]=255;
}
int FN(learned)(int i,int j){return UNIT(i)[103+j];}
int FN(count_skills)(int i,int mask){
    int total=0;
    for(int j=0;i<4||j<3;j++){
        int spell=learned(i,j)&255;
        if(i<4&&spell==255)break;
        if(i>=4&&spell>=64)continue;
        if(skill_flags(spell)&mask&255)total++;
    }
    return total;
}
void FN(add_cash_reward)(int amount){W(work,76)+=(short)amount;}
int FN(cash_reward)(void){return W(work,76);}
void FN(add_mag_reward)(int amount){W(work,80)+=(short)amount;}
int FN(mag_pending)(void){return W(work,80);}
void FN(add_award)(int i,int amount){W(work,104+4*i)+=(short)amount;}
int FN(award)(int i){return W(work,104+4*i);}
void FN(defeat)(int i){
    if(i<0)i=0;
    set_status(i,(status(i)&0x8100)|0x4000);
    int id=(short)record_id(i);
    set_hp(i,0);set_mp(i,0);remember(id);
    if(i>=16){
        for(int j=0;j<6;j++){
            unsigned slot=formation(j);
            if(slot<4)W(work,104+4*slot)+=experience((short)level(slot),id);
        }
        W(work,76)+=money_reward(id);
        W(work,80)+=mag_reward(id);
        treasure(id);mode();
        if((unsigned)id<255){
            u16 *count=&U(party,0x133a+4*id);
            (*count)++;
            if((short)*count>=1000)*count=999;
        }
    }else if(i>=4)fall(i);
}

/* Rendering, sound and input calls are boundaries intercepted by the test. */
extern int key(int,int),confirm(void);
extern void sound(int),texture(void *,int),sprite(int,int,int,int,int,int,unsigned,int,int,void *);
extern void panel(int,int,int,int,int,void *),caption(void *,int,int,int,int,int,int);
extern void format_qty(void *,void *,int),print_qty(void *,int,int,int,int);
void FN(allocate)(u8 *task){
    u8 *c=P(task,52);
    int slot=S(c,16),cursor=S(c,18);
    refresh(slot);
    if(key(0,6)){
        S(c,18)++;sound(1);
        if(S(c,18)>=6)S(c,18)=0;
    }else if(key(0,4)){
        S(c,18)--;sound(1);
        if(S(c,18)<0)S(c,18)=5;
    }else if(key(0,5)||key(0,13)){
        if(S(c,14)>0 && *(s8 *)P(c,32+4*cursor)!=40){
            sound(1);S(c,14)--;(*P(c,32+4*cursor))++;refresh(slot);
        }
    }else if(key(0,7)||key(0,14)){
        if(*(s8 *)P(c,32+4*cursor)>S(c,20+2*cursor)){
            sound(1);(*P(c,32+4*cursor))--;S(c,14)++;refresh(slot);
        }
    }
    set_hp(slot,(short)maximum_hp(slot));
    set_mp(slot,(short)max_mp(slot));
    int sum=0;
    for(int i=0;i<6;i++)sum+=*(s8 *)P(c,32+4*i);
    if(!S(c,14)||sum>=240){
        S(c,0x6c4)=4;W(c,4)=confirm();
    }else{
        int frame=S(c,56);
        u8 *draw=c+380+frame*20;
        u8 uv[16] __attribute__((aligned(4)));
        texture(uv,90);
        u16 t=U(uv,8);
        sprite(173,144+13*S(c,18),S(uv,0),S(uv,2),uv[4],uv[5],0x80808080,
               (u16)((480+((short)t>>4))*64+(t&15)),8,draw);
        draw[7]|=2;
        panel(0,1,59,0,8,c+0x6ac+12*frame);
        caption((void *)0x800adaf0,30,130,5,0,0,8);
        format_qty(c+8,(void *)0x800b7188,S(c,14));
        print_qty(c+8,132,131,2,8);
    }
}
