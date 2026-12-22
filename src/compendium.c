/* English v1.1 data accessors. The test linker supplies original table addresses. */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
#define FN(n) __attribute__((used,noinline,section(".fn." #n))) n
#define REC(i) (records+26*(i))
#define SK(i) (skills+6*(i))
extern const u8 *records;
extern const u8 extras[],skills[];
extern const u16 *const items[],*const names[],*const magic[],*const races[];
extern int rounded_div(int,int),choose_column(int,int),exchange(int);

int FN(base_hp)(int id){return *(const short *)(REC(id)+2);}
int FN(base_mp)(int id){return *(const short *)(REC(id)+4);}
int FN(race_id)(int id){
    if(id<0)return -1;
    if(id<295)return (s8)REC(id)[0];
    return extras[id-294];
}
int FN(exchange_group)(int id){return exchange(race_id(id));}
int FN(affinity_row)(int id){return (s8)REC(id)[15];}
int FN(attack_pattern)(int id){return (s8)REC(id)[16];}
int FN(formation_code)(int id){return REC(id)[14]>>4;}
int FN(record_low)(int id){return REC(id)[14]&15;}
int FN(experience_code)(int id){return REC(id)[21]>>4;}
int FN(drop_code)(int id){return REC(id)[21]&15;}
int FN(money_code)(int id){return REC(id)[23]>>4;}
int FN(mag_code)(int id){return REC(id)[23]&15;}
int FN(drop_item)(int id){return REC(id)[22];}
int FN(alignment_byte)(int id){return REC(id)[13];}
int FN(skill_affinity)(int id){return SK(id)[0]&15;}
int FN(skill_flags)(int id){return SK(id)[0]&240;}
int FN(skill_cost)(int id){return SK(id)[3];}
int FN(skill_effect)(int id){return *(const u16 *)(SK(id)+4);}
int FN(skill_power)(int id){return SK(id)[1];}
const u16 *FN(item_text)(int id){return items[id];}
const u16 *FN(demon_text)(int id){return names[id];}
const u16 *FN(skill_text)(int id){return magic[id];}
const u16 *FN(race_text)(int id){return races[id];}

void FN(derive_stats)(int level,const s8 *s,u16 *out){
    int str=s[0],intel=s[1],mag=s[2],vit=s[3],agi=s[4];
    out[2]=3*str+rounded_div(vit,4)+(level>=20?level-19:0);
    out[3]=agi+rounded_div(str,4);
    out[6]=2*vit+rounded_div(str,4)+(level/2>=10?level/2-9:0);
    out[7]=agi+rounded_div(intel,8);
    out[8]=mag+rounded_div(intel,8);
    out[9]=intel+rounded_div(mag,8);
}
void FN(refresh_stats)(u8 *slot){
    derive_stats(slot[30],(const s8 *)(slot+54),(u16 *)(slot+78));
}
int FN(count_from_row)(int row){return row==15?0x8000:choose_column(2,row);}
int FN(normal_count)(int id){return count_from_row(attack_pattern(id)&15);}
