/* Apache-2.0. Linux amd64 assembler and dynamic ELF writer for emit.c.
 * Only accepts the documented Puppy output dialect. No host binutils.
 * One translation unit, one stream. All writes follow final relocation. */
long puppy_syscall(long n, long a, long b, long c);
typedef unsigned long U;
enum { BASE=4194304, RX=3145728, RW=2097152, META=65536,
       NAMES=32768, REFS=65536, INPUT=4194304 };
static char source[INPUT];
/* Core requires a literal array extent here, RX + RW bytes. */
static char image[5242880];
static int pc;
static int data;
static int ro;
static int section;
static int nesting;
static int saved[16];
static char *line;
static int used;
static char *names[NAMES];
static int next[NAMES];
static int slots[8192];
static int addr[NAMES];
static int count;
static int places[REFS];
static int targets[REFS];
static int modes[REFS];

static int length(char *p) {
  int n=0;
  while (p[n]) n++;
  return n;
}
static void error(int rc) {
  if (line) puppy_syscall(1,2,(long)line,length(line));
  puppy_syscall(1,2,(long)"\n",1);
  puppy_syscall(60,rc,0,0);
}
static int same(char *p,char *q) {
  while (*q && *p==*q) { p++; q++; }
  return *q==*p;
}
static char *after(char *p,char *q) {
  while (*q && *p==*q) { p++; q++; }
  if (*q) return 0;
  return p;
}
static int sym(char *p) {
  int h=0;
  int i=0;
  if (!*p) error(2);
  while (p[i]) {
    int c=p[i++];
    if (!(c==46 || c==95 || (c>=48 && c<=57) || (c>=65 && c<=90) ||
          (c>=97 && c<=122))) error(2);
    h=(h*31+c)&8191;
  }
  i=slots[h];
  while (i) {
    if (same(names[i],p)) return i;
    i=next[i];
  }
  if (used>=NAMES-1) error(3);
  i=++used;
  names[i]=p;
  next[i]=slots[h];
  slots[h]=i;
  return i;
}
static void define(char *p,int a) {
  int k=sym(p);
  /* A strong definition can replace tentative .comm storage. */
  if (addr[k]>0) error(2);
  addr[k]=a;
}
static void put(int k,U x,int n) {
  if (k<0 || k>RX+RW-n) error(3);
  while (n--) { image[k++]=(char)x; x=x>>8; }
}
static int reserve(int n) {
  int k;
  if (n<0) error(3);
  if (section==2) {
    if (n>RW-ro) error(3);
    k=RX+ro;
    ro+=n;
  } else if (section==1) {
    if (n>262144-data) error(3);
    k=RX+data;
    data+=n;
  } else {
    if (n>RX-pc) error(3);
    k=pc;
    pc+=n;
  }
  return k;
}
static void emit(U x,int n) { put(reserve(n),x,n); }
static void bytes(char *p) {
  while (*p) {
    int a=*p++;
    int b=*p++;
    emit((a>57?a-87:a-48)*16+(b>57?b-87:b-48),1);
  }
}
static U number(char *p) {
  U x=0;
  int neg=*p==45;
  if (neg || *p==43) p++;
  if (!*p) error(2);
  while (*p) {
    int c=*p++-48;
    U old=x;
    if (c<0 || c>9) error(2);
    x=x*10+c;
    if (x/10!=old) error(3);
  }
  if (neg) return 0-x;
  return x;
}
static char *split(char *p,int c) {
  while (*p && *p!=c) p++;
  if (!*p) error(2);
  *p=0;
  return p+1;
}
/* 0 = RIP relative, 1 = frame size constant, 2 = data address. */
static void ref(char *p,int mode) {
  if (count>=REFS) error(3);
  targets[count]=sym(p);
  places[count]=reserve(mode==2?8:4);
  modes[count++]=mode;
}
static void fix(void) {
  int i;
  for (i=0;i<count;i++) {
    int k=places[i];
    int a=addr[targets[i]];
    if (a<0) a=-a;
    if (!a) { line=names[targets[i]]; error(2); }
    if (modes[i]==1) a--;
    if (!modes[i]) a-=BASE+k+4;
    put(k,a,modes[i]==2?8:4);
  }
}
static void integer(char *p,int n) {
  U x=number(p);
  if (x>>((unsigned)n*8)) error(3);
  emit(x,n);
}
static void directive(char *s) {
  char *p;
  if (same(s,".text") || same(s,".intel_syntax noprefix") ||
      same(s,".section .note.GNU-stack,\"\",@progbits")) {
    if (section) error(2);
    return;
  }
  if (same(s,".pushsection .data") || same(s,".pushsection .rodata")) {
    if (nesting>=16) error(3);
    saved[nesting++]=section;
    section=same(s,".pushsection .data")?1:2;
    return;
  }
  if (same(s,".popsection")) {
    if (!nesting) error(2);
    section=saved[--nesting];
    return;
  }
  if (after(s,".globl ")) { sym(s+7); return; }
  p=after(s,".set ");
  if (p) {
    U n=number(split(p,44));
    if (n>=2147483647 || !after(p,".FS")) error(2);
    define(p,(int)n+1);
    return;
  }
  p=after(s,".comm ");
  if (p) {
    char *size=split(p,44);
    char *alignment=split(size,44);
    U n=number(size);
    int save=section;
    if (!same(alignment,"16")) error(2);
    if (n>RW) error(3);
    section=1;
    reserve((-data)&15);
    define(p,-(BASE+reserve(n)));
    section=save;
    return;
  }
  if (same(s,".balign 16")) { reserve((-reserve(0))&15); return; }
  if (after(s,".zero ")) {
    U n=number(s+6);
    if (n>RW) error(3);
    reserve(n);
    return;
  }
  if (after(s,".byte ")) { integer(s+6,1); return; }
  if (after(s,".short ")) { integer(s+7,2); return; }
  if (after(s,".long ")) { integer(s+6,4); return; }
  if (after(s,".quad ")) {
    if (s[6]==46) ref(s+6,2);
    else emit(number(s+6),8);
    return;
  }
  if (same(s,".double 0.0")) { emit(0,8); return; }
  if (same(s,".double 1.0")) { emit((U)1023<<52,8); return; }
  if (same(s,".double 4294967296.0")) { emit((U)1055<<52,8); return; }
  error(2);
}

/* Exact register and x87 forms produced by the bridge. */
static char *forms[128];
static char *codes[128];
static int nf;
static void form(char *name,char *op) {
  if (nf>=128) error(3);
  forms[nf]=name;
  codes[nf++]=op;
}
static void table(void) {
  form("mov rcx,rax","4889c1");
  form("pop rax","58");
  form("movsxd rax,eax","4863c0");
  form("push rax","50");
  form("movsxd rax,DWORD PTR [rax]","486300");
  form("mov rax,[rax]","488b00");
  form("test rax,rax","4885c0");
  form("pop rcx","59");
  form("add rax,rcx","4801c8");
  form("cmp rax,rcx","4839c8");
  form("movzx eax,al","0fb6c0");
  form("mov [rcx],rax","488901");
  form("mov [rcx],eax","8901");
  form("mov rdi,rax","4889c7");
  form("mov rsi,rax","4889c6");
  form("mov rdx,rax","4889c2");
  form("mov r8,rax","4989c0");
  form("mov r11,rax","4989c3");
  form("call r11","41ffd3");
  form("mov rax,rdi","4889f8");
  form("mov rax,rsi","4889f0");
  form("mov rax,rdx","4889d0");
  form("mov rax,rcx","4889c8");
  form("mov rax,r8","4c89c0");
  form("mov rax,r9","4c89c8");
  form("mov rdi,rcx","4889cf");
  form("mov rbp,rsp","4889e5");
  form("push rbp","55");
  form("leave","c9");
  form("ret","c3");
  form("pop rdi","5f");
  form("pop rsi","5e");
  form("pop rdx","5a");
  form("pop r8","4158");
  form("pop r9","4159");
  form("mov [rsp-8],rax","48894424f8");
  form("mov rax,[rsp-8]","488b4424f8");
  form("mov [rcx],ax","668901");
  form("mov [rcx],al","8801");
  form("mov [rcx],esi","8931");
  form("mov [rcx],si","668931");
  form("mov esi,[rcx]","8b31");
  form("mov eax,[rax]","8b00");
  form("mov eax,eax","89c0");
  form("mov [rax+8],rcx","48894808");
  form("mov [rax+16],rcx","48894810");
  form("mov DWORD PTR [rax+4],48","c7400430000000");
  form("mov rax,[rbp+16]","488b4510");
  form("movsx rax,BYTE PTR [rax]","480fbe00");
  form("movsx rax,WORD PTR [rax]","480fbf00");
  form("movsx rax,al","480fbec0");
  form("movsx rax,ax","480fbfc0");
  form("movzx eax,BYTE PTR [rax]","0fb600");
  form("movzx eax,WORD PTR [rax]","0fb700");
  form("movzx eax,ax","0fb7c0");
  form("movzx esi,WORD PTR [rcx]","0fb731");
  form("cmp eax,ecx","39c8");
  form("cqo","4899");
  form("div rcx","48f7f1");
  form("idiv rcx","48f7f9");
  form("imul rax,rcx","480fafc1");
  form("neg rax","48f7d8");
  form("not rax","48f7d0");
  form("or rax,rcx","4809c8");
  form("or rsi,rdx","4809d6");
  form("and rax,rcx","4821c8");
  form("sub rcx,rax","4829c1");
  form("sub rsp,rax","4829c4");
  form("xor eax,eax","31c0");
  form("xor edx,edx","31d2");
  form("xor rax,rcx","4831c8");
  form("sar rax,cl","48d3f8");
  form("shl rax,cl","48d3e0");
  form("shr rax,cl","48d3e8");
  form("seta al","0f97c0");
  form("setae al","0f93c0");
  form("setb al","0f92c0");
  form("setbe al","0f96c0");
  form("sete al","0f94c0");
  form("setg al","0f9fc0");
  form("setge al","0f9dc0");
  form("setl al","0f9cc0");
  form("setle al","0f9ec0");
  form("setne al","0f95c0");
  form("rep movsb","f3a4");
  form("rep stosb","f3aa");
  form("faddp","dec1");
  form("fchs","d9e0");
  form("fdivp","def9");
  form("fmulp","dec9");
  form("fsubp","dee9");
  form("fild QWORD PTR [rsp-8]","df6c24f8");
  form("fisttp QWORD PTR [rsp-8]","dd4c24f8");
  form("fld DWORD PTR [rax]","d900");
  form("fld DWORD PTR [rsp-8]","d94424f8");
  form("fld QWORD PTR [rax]","dd00");
  form("fld QWORD PTR [rsp-8]","dd4424f8");
  form("fld TBYTE PTR [rax]","db28");
  form("fld st(0)","d9c0");
  form("fst DWORD PTR [rcx]","d911");
  form("fst QWORD PTR [rcx]","dd11");
  form("fstp QWORD PTR [rsp]","dd1c24");
  form("fstp TBYTE PTR [rcx]","db39");
  form("fstp st(0)","ddd8");
  form("fucomip st,st(1)","dfe9");
  form("fxch","d9c9");
  form("movq [rsp-8],xmm0","660fd64424f8");
  form("movq rax,xmm0","66480f7ec0");
  form("movq xmm0,QWORD PTR [rsp]","f30f7e0424");
  form("movq xmm1,QWORD PTR [rsp]","f30f7e0c24");
}

static void imm(char *op,char *s,int n) {
  U x=number(s);
  bytes(op);
  if (n==1 && x>255) error(3);
  if (n==4 && x>4294967295 && x<(U)-2147483648) error(3);
  emit(x,n);
}
static int reg(char *p) {
  if (same(p,"rax")) return 0;
  if (same(p,"rcx")) return 1;
  if (same(p,"rdx")) return 2;
  if (same(p,"rsp")) return 4;
  if (same(p,"rsi")) return 6;
  if (same(p,"rdi")) return 7;
  if (same(p,"r8")) return 8;
  if (same(p,"r9")) return 9;
  error(2);
  return 0;
}
static void memory(char *p,int kind) {
  char *rest=split(p,93);
  int r;
  if (kind<2) {
    if (*rest) error(2);
    if (!kind) {
      if (same(p,"stdout") || same(p,"stderr")) bytes("488b05");
      else bytes("488d05");
    } else bytes("dd05");
    ref(p,0);
    return;
  }
  if (kind==2 || kind==3) {
    if (*rest) error(2);
    bytes(kind==2?"488d85":"488d8d");
  } else {
    if (*rest!=44) error(2);
    rest++;
    if (kind==4) {
      r=reg(rest);
      bytes(r>=8?"4c89":"4889");
    } else {
      if (!after(rest,"xmm")) error(2);
      if (!rest[3] || rest[4] || rest[3]<48 || rest[3]>55) error(2);
      r=rest[3]-48;
      bytes("0f29");
    }
    emit(133+8*(r&7),1);
  }
  imm("",p,4);
}
static void instruction(char *s) {
  int i;
  char *p;
  if (section) error(2);
  for (i=0;i<nf;i++) {
    if (same(s,forms[i])) { bytes(codes[i]); return; }
  }
  if ((p=after(s,"lea rax,[rip+"))) memory(p,0);
  else if ((p=after(s,"fld QWORD PTR [rip+"))) memory(p,1);
  else if ((p=after(s,"lea rax,[rbp"))) memory(p,2);
  else if ((p=after(s,"lea rcx,[rbp"))) memory(p,3);
  else if ((p=after(s,"mov [rbp"))) memory(p,4);
  else if ((p=after(s,"movaps [rbp"))) memory(p,5);
  else if ((p=after(s,"mov rax,"))) imm("48b8",p,8);
  else if ((p=after(s,"mov rcx,"))) imm("48b9",p,8);
  else if ((p=after(s,"mov eax,"))) imm("b8",p,4);
  else if ((p=after(s,"mov edi,"))) imm("bf",p,4);
  else if ((p=after(s,"mov ecx,"))) imm("b9",p,4);
  else if ((p=after(s,"mov DWORD PTR [rax],"))) imm("c700",p,4);
  else if ((p=after(s,"jmp "))) { bytes("e9"); ref(p,0); }
  else if ((p=after(s,"jz "))) { bytes("0f84"); ref(p,0); }
  else if ((p=after(s,"je "))) { bytes("0f84"); ref(p,0); }
  else if ((p=after(s,"jnz "))) { bytes("0f85"); ref(p,0); }
  else if (same(s,"jbe 1f")) { bytes("0f86"); ref(".one",0); }
  else if (same(s,"1: add rax,15")) { define(".one",BASE+pc); imm("4805","15",4); }
  else if (same(s,"call exit")) { bytes("e8"); ref("exit",0); }
  else if ((p=after(s,"sub rsp, OFFSET FLAT:"))) { bytes("4881ec"); ref(p,1); }
  else if ((p=after(s,"add rax,"))) imm("4805",p,4);
  else if ((p=after(s,"add rsp,"))) imm("4881c4",p,4);
  else if ((p=after(s,"sub rax,"))) imm("482d",p,4);
  else if ((p=after(s,"sub rsp,"))) imm("4881ec",p,4);
  else if ((p=after(s,"and eax,"))) imm("25",p,4);
  else if ((p=after(s,"and rax,"))) imm("4825",p,4);
  else if ((p=after(s,"and rsi,"))) imm("4881e6",p,4);
  else if ((p=after(s,"cmp rax,"))) imm("483d",p,4);
  else if ((p=after(s,"imul rax,"))) imm("4869c0",p,4);
  else if ((p=after(s,"imul rcx,"))) imm("4869c9",p,4);
  else if ((p=after(s,"shl rdx,"))) imm("48c1e2",p,1);
  else if ((p=after(s,"shr rax,"))) imm("48c1e8",p,1);
  else error(2);
}
static void parse(char *s) {
  int n=length(s);
  if (!n) return;
  line=s;
  if (s[n-1]==58) {
    s[n-1]=0;
    define(s,BASE+reserve(0));
  } else if (*s==46) directive(s);
  else instruction(s);
}

/* Dynamic metadata lives at the front of the RW segment. */
enum { DATA=7340032, HASH=4096, SYM=8192, STR=16384, REL=32768, GOT=49152 };
static int strings;
static int dynamic;
static int ph;
static int addstr(char *s) {
  int k=strings;
  while (*s) {
    if (STR+strings>=REL-1) error(3);
    image[RX+STR+strings++]=*s++;
  }
  strings++;
  return k;
}
static void tag(int id,int value) {
  put(RX+dynamic,id,8);
  put(RX+dynamic+8,value,8);
  dynamic+=16;
}
static void imports(void) {
  int i;
  int n=0;
  strings=1;
  tag(1,addstr("libc.so.6"));
  tag(1,addstr("libm.so.6"));
  for (i=1;i<=used;i++) {
    if (!addr[i]) {
      int slot=GOT+n*8;
      int r=RX+REL+n*24;
      int s;
      char *name=names[i];
      if (name[0]==46 || same(name,"main")) { line=name; error(2); }
      if (++n>255) error(3);
      s=RX+SYM+n*24;
      put(s,addstr(name),4);
      put(s+4,16,1);
      put(r,DATA+slot,8);
      put(r+8,6,4);
      put(r+12,n,4);
      if (same(name,"stderr") || same(name,"stdout")) {
        addr[i]=DATA+slot;
      } else {
        addr[i]=BASE+pc;
        bytes("ff25");
        emit(DATA+slot-BASE-pc-4,4);
      }
    }
  }
  /* No exported symbols. The dynamic linker resolves imports by name. */
  put(RX+HASH,1,4);
  put(RX+HASH+4,n+1,4);
  tag(4,DATA+HASH);
  tag(5,DATA+STR);
  tag(10,strings);
  tag(6,DATA+SYM);
  tag(11,24);
  tag(7,DATA+REL);
  tag(8,n*24);
  tag(9,24);
  tag(0,0);
}
static void segment(int type,int flags,int offset,int va,int size,int align) {
  put(ph,type,4);
  put(ph+4,flags,4);
  put(ph+8,offset,8);
  put(ph+16,va,8);
  put(ph+24,va,8);
  put(ph+32,size,8);
  put(ph+40,size,8);
  put(ph+48,align,8);
  ph+=56;
}
static void header(void) {
  char *loader="/lib64/ld-linux-x86-64.so.2";
  int i;
  put(0,0x464c457f,4);
  put(4,0x010102,4);
  put(16,2,2);
  put(18,62,2);
  put(20,1,4);
  put(24,BASE+4096,8);
  put(32,64,8);
  put(52,64,2);
  put(54,56,2);
  put(56,6,2);
  ph=64;
  segment(6,4,64,BASE+64,336,8);
  segment(3,4,512,BASE+512,length(loader)+1,1);
  segment(1,5,0,BASE,pc,4096);
  segment(1,6,pc,DATA,data,4096);
  segment(2,6,pc,DATA,dynamic,8);
  segment(0x6474e551,6,0,0,0,16);
  for (i=0;loader[i];i++) image[512+i]=loader[i];
}
static void send(char *p,int n) {
  while (n) {
    long w=puppy_syscall(1,1,(long)p,n);
    if (w==-4) continue;
    if (w<=0) error(1);
    n-=w;
    p+=w;
  }
}
int main(void) {
  int n=0;
  int start=0;
  int i;
  pc=4096;
  data=META;
  ro=262144;
  table();
  /* SysV startup. Forward the loader finalizer, argc, argv and stack end. */
  bytes("31ed4989d15e4889e24883e4f050544531c031c9488d3d");
  ref("main",0);
  bytes("e8");
  ref("__libc_start_main",0);
  bytes("f4");
  for (;;) {
    long r=puppy_syscall(0,0,(long)(source+n),INPUT-n);
    if (r==-4) continue;
    if (r<0) error(1);
    if (!r) break;
    n+=r;
    if (n>=INPUT) error(3);
  }
  for (i=0;i<n;i++) {
    if (!source[i]) error(2);
    if (source[i]==10) {
      source[i]=0;
      parse(source+start);
      start=i+1;
    }
  }
  if (start!=n || nesting) error(2);
  imports();
  fix();
  reserve((-pc)&4095);
  data=ro;
  header();
  send(image,pc);
  send(image+RX,data);
  return 0;
}
