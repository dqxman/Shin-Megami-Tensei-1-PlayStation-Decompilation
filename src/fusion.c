/* OV2, PS1. Target ABI is little-endian MIPS O32. */
typedef unsigned char u8;
typedef struct { int id[3]; short kind, race; int result; } Mix;
typedef struct { short id, key; } Key;
#define FN(name) __attribute__((used,noinline,section(".fn." #name))) name
extern int race(int), group(int), alignment(int), level(int), first(int), flag(int), random_byte(void);
extern void sort_keys(int,int,Key *);
extern const u8 needs[],gates[],pools[],transforms[],law[],chaos[];
extern const signed char mates[];
extern const short recipe2[],recipe3[];
extern const int changes[];
extern const u8 *addresses[];
extern int *state;

int FN(alignment_band)(int id){
    int a=alignment(id);
    return a<112?0:a<144?1:2;
}
void FN(reject)(Mix *m){m->result=255;m->kind=6;}
void FN(slime)(Mix *m){m->result=245;}
void FN(cerberus)(Mix *m){m->result=139;m->kind=0;}
int FN(inputs_allowed)(Mix *m,int n){
    for(int i=0;i<n && i<3;i++)
        for(const u8 *p=needs;*p!=255;p+=2)
            if(*p==m->id[i] && (!p[1] || !flag(p[1])))return 0;
    return 1;
}
int FN(output_allowed)(int id){
    for(const u8 *p=gates;*p!=255;p+=2)
        if(*p==id)return p[1] && flag(p[1]);
    return 1;
}
int FN(find_level)(unsigned min,int r,int cap){
    int start=first(r);
    for(int i=first(r+1)-1;i>=start;i--)if((unsigned)level(i)>=min)return i;
    return cap?start:-1;
}
int FN(capped)(int min,int r){return find_level(min,r,1);}
int FN(strict)(int min,int r){return find_level(min,r,0);}
void FN(order_three)(Mix *m){
    Key k[3];
    for(int i=0;i<3;i++){
        int id=m->id[i],v=10884;
        if(id>=0){int l=level(id),r=race(id)-39;v=100*l+(r<0?-r:r);}
        k[i]=(Key){id,v};
    }
    sort_keys(0,3,k);
    for(int i=0;i<3;i++)m->id[i]=k[i].id;
}
void FN(swap_ids)(Mix *m,int a,int b){
    int t=m->id[b];m->id[b]=m->id[a];m->id[a]=t;
}
int FN(recipe)(int n,const short *p,Mix *m){
    for(;*p!=-1;p+=n+1){
        int j=0;
        for(;j<n;j++){
            int i=0;
            while(i<n && m->id[i]!=p[j])i++;
            if(i==n)break;
        }
        if(j==n){m->result=p[n];return 1;}
    }
    return 0;
}
int FN(recipe_two)(Mix *m){return recipe(2,recipe2,m);}
int FN(recipe_three)(Mix *m){return recipe(3,recipe3,m);}
int FN(has_pascal)(Mix *m,int n){
    for(int i=0;i<n && i<3;i++)if(m->id[i]==308)return 1;
    return 0;
}
int FN(all_undead)(Mix *m){
    for(int i=0;i<3;i++)if(m->id[i]>=0 && race(m->id[i])!=33)return 0;
    return 1;
}
int FN(high_group)(Mix *m){
    for(int i=0;i<3;i++)if(m->id[i]>=0 && group(m->id[i])>=9)return 1;
    return 0;
}
int FN(group_check)(Mix *m){
    for(int i=0;i<3;i++)if(m->id[i]>=0 && (unsigned)(group(m->id[i])-23)<2)return 1;
    return 0;
}
int FN(repeats)(Mix *m,int n){
    for(int i=0;i<n && i<3;i++)if(m->id[i]>=0 && m->result==m->id[i])return 1;
    return 0;
}
int FN(is_element)(int id){return race(id)==10;}
const u8 *FN(table)(int k){return addresses[k];}
int FN(element_pair)(int x,int y){return table(2)[8*(x-62)+y-62];}
int FN(shift_amount)(int e,int x){
    unsigned k=e-62;
    int b=table(1)[race(x)*4+(k>>1)];
    return changes[((k&1)?b:b>>4)&15];
}
int FN(partners)(int x,int y){return mates[x-62]==y;}
int FN(shift)(int x,int n){
    int r=race(x),lo=first(r),hi=first(r+1)-1,z=x+n;
    if(z<lo)return hi-(lo-1-z);
    if(z>hi)return lo-1+z-hi;
    return z;
}
void FN(classify)(int n,Mix *m){
    if((n==2 && (unsigned)(m->kind-2)<3) || (unsigned)(m->kind-5)<2)return;
    int r=race(m->result);
    m->kind=r>=25?7:r==10?1:0;
}
void FN(human)(int r,Mix *m){
    int x=m->id[race(m->id[0])==r];
    int min=level(x)/2+(random_byte()&31);
    const u8 *list=r==23?law:chaos;
    int best=294,id=-1;
    for(;*list!=255;list++){
        int k=strict(min,*list);
        if(k>=0){int l=level(k);if(l<best){id=k;best=l;}}
    }
    if(id<0)reject(m);
    else{m->result=id;m->kind=5;}
}
void FN(family)(Mix *m){
    int x=m->id[0],y=m->id[1];
    const u8 *list=pools+group(x)*4;
    int min=(level(x)+level(y))/2+3,best=294,id=-1;
    for(int j=0;j<4 && list[j]!=255;j++){
        int k=strict(min,list[j]);
        if(k>=0){int l=level(k);if(l<best){id=k;best=l;}}
    }
    if(id<0)reject(m);
    else m->result=id;
}
void FN(dark)(Mix *m){
    int x=m->id[0],y=m->id[1],a=race(x),b=race(y);
    if(x==245 || y==245){
        if(a==23 || a==24 || b==23 || b==24)reject(m);
        else m->result=x==245?y:x;
    }else if(a>=25 && b>=25){
        if(a==b){
            int r=transforms[a-25];
            if(r==255)m->result=shift(x<y?x:y,1);
            else m->result=capped((level(x)+level(y))/2+2,r);
        }else m->result=shift(level(x)<level(y)?y:x,1);
    }else{
        if(a<25){int t=x;x=y;y=t;}
        int l=level(x),k=level(y);
        if(l<k){
            if((l+k)%7==0){m->result=shift(y,-1);race(m->result);}
            else slime(m);
        }else if((l+k)%3==0)m->result=shift(x,-1);
        else slime(m);
    }
}
void FN(pair)(Mix *m){
    int x=m->id[0],y=m->id[1],a=race(x),b=race(y);
    if(has_pascal(m,2))cerberus(m);
    else{
        if(!inputs_allowed(m,2)){reject(m);return;}
        if(recipe_two(m))return;
        if(a>=25 || b>=25){
            dark(m);
            if(x==245 || y==245)return;
        }else{
            int mid=(level(x)+level(y))/2;
            int code=table(0)[a*25+b];
            if(code==255)reject(m);
            else if(code==64)family(m);
            else if(code==65){
                if(a!=10){int t=x;x=y;y=t;}
                int n=shift_amount(x,y);
                if(!n)reject(m);
                else{m->kind=n==-1?2:n==-2?3:4;m->result=shift(y,n);}
            }else if(code==66)m->result=element_pair(x,y);
            else if(code==67 || code==68)human(code-44,m);
            else if(code&128)m->result=62+(code&15);
            else m->result=capped(mid+2,code);
        }
        if(!output_allowed(m->result)){reject(m);return;}
    }
    if(repeats(m,2))slime(m);
}
void FN(ordinary_three)(Mix *m){
    int boost=8;
    for(int i=0;i<3;i++)if(race(m->id[i])>=25)boost-=4;
    order_three(m);
    int a=group(m->id[0]),b=group(m->id[1]);
    if(a>=8 || b>=8){slime(m);return;}
    int k=table(3)[a*8+b];
    if(k==255){
        int last=m->id[2];m->id[2]=-1;
        pair(m);
        if(m->result!=255){
            m->id[0]=m->result;m->id[1]=last;pair(m);
            if(m->result!=255){m->result=shift(m->result,-1);return;}
        }
        reject(m);return;
    }
    int c=group(m->id[2]);
    if(c>=8){slime(m);return;}
    int r=table(4)[c*22+k];
    if(r==255){
        int id;
        do{id=random_byte();}while(id<70 || id>=175 || !output_allowed(id));
        m->result=id;m->kind=5;return;
    }
    int sum=0;
    for(int i=0;i<3;i++)sum+=level(m->id[i]);
    m->result=capped(sum/3+boost,r);
}
void FN(one_element)(Mix *m){
    int i=0;while(i<3 && !is_element(m->id[i]))i++;
    int e=m->id[i];swap_ids(m,i,2);m->id[2]=-1;
    pair(m);
    if(m->result==255){reject(m);return;}
    m->result=shift(m->result,-1);
    if(m->result==e){slime(m);return;}
    m->id[0]=m->result;m->id[1]=e;pair(m);
}
void FN(two_elements)(Mix *m){
    int i=0;while(i<3 && is_element(m->id[i]))i++;
    swap_ids(m,i,2);
    int a=m->id[0],b=m->id[1],x=m->id[2];
    if(partners(a,b)){
        if(race(x)>=25){reject(m);return;}
        int n=shift_amount(a,x)+shift_amount(b,x);
        if(n==0)slime(m);
        else m->result=shift(x,~n);
    }else{
        m->id[2]=-1;pair(m);
        m->id[0]=m->result-1;m->id[1]=x;m->id[2]=-1;pair(m);
    }
}
void FN(three_elements)(Mix *m){
    order_three(m);
    int a=m->id[0],b=m->id[1],c=m->id[2];
    if(a<66 || c>=66){
        int base=a<66?62:66;
        const u8 *t=table(a<66?5:6);
        m->result=t[16+4*t[4*(a-base)+b-base]+c-base];
    }else{
        if(b<66)swap_ids(m,0,2);
        int last=m->id[2];m->id[2]=-1;pair(m);
        if(m->result==255)return;
        m->id[0]=m->result;m->id[1]=last;pair(m);
        if(m->result!=255)m->result=shift(m->result,-1);
    }
}
void FN(triple)(Mix *m){
    int orig[3]={m->id[0],m->id[1],m->id[2]};
    if(has_pascal(m,3))cerberus(m);
    else if(!inputs_allowed(m,3)){reject(m);return;}
    else if(all_undead(m)){
        for(int i=0;i<3;i++)if(orig[i]==236){slime(m);return;}
        m->result=236;m->kind=7;return;
    }else if(!recipe_three(m)){
        if(high_group(m)){slime(m);return;}
        if(group_check(m)){reject(m);return;}
        int n=is_element(orig[0])+is_element(orig[1])+is_element(orig[2]);
        if(!n)ordinary_three(m);
        else if(n==1)one_element(m);
        else if(n==2)two_elements(m);
        else three_elements(m);
        for(int i=0;i<3;i++)m->id[i]=orig[i];
    }
    if(repeats(m,3))slime(m);
    if(!output_allowed(m->result))reject(m);
}
int FN(preview)(int a,int b,int c,Mix *m){
    m->kind=0;
    m->id[0]=a;m->id[1]=b;
    if(*state==2){m->id[2]=b;pair(m);}
    else{m->id[2]=c;triple(m);}
    classify(*state,m);
    m->race=race(m->result);
    return (alignment_band(m->result)<<4)|(m->kind&15);
}
