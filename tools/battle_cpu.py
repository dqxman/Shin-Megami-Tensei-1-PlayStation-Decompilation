"""Small test-only interpreter for the instructions in the reviewed routines.
No system emulation. All pointers are guest addresses. Fail on unknown code.
"""
from struct import unpack_from, pack_into
from battle_index import INDEX
BASE, STACK, GP, MASK = 0x80000000,0x801ff000,0x800b6c5c,0xffffffff
PARTY, FIELD, WORK = 0x8010bed0,0x80140000,0x80158000
INFO, CELLS, REGIONS = 0x80159000,0x80160000,0x80162000
def signed(x): return (x^0x80000000)-0x80000000

class Machine:
    def __init__(self,exe,data,compiled=None,index=INDEX,common=None):
        self.m=bytearray(0x380000)
        self.m[0x10000:0x10000+len(exe)-2048]=exe[2048:]
        self.m[0x117790:0x125790]=data[:0xe000]
        self.put(BASE+0xb7404,FIELD)
        self.put(BASE+0x125360,WORK)
        self.put(GP+0x2e8,INFO)
        self.put(INFO+4,CELLS)
        self.put(INFO+0x20,REGIONS)
        self.entries={}
        self.code={}
        if compiled:
            for addr,section in compiled.items():
                if not BASE<=addr<=BASE+len(self.m)-len(section):raise ValueError('ELF section out of range')
                self.m[addr-BASE:addr-BASE+len(section)]=section
        for i,(a,end,name,_) in enumerate(index+(common if common is not None else [(0x4c69c,0x4c6b0,'status',''),(0x4ca20,0x4ca40,'level','')])):
            if compiled and i<len(index):
                entry=0x80300000+4096*i
                block=compiled[entry]
            else:
                entry=BASE+a
                block=self.m[a:end]
            self.entries[name]=entry
            for j in range(0,len(block),4):
                self.code[entry+j]=unpack_from('<I',block,j)[0]
    def put(self,a,x,n=4):
        pack_into({1:'B',2:'<H',4:'<I'}[n],self.m,a-BASE,x&((1<<(8*n))-1))
    def get(self,a,n=4):
        return unpack_from({1:'B',2:'<H',4:'<I'}[n],self.m,a-BASE)[0]
    def external(self,pc,r):
        # Record arguments independent of scratch addresses on the stack.
        a,b,c,d=r[4:8]
        t=pc-BASE
        log=self.log.append
        if t==0x9c80c:
            log('draw')
            return self.draw
        if t==0x2ca84:
            log(('tile',a,b))
            return self.tile
        if t==0x2f4a0:
            log('modifier')
            return self.mod
        if t in (0x2f734,0x17164):
            log(t)
            if not STACK-512<=a<=STACK-16: raise ValueError('Position pointer')
            self.put(a+8,self.x)
            self.put(a+12,self.z)
        elif t==0x458a8:
            log((t,a,b))
            if not all(STACK-512<=p<=STACK-4 for p in (c,d)): raise ValueError('Field output')
            self.put(c,1)
            self.put(d,2)
        elif t==0x4af48:
            log(('secondary',a))
            return self.other
        elif t==0x9c6bc:
            if b!=124 or not PARTY<=a<=PARTY+23*124: raise ValueError('Slot range')
            log((t,a,b))
            self.m[a-BASE:a-BASE+b]=bytes(b)
            self.dirty.update(range(a,a+b))
        elif t in (0x4ccb0,0x6b91c): log((t,a,b,self.get(PARTY+a*124+98,2)))
        elif t==0x4b9b8: log((t,a,b,c))
        else: raise ValueError(f'Unmapped PC {pc:08X}')
        return 0
    def run(self,name,*args):
        self.log=[]
        self.dirty=set()
        r=[0]*32
        for i, value in enumerate(args[:4]):
            r[4+i] = value & MASK
        # MIPS o32 reserves four argument words before the first stack argument.
        sp = STACK
        if len(args) > 4:
            sp -= (4*len(args)+7) & ~7
            for i, value in enumerate(args[4:], 4):
                self.put(sp+4*i, value)
        r[28:32]=[GP,sp,0x12343210,MASK]
        r[16:24]=range(100,108)
        if name=="skill_base":r[17]=args[1]&MASK
        saved=r[16:24]+r[28:31]
        pc=self.entries[name]
        branch=load=None
        hi=lo=0
        for step in range(getattr(self, 'step_limit', 16000)):
            if pc==MASK:
                if r[16:24]+r[28:31]!=saved: raise ValueError('Register not restored')
                return r[2],tuple(self.log),{a:self.m[a-BASE] for a in self.dirty}
            w=self.code.get(pc)
            if w is None:
                if branch is not None or load: raise ValueError('Pending delay on hook')
                r[2]=self.external(pc,r)&MASK
                pc=r[31]
                continue
            op,s,t,d,sh,f=w>>26,w>>21&31,w>>16&31,w>>11&31,w>>6&31,w&63
            x,y=r[s],r[t]
            u=w&65535
            imm=(u^32768)-32768
            dest,branch=branch,None
            if load:
                # The second half of an unaligned read sees the first merge.
                if op in (34,38) and t==load[0]: y=load[1]
                if load[0]: r[load[0]]=load[1]
                load=None
            if op==0:
                if f==0:r[d]=y<<sh&MASK
                elif f==2:r[d]=y>>sh
                elif f==3:r[d]=(signed(y)>>sh)&MASK
                elif f==4:r[d]=y<<(x&31)&MASK
                elif f==6:r[d]=y>>(x&31)
                elif f==7:r[d]=(signed(y)>>(x&31))&MASK
                elif f==8:branch=x
                elif f==9:  # JALR links past the delay slot.
                    branch=x
                    r[d]=(pc+8)&MASK
                elif f==16:r[d]=hi
                elif f==18:r[d]=lo
                elif f in (24,25):
                    v=signed(x)*signed(y) if f==24 else x*y
                    lo,hi=v&MASK,(v>>32)&MASK
                elif f in (26,27):
                    a,b=(signed(x),signed(y)) if f==26 else (x,y)
                    q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
                    lo,hi=q&MASK,(a-q*b)&MASK
                elif f==33:r[d]=(x+y)&MASK
                elif f==35:r[d]=(x-y)&MASK
                elif f==36:r[d]=x&y
                elif f==37:r[d]=x|y
                elif f==38:r[d]=x^y
                elif f==39:r[d]=~(x|y)&MASK
                elif f==42:r[d]=int(signed(x)<signed(y))
                elif f==43:r[d]=int(x<y)
                elif f==52 and x!=y:pass
                else:raise ValueError(f'Special {f} at {pc:x}')
            elif op in (2,3):
                branch=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
                if op==3:r[31]=pc+8
            elif op in (1,4,5,6,7):
                if {1:(signed(x)>=0 if t==1 else signed(x)<0),4:x==y,5:x!=y,6:signed(x)<=0,7:signed(x)>0}[op]:
                    branch=pc+4+4*imm
            elif op==9:r[t]=(x+imm)&MASK
            elif op==10:r[t]=int(signed(x)<imm)
            elif op==11:r[t]=int(x<(imm&MASK))
            elif op==12:r[t]=x&u
            elif op==13:r[t]=x|u
            elif op==14:r[t]=x^u
            elif op==15:r[t]=u<<16
            elif op in (32,33,34,35,36,37,38,40,41,42,43,46):
                a=(x+imm)&MASK
                if not (BASE<=a<=STACK or (op<40 and 0x80300000<=a<0x80380000)):raise ValueError(f'Address {a:x} at {pc:x}')
                n=(1,2,4,4)[op&3]
                if op in (34,38,42,46):
                    k=a&3
                    a&=~3
                    v=self.get(a)
                    if op==34:load=t,((v<<(24-8*k))&MASK)|(y&((1<<(24-8*k))-1))
                    if op==38:load=t,(v>>(8*k))|(y&((MASK<<(32-8*k))&MASK))
                    if op==42:y=(y>>(24-8*k))|(v&(MASK<<(8+8*k)))
                    if op==46:y=(y<<(8*k))|(v&((1<<(8*k))-1))
                elif a%n: raise ValueError(f'Alignment {a:x} at {pc:x}')
                elif op<40:
                    v=self.get(a,n)
                    if op==32:v=((v^128)-128)&MASK
                    if op==33:v=((v^32768)-32768)&MASK
                    load=t,v
                if op>=40:
                    self.put(a,y,n)
                    if not STACK-1024<=a<STACK:self.dirty.update(range(a,a+n))
            else:raise ValueError(f'Opcode {op} at {pc:x}')
            r[0]=0
            pc=pc+4 if dest is None else dest
        raise ValueError(f'Budget exceeded at {pc:x}')
