/* Shop control state from OV4. Functions take validated menu inputs. */
typedef unsigned char u8;
#define FN(n) __attribute__((used,noinline,section(".fn." #n))) n
#define W(b,o) (*(int *)((b)+(o)))
#define H(b,o) (*(short *)((b)+(o)))
#define PTR(b,o) (*(u8 **)((b)+(o)))
#define ITEM(c) W(c,0x50)
#define QTY(c) W(c,0x68)
extern u8 *party;
extern const u8 *stock_ptrs[];
extern int buy_value(int),sell_value(int),category(int),owned_count(int),change_count(int,int);
extern int any_regular(void),equipped_count(short *,int),get_gear(int,int);
extern int wearer_code(int),alignment(int);
extern void item_field(int,int,void *),add_money(int),set_gear(int,int,int);
extern void refresh(int),refresh_row(int),message_item(int),message_total(int);

const u8 *FN(stock)(int i){return stock_ptrs[i];}
int FN(cash)(void){return W(party,0xba0);}
int FN(has_cash)(int n){return cash()>=n;}

int FN(filter_owned)(int mask,u8 *out){
    int count=0;
    for(int k=0;k<256;k++){
        u8 *p=party+0xc08+2*k;
        if(owned_count(p[0]) && (category(p[0])&mask)){
            if(out){*out++=p[0];*out++=p[1];}
            count++;
        }
    }
    return count;
}
int FN(swap_slot)(int person,int slot,int item,int row){
    int was=get_gear(person,slot);
    if(was!=-1)change_count(was,1);
    change_count(item,item==-1?1:-1);
    set_gear(person,slot,item);
    if(row)refresh_row(person);else refresh(person);
    return 1;
}
int FN(wearing_any)(void){
    for(int id=0;id<256;id++)if(equipped_count(0,id))return 1;
    return 0;
}
int FN(has_goods)(void){return any_regular() || wearing_any();}
int FN(commit_buy)(u8 *c){
    int unit=buy_value(ITEM(c));
    change_count(ITEM(c),QTY(c));
    add_money(-unit*QTY(c));
    return 1;
}
int FN(commit_sell)(u8 *c){
    int unit=sell_value(ITEM(c));
    change_count(ITEM(c),-QTY(c));
    add_money(unit*QTY(c));
    return has_goods();
}
int FN(worn_needed)(u8 *c){
    int count=owned_count(ITEM(c));
    return QTY(c)+equipped_count(0,ITEM(c))-count;
}
int FN(special_list)(u8 *c){
    int i=W(c,0x48);
    return i==7||i==9||i==10||(i>=36&&i<=39);
}
int FN(fits)(int id,int person){
    int gender,side;
    item_field(id,0,&gender);
    item_field(id,1,&side);
    int p=(short)wearer_code(person),a=alignment(person);
    return ((p==0&&(gender&128))||(p==1&&(gender&64))) &&
        ((a==0&&(side&1))||(a==1&&(side&2))||(a==2&&(side&4)));
}
int FN(slot_for)(int id){
    int k=category(id);
    if(k&1)return 0;
    if(k&2)return 1;
    if(k&4)return 6;
    if(k&8)return 2;
    if(k&16)return 3;
    if(k&32)return 4;
    return k&64?5:0;
}
int FN(affordable)(int id,int qty){
    unsigned unit=buy_value(id);
    return (unsigned)cash()>=unit*qty;
}
int FN(gear_mask)(int id){return category(id)&127;}
int FN(ceiling)(int n,int d){return n/d+(n%d!=0);}
int FN(sell_limit)(int id){
    int room=999999-cash();
    int bound=ceiling(room,sell_value(id));
    int owned=owned_count(id);
    return bound<owned?bound:owned;
}
int FN(worn_lock)(int id){
    int cat=category(id),bits;
    item_field(id,6,&bits);
    return cat!=4 && (bits&256)!=0;
}
int FN(quantity)(u8 *p){return H(p,0x1b8);}
int FN(set_mode)(u8 *p,int mode){
    if(H(p,0x1ba)==(short)mode)return 0;
    H(p,0x1ba)=mode;
    return 1;
}
int FN(default_qty)(u8 *c){return H(c,0x34)==2?sell_limit(ITEM(c)):1;}
int FN(line_total)(u8 *c){
    int unit=H(c,0x34)==1?buy_value(ITEM(c)):sell_value(ITEM(c));
    u8 *dialog=PTR(c,0x24);
    return unit*(dialog && H(dialog,0x2c)==1?quantity(PTR(dialog,0x34)):default_qty(c));
}
int FN(set_quote)(u8 *c,int unit){
    message_item(ITEM(c));
    message_total(unit*QTY(c));
    return 1;
}
u8 *FN(active_list)(u8 *c){
    u8 *list=PTR(c,4);
    return list && H(list,0x2c)==1?PTR(list,0x34):0;
}
int FN(chosen)(u8 *c){return c[0xd6c+H(active_list(c),0x26)];}
int FN(has_gear)(int list){
    const u8 *p=stock(list)+1;
    int count=*stock(list)+1;
    for(int i=0;i<count;i++)if(gear_mask(p[i]))return 1;
    return 0;
}
