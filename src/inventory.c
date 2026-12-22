/* PS1, little-endian O32. Inventory in the resident program and equip checks in OV1. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define FN(n) __attribute__((used,noinline,section(".fn." #n))) n
#define UNIT(i) (party+124*(i))
#define H(p,k) (*(short *)((p)+(k)))
#define U(p,k) (*(u16 *)((p)+(k)))
#define BAG (party+0xc08)
extern u8 *party;
extern const u8 gear[][12], other[][4], triples[][4], gem_map[], check_ids[];
extern const u16 prices[][2];
extern int flag(int),rounded(int,int),limit_bonus(int,int),back_row(int);
extern void zero(void *,int), fill(void *,int,int);

int FN(buy_value)(int x){return prices[x][0]*(flag(236)?10:100);}
int FN(sell_value)(int x){return prices[x][1]*(flag(236)?10:100);}
void FN(unpack_six)(const u8 *p,u8 *dst){
    for(int i=0;i<3;i++){dst[2*i]=p[i]>>4;dst[2*i+1]=p[i]&15;}
}
void FN(item_field)(int id,int k,void *dst){
    const u8 *p=id<176?gear[id]:other[id-176];
    int v=-1;
    if(k==5){unpack_six(p+(id<176?4:1),dst);return;}
    if(id<176){
        if(k==0)v=p[0]&240;
        if(k==1)v=p[0]&15;
        if(k==6)v=U(p,8);
        if(id<96){
            if(k>=2 && k<=4)v=p[k-1];
            if(k==7)v=p[11];
        }else{
            if(k==7)v=p[3];
            if(k==8 || k==9)v=p[k-7];
        }
    }else{
        if(k==1)v=p[0]&15;
        if(k==10)v=p[0]&240;
        if(k==11)v=(s8)p[1];
        if(k==12 || k==13)v=p[k-10];
    }
    *(int *)dst=v;
}
int FN(category)(int x){
    if(x<64)return 1;
    if(x<80)return 2;
    if(x<96)return 4;
    if(x<120)return 8;
    if(x<144)return 16;
    if(x<160)return 32;
    if(x<176)return 64;
    if(x<228){int v;item_field(x,10,&v);return (v&64?512:0)|(v&128?1024:0);}
    return x<240?128:256;
}
static inline int in_three(int x,const u8 *p){return p[0]==x||p[1]==x||p[2]==x;}
int FN(gem_result)(int a,int b,int c){
    for(int i=0;i<8;i++){
        const u8 *p=triples[i];
        if(in_three(a,p)&&in_three(b,p)&&in_three(c,p))return p[3];
    }
    return 255;
}
int FN(gem_item)(int x){return gem_map[x-228];}
int FN(wearer_code)(int i){return H(UNIT(i),18);}
int FN(present)(int i){return H(UNIT(i),12)!=0;}
void FN(set_gear)(int i,unsigned j,int k){if(j<7)H(UNIT(i),32+2*j)=k;}
int FN(get_gear)(int i,unsigned j){return j<7?H(UNIT(i),32+2*j):0;}
int FN(marked_items)(int i,short *out){
    int found=0;fill(out,-1,16);
    for(int j=0;j<7;j++){
        int x=get_gear(i,j),v;
        if(x==-1 || j==6)continue;
        item_field(x,6,&v);
        if(v&256){out[j]=x;found=1;}
    }
    return found;
}
int FN(attack)(int i,int gun){return U(UNIT(i),gun?86:82);}
int FN(accuracy)(int i,int gun){return U(UNIT(i),gun?88:84);}
int FN(magic_attack)(int i){return U(UNIT(i),94);}
int FN(magic_effect)(int i){return U(UNIT(i),96);}
int FN(evasion)(int i){return U(UNIT(i),92);}
int FN(defense)(int i){return U(UNIT(i),90);}
#define ATTR(n,k) int FN(n)(int i){return (u16)(s8)UNIT(i)[54+k];}
ATTR(strength,0)
ATTR(intelligence,1)
ATTR(magic,2)
ATTR(vitality,3)
ATTR(agility,4)
ATTR(luck,5)

int FN(human_count)(void){int n=0;for(int i=0;i<4;i++)n+=present(i);return n;}
int FN(members)(short *out,int first,int end){
    int n=0;
    for(int i=first;i<end;i++)if(present(i))out[n++]=i;
    return n;
}
int FN(equipped_count)(short *out,int item){
    int n=0;
    for(int i=0;i<human_count();i++){
        int mask=category(item);short list[4];members(list,0,4);
        int slot=mask==2?1:mask==4?6:mask==8?2:mask==16?3:mask==32?4:mask==64?5:0;
        if(get_gear(list[i],slot)==item){if(out)out[n]=list[i];n++;}
    }
    return n;
}
int FN(bag_count)(int item){
    for(int i=0;i<512;i+=2)if(BAG[i]==item)return BAG[i+1];
    return 0;
}
int FN(owned_count)(int item){
    for(int i=0;i<512;i+=2)if(BAG[i]==item)return BAG[i+1]+equipped_count(0,item);
    return 0;
}
int FN(change_count)(int item,int delta){
    int v=0;
    for(int i=0;i<512;i+=2)if(BAG[i]==item){
        v=BAG[i+1]+delta;
        if(v<0)v=0;
        if(v>99)v=99;
        BAG[i+1]=v;
    }
    return v;
}
int FN(any_regular)(void){
    for(int i=0;i<512;i+=2)if(BAG[i+1]&&BAG[i]<240)return 1;
    return 0;
}
int FN(gem_count)(void){
    int n=0;
    for(int i=0;i<512;i+=2)if(BAG[i+1]&&(u8)(BAG[i]+28)<11)n++;
    return n;
}
int FN(filter_bag)(int mask,u8 *out){
    int n=0;
    for(int i=0;i<512;i+=2)if(BAG[i+1]&&(category(BAG[i])&mask)){
        if(out){*out++=BAG[i];*out++=BAG[i+1];}
        n++;
    }
    return n;
}
int FN(alignment)(int i){int x=UNIT(i)[99];return x<112?0:x<144?1:2;}
int FN(sex_check)(int i,int code){
    return code==192 || (code==128 && (short)i==0) || (code==64 && (short)i==1);
}
int FN(align_check)(int i,int code){
    return code==7 || (code==1&&i==0) || (code==2&&i==1) || (code==4&&i==2);
}
int FN(can_wear)(int i,int x){
    int a,b;item_field(x&255,0,&a);item_field(x&255,1,&b);
    return sex_check(wearer_code(i),a)&&align_check(alignment(i),b);
}
int FN(sword_count)(void){
    int n=0;for(int j=0;j<4;j++)if(bag_count(check_ids[j]))n++;return n;
}
int FN(marked)(int i){
    if(i>=4)return 0;
    for(int j=0;j<6;j++){
        int x=get_gear(i,j),v;if(x<0)continue;
        item_field(x,6,&v);if(v&0x700)return 1;
    }
    return 0;
}
int FN(first_bit)(int x){
    for(int i=0;i<16;i++)if(x&(0x8000>>i))return i;
    return -1;
}

void FN(add_six)(const u8 *a,const u8 *b,u8 *out){
    for(int j=0;j<6;j++)out[j]=a[j]+b[j];
}
void FN(sum_bonuses)(const short *eq,u8 *out){
    zero(out,6);
    for(int j=0;j<7;j++)if(eq[j]>=0){
        u8 bonus[6];item_field(eq[j],5,bonus);add_six(out,bonus,out);
    }
}
void FN(cap_bonuses)(u8 *p){
    for(int j=0;j<6;j++)p[60+j]=limit_bonus((s8)p[48+j],(s8)p[60+j]);
}
void FN(armor_totals)(const short *eq,int *def,int *eva){
    *def=*eva=0;
    for(int j=2;j<6;j++)if(eq[j]>=0){
        int v;item_field(eq[j],8,&v);*def+=v;
        item_field(eq[j],9,&v);*eva+=v;
    }
}
void FN(human_stats)(u8 *p){
    const s8 *s=(const s8 *)p+54;
    int str=s[0],intel=s[1],mag=s[2],vit=s[3],agi=s[4],luck=s[5];
    int level=p[30],type=p[11],def,eva,v;
    int hp=rounded(rounded(str,2)+vit,type==1?5:4)*(level+1)+(type==1?12:14);
    int mp=type?rounded(rounded(mag,2)+intel,8)*(level+4)+4:0;
    H(p,24)=hp>999?999:hp;H(p,28)=mp>999?999:mp;
    zero(p+78,20);
    int aim=rounded(str,4)+agi+rounded(luck,4);
    int sword=H(p,32),gun=H(p,34),ammo=H(p,44);
    if(sword>=0){
        item_field(sword,2,&v);H(p,82)=str+v;
        item_field(sword,3,&v);H(p,84)=aim+v;
    }
    if(gun>=0){
        item_field(gun,2,&v);H(p,86)=v;
        item_field(gun,3,&v);H(p,88)=aim+v;
        if(ammo>=0){item_field(ammo,2,&v);H(p,86)+=v;}
        else if(gun==78 || gun==79)H(p,88)=7*H(p,88)/8;
        else H(p,86)=H(p,88)=0;
    }
    armor_totals((const short *)(p+32),&def,&eva);
    H(p,90)=def+rounded(vit+agi,2);
    H(p,92)=eva+agi+rounded(intel,4)+rounded(luck,4);
    H(p,94)=mag+rounded(intel,8);
    H(p,96)=intel+rounded(mag,8);
}
void FN(refresh)(int i){
    u8 *p=UNIT(i);
    sum_bonuses((const short *)(p+32),p+60);
    cap_bonuses(p);add_six(p+60,p+48,p+54);human_stats(p);
}
void FN(row_scale)(int i,int row){
    if(row!=1)return;
    u8 *p=UNIT(i);
    H(p,84)=7*H(p,84)/8;H(p,88)=7*H(p,88)/8;
    H(p,90)=9*H(p,90)/8;H(p,92)=9*H(p,92)/8;
}
extern int disabled(int),full(int),full_mp(int),maximum_hp(int),formation(int);
extern void heal(int,int),fill_hp(int),restore_mp(int,int);
void FN(magic_stone)(int *ctx){
    int i=ctx[1];
    if(disabled(i)||full(i))ctx[3]=0;
    else heal(i,maximum_hp(i)/4);
}
void FN(bead)(int *ctx){
    int i=ctx[1];
    if(disabled(i)||full(i))ctx[3]=0;
    else fill_hp(i);
}
void FN(thermos)(int *ctx){
    int n=0;
    for(int k=0;k<6;k++){
        int i=formation(k);
        if(i>=0&&!disabled(i)&&!full_mp(i)){restore_mp(i,5);n++;}
    }
    if(!n)ctx[3]=0;
}
void FN(refresh_row)(int i){refresh(i);row_scale(i,back_row(i));}
