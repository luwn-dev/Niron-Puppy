/* puppy/core/compile.c — parser, type checker and direct x86-64 SysV codegen.
 *
 * Apache-2.0 (Niron-Puppy). Single-pass C subset compiler:
 *   lexer -> declarations/expressions -> machine code + fixup tables.
 * No AST: every expression leaves its value in RAX; lvalues leave their
 * address in RAX; binary operators use RCX as the left operand register.
 */
#include "puppy.h"

static Image *im;

enum {
  MAX_SYM = 1024, MAX_LOC = 512, MAX_FIX = 32768, MAX_LBL = 32768,
  MAX_TAG = 256, MAX_TD = 256, MAX_EN = 512
};

enum { RAX = 0, RCX = 1, RDX = 2, RBX = 3, RSP = 4, RBP = 5, RSI = 6, RDI = 7 };
enum {
  CC_E = 4, CC_NE = 5, CC_L = 0xC, CC_GE = 0xD, CC_LE = 0xE, CC_G = 0xF,
  CC_B = 2, CC_AE = 3, CC_BE = 6, CC_A = 7
};

typedef struct {
  char *name;
  Type *ty;
  int is_func;
  int defined;
  u64 off;
} Sym;

static Sym syms[MAX_SYM];
static int n_syms;

typedef struct {
  char *name;
  Type *ty;
  int off;
} Loc;

static Loc locs[MAX_LOC];
static int n_locs;

typedef struct {
  int kind;
  int seg;
  u64 pos;
  char *sym;
  int lbl;
} Fix;

static Fix fixes[MAX_FIX];
static int n_fix;

static u64 lbl_off[MAX_LBL];
static int lbl_sec[MAX_LBL];
static int lbl_def[MAX_LBL];
static int n_lbl;

typedef struct {
  char *name;
  Type *ty;
} Named;

static Named tags[MAX_TAG];
static int n_tags;
static Named typedefs[MAX_TD];
static int n_typedefs;

typedef struct {
  char *name;
  i64 val;
} EnumC;

static EnumC enums[MAX_EN];
static int n_enums;

static Token t;
static int frame_cur;
static u64 sub_rsp_at;
static int sp_odd;
static int break_lbl[32];
static int cont_lbl[32];
static int n_loop;
static int saw_extern;
static u64 data_size;

static Type *param_ty[8];
static char *param_name[8];
static int n_params;

/* ---- forward declarations ---- */
static Type *expr(void);
static Type *assign(void);
static Type *conditional(void);
static Type *lor_level(void);
static Type *land_level(void);
static Type *bor_level(void);
static Type *bxor_level(void);
static Type *band_level(void);
static Type *eq_level(void);
static Type *rel_level(void);
static Type *shift_level(void);
static Type *add_level(void);
static Type *mul_level(void);
static Type *unary(void);
static Type *postfix(void);
static Type *lvalue(void);
static Type *chain(Type *ty, int is_addr);
static Type *declspec(void);
static Type *declarator(Type *base, char **name);
static Type *struct_spec(int kind);
static Type *enum_spec(void);
static void stmt(void);
static void func_def(Sym *s, Type *fty);
static void call_sym(char *name);

/* ---- emitted bytes ---- */
static void e8(int v) { buf_u8(&im->code, v); }
static void e32(u32 v) { buf_u32(&im->code, v); }
static void e64(u64 v) { buf_u64(&im->code, v); }

static void rex(int w, int reg, int base) {
  int v = 0x40;
  if (w) v = v | 8;
  if (reg >= 8) v = v | 4;
  if (base >= 8) v = v | 1;
  if (v != 0x40 || w) e8(v);
}

static void modrm_rr(int reg, int rm) { e8(0xC0 | ((reg & 7) << 3) | (rm & 7)); }

static void modrm_mem(int reg, int base, int disp) {
  e8(0x80 | ((reg & 7) << 3) | (base & 7));
  e32((u32)disp);
}

static void mov_rax_imm(u64 v) {
  rex(1, 0, RAX);
  e8(0xB8);
  e64(v);
}

static void mov_rr(int dst, int src) {
  rex(1, src, dst);
  e8(0x89);
  modrm_rr(src, dst);
}

static void push_rax(void) { e8(0x50); sp_odd = sp_odd ^ 1; }
static void pop_rcx(void) { e8(0x59); sp_odd = sp_odd ^ 1; }

static void pop_r(int r) {
  if (r >= 8) e8(0x41);
  e8(0x58 + (r & 7));
  sp_odd = sp_odd ^ 1;
}

static void alu_rr(int op, int dst, int src) {
  rex(1, src, dst);
  e8(op);
  modrm_rr(src, dst);
}

static void alu_ri(int ext, int reg, int imm) {
  rex(1, 0, reg);
  e8(0x81);
  modrm_rr(ext, reg);
  e32((u32)imm);
}

static void imul_rr(int dst, int src) {
  rex(1, dst, src);
  e8(0x0F);
  e8(0xAF);
  modrm_rr(dst, src);
}

static void mul_imm(int k) {
  rex(1, 0, RAX);
  e8(0x69);
  modrm_rr(0, RAX);
  e32((u32)k);
}

static void neg_rax(void) {
  rex(1, 0, RAX);
  e8(0xF7);
  modrm_rr(3, RAX);
}

static void cmp_zero(void) { alu_ri(7, RAX, 0); }

static void setcc_al(int cc) {
  e8(0x0F);
  e8(0x90 + (cc & 15));
  e8(0xC0);
}

static void movzx_rax_al(void) {
  rex(1, 0, RAX);
  e8(0x0F);
  e8(0xB6);
  modrm_rr(0, RAX);
}

static void lea_slot(int reg, int off) {
  rex(1, 0, RBP);
  e8(0x8D);
  modrm_mem(reg, RBP, off);
}

static void store_reg_slot(int off, int reg, int size) {
  if (size == 1) {
    /* DIL and SIL need a bare REX prefix. Without it these encode BH and DH. */
    if (reg == RDI || reg == RSI) e8(0x40);
    else if (reg >= 8) rex(0, reg, 0);
    e8(0x88);
    modrm_mem(reg, RBP, off);
  } else if (size == 2) {
    e8(0x66);
    rex(0, reg, 0);
    e8(0x89);
    modrm_mem(reg, RBP, off);
  } else if (size == 4) {
    rex(0, reg, 0);
    e8(0x89);
    modrm_mem(reg, RBP, off);
  } else {
    rex(1, reg, 0);
    e8(0x89);
    modrm_mem(reg, RBP, off);
  }
}

static void load_indirect(int is_signed, int size) {
  mov_rr(RCX, RAX);
  if (size == 1) {
    rex(1, 0, RCX);
    e8(0x0F);
    e8(is_signed ? 0xBE : 0xB6);
    modrm_mem(0, RCX, 0);
  } else if (size == 2) {
    rex(1, 0, RCX);
    e8(0x0F);
    e8(is_signed ? 0xBF : 0xB7);
    modrm_mem(0, RCX, 0);
  } else if (size == 4) {
    if (is_signed) {
      rex(1, 0, RCX);
      e8(0x63);
      modrm_mem(0, RCX, 0);
    } else {
      rex(0, 0, RCX);
      e8(0x8B);
      modrm_mem(0, RCX, 0);
    }
  } else {
    rex(1, 0, RCX);
    e8(0x8B);
    modrm_mem(0, RCX, 0);
  }
}

static void store_indirect(int size) {
  if (size == 1) {
    e8(0x88);
    modrm_mem(0, RCX, 0);
  } else if (size == 2) {
    e8(0x66);
    e8(0x89);
    modrm_mem(0, RCX, 0);
  } else if (size == 4) {
    e8(0x89);
    modrm_mem(0, RCX, 0);
  } else {
    rex(1, 0, RCX);
    e8(0x89);
    modrm_mem(0, RCX, 0);
  }
}

static void do_add_rcx_rax(void) {
  alu_rr(0x01, RCX, RAX);
  mov_rr(RAX, RCX);
}

static void do_sub_rcx_rax(void) {
  mov_rr(RDX, RCX);
  alu_rr(0x29, RDX, RAX);
  mov_rr(RAX, RDX);
}

static void idiv_imm(int k) {
  rex(1, 0, RCX);
  e8(0xB9);
  e64((u64)k);
  rex(1, 0, RAX);
  e8(0x99);
  rex(1, 0, RCX);
  e8(0xF7);
  modrm_rr(7, RCX);
}

static void jmp_lbl(int id) {
  u64 p;
  e8(0xE9);
  p = im->code.n;
  e32(0);
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = 1;
  fixes[n_fix].seg = 0;
  fixes[n_fix].pos = p;
  fixes[n_fix].sym = 0;
  fixes[n_fix].lbl = id;
  n_fix = n_fix + 1;
}

static void jcc_lbl(int cc, int id) {
  u64 p;
  e8(0x0F);
  e8(0x80 + (cc & 15));
  p = im->code.n;
  e32(0);
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = 1;
  fixes[n_fix].seg = 0;
  fixes[n_fix].pos = p;
  fixes[n_fix].sym = 0;
  fixes[n_fix].lbl = id;
  n_fix = n_fix + 1;
}

static void call_sym(char *name) {
  u64 p;
  e8(0xE8);
  p = im->code.n;
  e32(0);
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = 0;
  fixes[n_fix].seg = 0;
  fixes[n_fix].pos = p;
  fixes[n_fix].sym = name;
  fixes[n_fix].lbl = -1;
  n_fix = n_fix + 1;
}

static void mov_abs_sym(char *name) {
  u64 p;
  rex(1, 0, RAX);
  e8(0xB8);
  p = im->code.n;
  e64(0);
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = 2;
  fixes[n_fix].seg = 0;
  fixes[n_fix].pos = p;
  fixes[n_fix].sym = name;
  fixes[n_fix].lbl = -1;
  n_fix = n_fix + 1;
}

static void mov_abs_lbl(int id) {
  u64 p;
  rex(1, 0, RAX);
  e8(0xB8);
  p = im->code.n;
  e64(0);
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = 3;
  fixes[n_fix].seg = 0;
  fixes[n_fix].pos = p;
  fixes[n_fix].sym = 0;
  fixes[n_fix].lbl = id;
  n_fix = n_fix + 1;
}

static int new_lbl(void) {
  int id;
  if (n_lbl >= MAX_LBL) diag_exit(D_LIMIT, "too many labels", EXIT_LIMIT);
  id = n_lbl;
  n_lbl = n_lbl + 1;
  lbl_def[id] = 0;
  lbl_off[id] = 0;
  lbl_sec[id] = 0;
  return id;
}

static void def_lbl(int id) {
  lbl_def[id] = 1;
  lbl_sec[id] = 0;
  lbl_off[id] = im->code.n;
}

static int add_string(char *s, int len) {
  int id = new_lbl();
  lbl_def[id] = 1;
  lbl_sec[id] = 1;
  lbl_off[id] = im->rodata.n;
  buf_bytes(&im->rodata, s, (u64)len + 1);
  return id;
}

static void add_fix(int kind, int seg, u64 pos, char *sym, int lbl) {
  if (n_fix >= MAX_FIX) diag_exit(D_LIMIT, "too many fixups", EXIT_LIMIT);
  fixes[n_fix].kind = kind;
  fixes[n_fix].seg = seg;
  fixes[n_fix].pos = pos;
  fixes[n_fix].sym = sym;
  fixes[n_fix].lbl = lbl;
  n_fix = n_fix + 1;
}

/* ---- token helpers ---- */
static void adv(void) { lex_next(&t); }

static int eat(char *s) {
  if (tok_is(&t, s)) {
    adv();
    return 1;
  }
  return 0;
}

static void need(char *s) {
  if (!eat(s)) diag_exit(D_SYNTAX, "unexpected token", EXIT_INPUT);
}

/* ---- symbols, locals, tags, typedefs, enums ---- */
static Sym *sym_find(char *n) {
  int i;
  for (i = 0; i < n_syms; i = i + 1) {
    if (str_eq(syms[i].name, n)) return &syms[i];
  }
  return 0;
}

static Sym *sym_get(char *n) {
  Sym *s = sym_find(n);
  if (s) return s;
  if (n_syms >= MAX_SYM) diag_exit(D_LIMIT, "too many symbols", EXIT_LIMIT);
  s = &syms[n_syms];
  n_syms = n_syms + 1;
  s->name = n;
  s->ty = ty_i32;
  s->is_func = 0;
  s->defined = 0;
  s->off = 0;
  return s;
}

static Loc *loc_find(char *n) {
  int i;
  for (i = n_locs - 1; i >= 0; i = i - 1) {
    if (str_eq(locs[i].name, n)) return &locs[i];
  }
  return 0;
}

static int loc_add(char *n, Type *ty) {
  int sz = (ty->size + 7) / 8 * 8;
  if (n_locs >= MAX_LOC) diag_exit(D_LIMIT, "too many locals", EXIT_LIMIT);
  if (sz < 8) sz = 8;
  frame_cur = frame_cur + sz;
  locs[n_locs].name = n;
  locs[n_locs].ty = ty;
  locs[n_locs].off = -frame_cur;
  n_locs = n_locs + 1;
  return -frame_cur;
}

static Type *dt_find(char *n) {
  int i;
  for (i = 0; i < n_typedefs; i = i + 1) {
    if (str_eq(typedefs[i].name, n)) return typedefs[i].ty;
  }
  return 0;
}

static void dt_add(char *n, Type *ty) {
  if (!n) diag_exit(D_SYNTAX, "typedef name expected", EXIT_INPUT);
  if (n_typedefs >= MAX_TD) diag_exit(D_LIMIT, "too many typedefs", EXIT_LIMIT);
  typedefs[n_typedefs].name = n;
  typedefs[n_typedefs].ty = ty;
  n_typedefs = n_typedefs + 1;
}

static int enum_find(char *n, i64 *out) {
  int i;
  for (i = 0; i < n_enums; i = i + 1) {
    if (str_eq(enums[i].name, n)) {
      *out = enums[i].val;
      return 1;
    }
  }
  return 0;
}

/* ---- type conversion helpers ---- */
static Type *usual(Type *a, Type *b) {
  int s;
  int u;
  if (a->kind == T_PTR || b->kind == T_PTR || a->kind == T_ARR || b->kind == T_ARR) {
    return ty_i64;
  }
  s = a->size > b->size ? a->size : b->size;
  if (s < 4) s = 4;
  u = a->is_unsigned || b->is_unsigned;
  if (s >= 8) return u ? ty_u64 : ty_i64;
  return u ? ty_u32 : ty_i32;
}

static void convert(Type *to, Type *from) {
  (void)from;
  if (to->kind == T_PTR || to->kind == T_ARR || to->kind == T_VOID) return;
  if (to->kind == T_STRUCT || to->kind == T_UNION) return;
  if (to->size == 1) {
    rex(1, 0, RAX);
    e8(0x0F);
    e8(to->is_unsigned ? 0xB6 : 0xBE);
    modrm_rr(0, RAX);
  } else if (to->size == 2) {
    rex(1, 0, RAX);
    e8(0x0F);
    e8(to->is_unsigned ? 0xB7 : 0xBF);
    modrm_rr(0, RAX);
  } else if (to->size == 4) {
    if (to->is_unsigned) {
      e8(0x89);
      modrm_rr(RAX, RAX);
    } else {
      rex(1, 0, RAX);
      e8(0x63);
      modrm_rr(0, RAX);
    }
  }
}

static int is_type_start(void) {
  char *s;
  if (t.kind != L_IDENT) return 0;
  s = t.text;
  if (str_eq(s, "int") || str_eq(s, "char") || str_eq(s, "short") ||
      str_eq(s, "long") || str_eq(s, "unsigned") || str_eq(s, "signed") ||
      str_eq(s, "void") || str_eq(s, "struct") || str_eq(s, "union") ||
      str_eq(s, "enum") || str_eq(s, "typedef") || str_eq(s, "static") ||
      str_eq(s, "extern") || str_eq(s, "const") || str_eq(s, "register") ||
      str_eq(s, "inline")) return 1;
  if (dt_find(s)) return 1;
  return 0;
}

/* ---- declarations ---- */
static Type *struct_spec(int kind) {
  Type *ty = 0;
  char *tg = 0;
  int i;
  if (t.kind == L_IDENT) {
    tg = t.text;
    adv();
    for (i = 0; i < n_tags; i = i + 1) {
      if (str_eq(tags[i].name, tg)) ty = tags[i].ty;
    }
    if (!ty) {
      if (n_tags >= MAX_TAG) diag_exit(D_LIMIT, "too many struct tags", EXIT_LIMIT);
      ty = ty_struct(kind, tg);
      tags[n_tags].name = tg;
      tags[n_tags].ty = ty;
      n_tags = n_tags + 1;
    }
  }
  if (tok_is(&t, "{")) {
    if (!ty) ty = ty_struct(kind, 0);
    adv();
    while (!tok_is(&t, "}")) {
      Type *base;
      if (t.kind == L_EOF) diag_exit(D_SYNTAX, "unterminated struct", EXIT_INPUT);
      saw_extern = 0;
      base = declspec();
      for (;;) {
        char *nm = 0;
        Type *mt = declarator(base, &nm);
        if (nm) ty_add_mem(ty, nm, mt);
        if (eat(",")) continue;
        break;
      }
      need(";");
    }
    adv();
    ty_layout(ty);
  }
  return ty;
}

static Type *enum_spec(void) {
  i64 val = 0;
  if (t.kind == L_IDENT) adv();
  if (eat("{")) {
    while (!tok_is(&t, "}")) {
      char *nm;
      if (t.kind != L_IDENT) diag_exit(D_SYNTAX, "enumerator expected", EXIT_INPUT);
      nm = t.text;
      adv();
      if (eat("=")) {
        if (t.kind == L_NUM || t.kind == L_CHR) {
          val = t.val;
          adv();
        } else {
          diag_exit(D_SYNTAX, "enum constant expected", EXIT_INPUT);
        }
      }
      if (n_enums >= MAX_EN) diag_exit(D_LIMIT, "too many enum constants", EXIT_LIMIT);
      enums[n_enums].name = nm;
      enums[n_enums].val = val;
      n_enums = n_enums + 1;
      val = val + 1;
      if (!eat(",")) break;
    }
    need("}");
  }
  return ty_i32;
}

static Type *declspec(void) {
  int sign = 0;
  int lng = 0;
  int shr = 0;
  int seen = 0;
  Type *base = 0;
  for (;;) {
    char *s;
    if (t.kind != L_IDENT) break;
    s = t.text;
    if (str_eq(s, "static") || str_eq(s, "const") || str_eq(s, "register") ||
        str_eq(s, "inline") || str_eq(s, "typedef")) {
      adv();
      continue;
    }
    if (str_eq(s, "extern")) {
      saw_extern = 1;
      adv();
      continue;
    }
    if (str_eq(s, "unsigned")) { sign = 2; adv(); seen = 1; continue; }
    if (str_eq(s, "signed")) { sign = 1; adv(); seen = 1; continue; }
    if (str_eq(s, "long")) { lng = 1; adv(); seen = 1; continue; }
    if (str_eq(s, "short")) { shr = 1; adv(); seen = 1; continue; }
    if (str_eq(s, "int")) { adv(); seen = 1; continue; }
    if (str_eq(s, "char")) { adv(); base = sign == 2 ? ty_u8 : ty_i8; seen = 1; continue; }
    if (str_eq(s, "void")) { adv(); base = ty_void; seen = 1; continue; }
    if (str_eq(s, "struct")) { adv(); base = struct_spec(T_STRUCT); seen = 1; continue; }
    if (str_eq(s, "union")) { adv(); base = struct_spec(T_UNION); seen = 1; continue; }
    if (str_eq(s, "enum")) { adv(); base = enum_spec(); seen = 1; continue; }
    if (!seen) {
      Type *td = dt_find(s);
      if (td) { adv(); base = td; seen = 1; continue; }
    }
    break;
  }
  if (!seen) diag_exit(D_SYNTAX, "type specifier expected", EXIT_INPUT);
  if (base) return base;
  if (shr) return sign == 2 ? ty_u16 : ty_i16;
  if (lng) return sign == 2 ? ty_u64 : ty_i64;
  return sign == 2 ? ty_u32 : ty_i32;
}

/* Parse an array bound: a number literal or an enum constant. */
static i64 array_bound(void) {
  i64 n = 0;
  if (t.kind == L_NUM) {
    n = t.val;
    adv();
    return n;
  }
  if (t.kind == L_IDENT) {
    i64 ev = 0;
    if (enum_find(t.text, &ev)) {
      adv();
      return ev;
    }
  }
  diag_exit(D_SYNTAX, "array size expected", EXIT_INPUT);
  return 0;
}

static Type *declarator(Type *base, char **name) {
  *name = 0;
  while (eat("*")) base = ty_ptr(base);
  if (t.kind == L_IDENT) {
    *name = t.text;
    adv();
  } else if (tok_is(&t, "(")) {
    diag_exit(D_UNSUP, "nested/parenthesized declarators are not supported", EXIT_INPUT);
  }
  while (tok_is(&t, "[")) {
    adv();
    if (eat("]")) {
      base = ty_arr(base, -1);
    } else {
      i64 n = array_bound();
      if (n < 0 || n > 16777216) diag_exit(D_LIMIT, "array size out of range", EXIT_LIMIT);
      need("]");
      base = ty_arr(base, (int)n);
    }
  }
  if (tok_is(&t, "(")) {
    Type *ft;
    adv();
    n_params = 0;
    if (!tok_is(&t, ")")) {
      for (;;) {
        Type *pt;
        char *pn = 0;
        saw_extern = 0;
        pt = declspec();
        while (eat("*")) pt = ty_ptr(pt);
        if (t.kind == L_IDENT) {
          pn = t.text;
          adv();
        }
        while (eat("[")) need("]");
        if (pt->kind == T_VOID && !pn) break;
        if (n_params >= 8) diag_exit(D_ABI, "more than 8 parameters are not supported", EXIT_INPUT);
        param_ty[n_params] = pt;
        param_name[n_params] = pn;
        n_params = n_params + 1;
        if (eat(",")) continue;
        break;
      }
    }
    need(")");
    ft = ty_new(T_FUN, 8, 8, 0);
    ft->base = base;
    ft->len = n_params;
    return ft;
  }
  return base;
}

/* ---- expression codegen ---- */
static void var_addr(char *nm, Type **out_ty) {
  Loc *l = loc_find(nm);
  if (l) {
    lea_slot(RAX, l->off);
    *out_ty = l->ty;
    return;
  }
  {
    Sym *s = sym_find(nm);
    if (!s) diag_exit(D_TYPE, "undeclared identifier", EXIT_INPUT);
    mov_abs_sym(nm);
    *out_ty = s->ty;
  }
}

static Member *member_find(Type *ty, char *nm) {
  int i;
  if (ty->kind != T_STRUCT && ty->kind != T_UNION) {
    diag_exit(D_TYPE, "member access on non-struct", EXIT_INPUT);
  }
  for (i = 0; i < ty->n_mem; i = i + 1) {
    if (str_eq(ty->mem[i].name, nm)) return &ty->mem[i];
  }
  diag_exit(D_TYPE, "unknown struct member", EXIT_INPUT);
  return 0;
}

static Type *chain(Type *ty, int is_addr) {
  for (;;) {
    if (tok_is(&t, "[")) {
      Type *bt;
      if (ty->kind == T_PTR) { if (is_addr) load_indirect(1, 8); }
      else if (ty->kind != T_ARR) diag_exit(D_TYPE, "subscript on non-pointer", EXIT_INPUT);
      bt = ty->base;
      if (!bt) diag_exit(D_TYPE, "subscript on void pointer", EXIT_INPUT);
      adv();
      push_rax();
      expr();
      need("]");
      if (bt->size != 1) mul_imm(bt->size);
      pop_rcx();
      alu_rr(0x01, RAX, RCX);
      ty = bt;
      continue;
    }
    if (tok_is(&t, ".")) {
      char *mn;
      Member *m;
      adv();
      if (t.kind != L_IDENT) diag_exit(D_SYNTAX, "member name expected", EXIT_INPUT);
      mn = t.text;
      adv();
      m = member_find(ty, mn);
      if (m->off != 0) alu_ri(0, RAX, m->off);
      ty = m->ty;
      continue;
    }
    if (tok_is(&t, "->")) {
      char *mn;
      Member *m;
      adv();
      if (ty->kind != T_PTR) diag_exit(D_TYPE, "-> on non-pointer", EXIT_INPUT);
      if (is_addr) load_indirect(1, 8);
      ty = ty->base;
      if (t.kind != L_IDENT) diag_exit(D_SYNTAX, "member name expected", EXIT_INPUT);
      mn = t.text;
      adv();
      m = member_find(ty, mn);
      if (m->off != 0) alu_ri(0, RAX, m->off);
      ty = m->ty;
      continue;
    }
    break;
  }
  return ty;
}

static Type *lvalue(void) {
  Type *ty;
  if (t.kind == L_IDENT) {
    char *nm = t.text;
    adv();
    if (str_eq(nm, "sizeof")) diag_exit(D_SYNTAX, "sizeof is not an lvalue", EXIT_INPUT);
    var_addr(nm, &ty);
  } else if (tok_is(&t, "*")) {
    adv();
    ty = unary();
    if (!ty || !ty->base) diag_exit(D_TYPE, "dereference of non-pointer", EXIT_INPUT);
    ty = ty->base;
  } else if (tok_is(&t, "(")) {
    adv();
    ty = lvalue();
    need(")");
  } else {
    diag_exit(D_SYNTAX, "lvalue expected", EXIT_INPUT);
    return 0;
  }
  return chain(ty, 1);
}

static Type *call_expr(char *nm) {
  int n = 0;
  int i;
  int builtin;
  adv();
  if (!tok_is(&t, ")")) {
    for (;;) {
      assign();
      push_rax();
      n = n + 1;
      if (n > 6) diag_exit(D_ABI, "more than 6 arguments are not supported", EXIT_INPUT);
      if (eat(",")) continue;
      break;
    }
  }
  need(")");
  for (i = n - 1; i >= 0; i = i - 1) {
    int r;
    if (i == 0) r = RDI;
    else if (i == 1) r = RSI;
    else if (i == 2) r = RDX;
    else if (i == 3) r = RCX;
    else if (i == 4) r = 8;
    else r = 9;
    pop_r(r);
  }
  builtin = str_eq(nm, "puppy_syscall") && n == 4;
  if (builtin) {
    mov_rr(RAX, RDI);
    mov_rr(RDI, RSI);
    mov_rr(RSI, RDX);
    mov_rr(RDX, RCX);
    e8(0x0F);
    e8(0x05);
    return ty_i64;
  }
  if (sp_odd) {
    e8(0x48);
    e8(0x83);
    e8(0xEC);
    e8(0x08);
  }
  call_sym(nm);
  if (sp_odd) {
    e8(0x48);
    e8(0x83);
    e8(0xC4);
    e8(0x08);
  }
  {
    Sym *s = sym_find(nm);
    if (s && s->ty && s->ty->kind == T_FUN && s->ty->base) return s->ty->base;
  }
  return ty_i32;
}

/* RAX contains the address. Evaluate it exactly once, including subscripts. */
static int step_size(Type *ty) {
  if (ty_is_int(ty)) return 1;
  if (ty->kind == T_PTR && ty->base && ty->base->kind != T_VOID && ty->base->size > 0)
    return ty->base->size;
  diag_exit(D_TYPE, "expected integer or complete object pointer", EXIT_INPUT);
  return 0;
}

static Type *update_value(Type *ty, int sub, int post) {
  int step = step_size(ty);
  push_rax();
  load_indirect(!ty->is_unsigned, ty->size);
  if (post) mov_rr(RDX, RAX);
  alu_ri(sub ? 5 : 0, RAX, step);
  convert(ty, ty);
  pop_rcx();
  store_indirect(ty->size);
  if (post) mov_rr(RAX, RDX);
  return ty;
}

static Type *read_value(Type *ty) {
  if (eat("++")) return update_value(ty, 0, 1);
  if (eat("--")) return update_value(ty, 1, 1);
  if (ty->kind != T_ARR && ty->kind != T_STRUCT && ty->kind != T_UNION)
    load_indirect(!ty->is_unsigned, ty->size);
  return ty;
}

static Type *postfix(void) {
  Type *ty;
  if (t.kind == L_IDENT) {
    char *nm = t.text;
    i64 ev;
    if (str_eq(nm, "sizeof")) {
      adv();
      need("(");
      if (is_type_start()) {
        saw_extern = 0;
        ty = declspec();
        while (eat("*")) ty = ty_ptr(ty);
        while (eat("[")) {
          i64 n = 0;
          if (tok_is(&t, "]")) {
            n = -1;
          } else {
            n = array_bound();
          }
          need("]");
          ty = ty_arr(ty, (int)n);
        }
        need(")");
        mov_rax_imm((u64)ty->size);
        return ty_i64;
      }
      {
        u64 save_code = im->code.n;
        int save_fix = n_fix;
        int save_lbl = n_lbl;
        Type *et;
        u64 sz;
        et = expr();
        sz = (u64)et->size;
        im->code.n = save_code;
        n_fix = save_fix;
        n_lbl = save_lbl;
        need(")");
        mov_rax_imm(sz);
        return ty_i64;
      }
    }
    adv();
    if (tok_is(&t, "(")) {
      ty = call_expr(nm);
      if (tok_is(&t, "[") || tok_is(&t, "->") || tok_is(&t, ".")) {
        ty = chain(ty, 0);
        return read_value(ty);
      }
      return ty;
    }
    if (enum_find(nm, &ev)) {
      mov_rax_imm((u64)ev);
      return ty_i32;
    }
    var_addr(nm, &ty);
    ty = chain(ty, 1);
    return read_value(ty);
  }
  if (t.kind == L_NUM) {
    i64 v = t.val;
    adv();
    mov_rax_imm((u64)v);
    if (v > 2147483647L || v < -2147483647L - 1) return ty_i64;
    return ty_i32;
  }
  if (t.kind == L_CHR) {
    i64 v = t.val;
    adv();
    mov_rax_imm((u64)v);
    return ty_i32;
  }
  if (t.kind == L_STR) {
    char *s = t.text;
    int len = t.len;
    int id;
    adv();
    id = add_string(s, len);
    mov_abs_lbl(id);
    return ty_ptr(ty_i8);
  }
  if (eat("(")) {
    ty = expr();
    need(")");
    if (tok_is(&t, "[") || tok_is(&t, "->") || tok_is(&t, ".")) {
      ty = chain(ty, 0);
      return read_value(ty);
    }
    return ty;
  }
  diag_exit(D_SYNTAX, "expression expected", EXIT_INPUT);
  return 0;
}

static Type *unary(void) {
  if (eat("-")) {
    Type *ty = unary();
    neg_rax();
    return ty;
  }
  if (eat("+")) return unary();
  if (eat("!")) {
    Type *ty = unary();
    cmp_zero();
    setcc_al(CC_E);
    movzx_rax_al();
    return ty;
  }
  if (eat("~")) {
    Type *ty = unary();
    rex(1, 0, RAX);
    e8(0xF7);
    modrm_rr(2, RAX);
    return ty;
  }
  if (eat("*")) {
    Type *ty = unary();
    Type *b = ty->base;
    if (!b) diag_exit(D_TYPE, "dereference of non-pointer", EXIT_INPUT);
    if (b->kind == T_ARR) return b;
    if (b->kind == T_STRUCT || b->kind == T_UNION) {
      diag_exit(D_UNSUP, "struct value dereference", EXIT_INPUT);
    }
    load_indirect(b->is_unsigned ? 0 : 1, b->size);
    return b;
  }
  if (eat("&")) {
    Type *ty = lvalue();
    return ty_ptr(ty);
  }
  if (eat("++")) return update_value(lvalue(), 0, 0);
  if (eat("--")) return update_value(lvalue(), 1, 0);
  if (tok_is(&t, "(")) {
    LexState st;
    st.pos = t.pos;
    st.line = t.line;
    st.col = t.col;
    adv();
    saw_extern = 0;
    if (is_type_start()) {
      Type *ty = declspec();
      while (eat("*")) ty = ty_ptr(ty);
      need(")");
      unary();
      convert(ty, ty);
      return ty;
    }
    lex_restore(&st);
    lex_next(&t);
  }
  return postfix();
}

static Type *mul_level(void) {
  Type *lt = unary();
  for (;;) {
    int op = 0;
    if (tok_is(&t, "*")) { op = 1; adv(); }
    else if (tok_is(&t, "/")) { op = 2; adv(); }
    else if (tok_is(&t, "%")) { op = 3; adv(); }
    else break;
    push_rax();
    {
      Type *rt = unary();
      Type *res = usual(lt, rt);
      pop_rcx();
      if (op == 1) {
        imul_rr(RAX, RCX);
      } else {
        mov_rr(RDX, RCX);
        mov_rr(RCX, RAX);
        mov_rr(RAX, RDX);
        if (res->is_unsigned) {
          e8(0x31);
          e8(0xD2);
        } else {
          rex(1, 0, 0);
          e8(0x99);
        }
        rex(1, 0, RCX);
        e8(0xF7);
        modrm_rr(res->is_unsigned ? 6 : 7, RCX);
        if (op == 3) mov_rr(RAX, RDX);
      }
      lt = res;
      convert(lt, lt);
    }
  }
  return lt;
}

static Type *add_level(void) {
  Type *lt = mul_level();
  for (;;) {
    int is_sub;
    if (tok_is(&t, "+")) { is_sub = 0; adv(); }
    else if (tok_is(&t, "-")) { is_sub = 1; adv(); }
    else break;
    push_rax();
    {
      Type *rt = mul_level();
      pop_rcx();
      if (lt->kind == T_PTR || lt->kind == T_ARR) {
        int esz = 1;
        if (lt->base) esz = lt->base->size;
        if (is_sub && (rt->kind == T_PTR || rt->kind == T_ARR)) {
          do_sub_rcx_rax();
          if (esz > 1) idiv_imm(esz);
          lt = ty_i64;
        } else {
          if (esz > 1) mul_imm(esz);
          if (is_sub) do_sub_rcx_rax();
          else do_add_rcx_rax();
        }
      } else if (rt->kind == T_PTR || rt->kind == T_ARR) {
        int esz = 1;
        if (rt->base) esz = rt->base->size;
        if (esz > 1) mul_imm(esz);
        do_add_rcx_rax();
        lt = rt;
      } else {
        if (is_sub) do_sub_rcx_rax();
        else do_add_rcx_rax();
        lt = usual(lt, rt);
        convert(lt, lt);
      }
    }
  }
  return lt;
}

static Type *shift_level(void) {
  Type *lt = add_level();
  for (;;) {
    int left;
    if (tok_is(&t, "<<")) { left = 1; adv(); }
    else if (tok_is(&t, ">>")) { left = 0; adv(); }
    else break;
    push_rax();
    {
      Type *rt = add_level();
      Type *res = usual(lt, rt);
      pop_rcx();
      mov_rr(RDX, RCX);
      mov_rr(RCX, RAX);
      mov_rr(RAX, RDX);
      rex(1, 0, RAX);
      e8(0xD3);
      if (left) modrm_rr(4, RAX);
      else modrm_rr(res->is_unsigned ? 5 : 7, RAX);
      lt = res;
    }
  }
  return lt;
}

static Type *rel_level(void) {
  Type *lt = shift_level();
  for (;;) {
    int kind = 0;
    if (tok_is(&t, "<")) { kind = 1; adv(); }
    else if (tok_is(&t, ">")) { kind = 2; adv(); }
    else if (tok_is(&t, "<=")) { kind = 3; adv(); }
    else if (tok_is(&t, ">=")) { kind = 4; adv(); }
    else break;
    push_rax();
    {
      Type *rt = shift_level();
      int uns = usual(lt, rt)->is_unsigned;
      int cc;
      pop_rcx();
      alu_rr(0x39, RCX, RAX);
      if (kind == 1) cc = uns ? CC_B : CC_L;
      else if (kind == 2) cc = uns ? CC_A : CC_G;
      else if (kind == 3) cc = uns ? CC_BE : CC_LE;
      else cc = uns ? CC_AE : CC_GE;
      setcc_al(cc);
      movzx_rax_al();
      lt = ty_i32;
    }
  }
  return lt;
}

static Type *eq_level(void) {
  Type *lt = rel_level();
  for (;;) {
    int neq;
    if (tok_is(&t, "==")) { neq = 0; adv(); }
    else if (tok_is(&t, "!=")) { neq = 1; adv(); }
    else break;
    push_rax();
    {
      rel_level();
      pop_rcx();
      alu_rr(0x39, RCX, RAX);
      setcc_al(neq ? CC_NE : CC_E);
      movzx_rax_al();
      lt = ty_i32;
    }
  }
  return lt;
}

static Type *band_level(void) {
  Type *lt = eq_level();
  for (;;) {
    if (!tok_is(&t, "&")) break;
    adv();
    push_rax();
    {
      Type *rt = eq_level();
      pop_rcx();
      alu_rr(0x21, RCX, RAX);
      mov_rr(RAX, RCX);
      lt = usual(lt, rt);
      convert(lt, lt);
    }
  }
  return lt;
}

static Type *bxor_level(void) {
  Type *lt = band_level();
  for (;;) {
    if (!tok_is(&t, "^")) break;
    adv();
    push_rax();
    {
      Type *rt = band_level();
      pop_rcx();
      alu_rr(0x31, RCX, RAX);
      mov_rr(RAX, RCX);
      lt = usual(lt, rt);
      convert(lt, lt);
    }
  }
  return lt;
}

static Type *bor_level(void) {
  Type *lt = bxor_level();
  for (;;) {
    if (!tok_is(&t, "|")) break;
    adv();
    push_rax();
    {
      Type *rt = bxor_level();
      pop_rcx();
      alu_rr(0x09, RCX, RAX);
      mov_rr(RAX, RCX);
      lt = usual(lt, rt);
      convert(lt, lt);
    }
  }
  return lt;
}

static Type *land_level(void) {
  Type *lt = bor_level();
  while (tok_is(&t, "&&")) {
    int lfalse = new_lbl();
    int lend = new_lbl();
    adv();
    cmp_zero();
    jcc_lbl(CC_E, lfalse);
    bor_level();
    cmp_zero();
    jcc_lbl(CC_E, lfalse);
    mov_rax_imm(1);
    jmp_lbl(lend);
    def_lbl(lfalse);
    mov_rax_imm(0);
    def_lbl(lend);
    lt = ty_i32;
  }
  return lt;
}

static Type *lor_level(void) {
  Type *lt = land_level();
  while (tok_is(&t, "||")) {
    int ltrue = new_lbl();
    int lend = new_lbl();
    adv();
    cmp_zero();
    jcc_lbl(CC_NE, ltrue);
    land_level();
    cmp_zero();
    jcc_lbl(CC_NE, ltrue);
    mov_rax_imm(0);
    jmp_lbl(lend);
    def_lbl(ltrue);
    mov_rax_imm(1);
    def_lbl(lend);
    lt = ty_i32;
  }
  return lt;
}

static Type *conditional(void) {
  Type *c = lor_level();
  if (eat("?")) {
    int lelse = new_lbl();
    int lend = new_lbl();
    Type *a;
    Type *b;
    cmp_zero();
    jcc_lbl(CC_E, lelse);
    a = assign();
    jmp_lbl(lend);
    need(":");
    def_lbl(lelse);
    b = conditional();
    def_lbl(lend);
    return usual(a, b);
  }
  return c;
}

/* Compound updates preserve the address and original operand across RHS calls. */
static Type *compound(Type *ty, int op) {
  Type *rt;
  int step = step_size(ty);
  if (ty->kind == T_PTR && op != '+' && op != '-')
    diag_exit(D_TYPE, "invalid pointer update", EXIT_INPUT);
  adv();
  push_rax();
  load_indirect(!ty->is_unsigned, ty->size);
  push_rax();
  rt = assign();
  if (!ty_is_int(rt)) diag_exit(D_TYPE, "integer operand expected", EXIT_INPUT);
  pop_rcx();
  if (step > 1) mul_imm(step);
  if (op == '+') do_add_rcx_rax();
  else if (op == '-') do_sub_rcx_rax();
  else if (op == '*') imul_rr(RAX, RCX);
  else if (op == '&') alu_rr(0x21, RAX, RCX);
  else if (op == '|') alu_rr(0x09, RAX, RCX);
  else if (op == '^') alu_rr(0x31, RAX, RCX);
  else {
    int uns = ty->is_unsigned && ty->size >= 4;
    mov_rr(RDX, RCX);
    mov_rr(RCX, RAX);
    mov_rr(RAX, RDX);
    if (op == '<' || op == '>') {
      rex(1, 0, RAX);
      e8(0xD3);
      if (op == '<') modrm_rr(4, RAX);
      else modrm_rr(uns ? 5 : 7, RAX);
    } else {
      int width = ty->size > rt->size ? ty->size : rt->size;
      uns = (ty->size == width && ty->is_unsigned) || (rt->size == width && rt->is_unsigned);
      if (width < 4) uns = 0;
      if (uns) {
        if (width == 4) {
          e8(0x89); modrm_rr(RAX, RAX);
          e8(0x89); modrm_rr(RCX, RCX);
        }
        e8(0x31); e8(0xD2);
      } else {
        rex(1, 0, 0); e8(0x99);
      }
      rex(1, 0, RCX); e8(0xF7); modrm_rr(uns ? 6 : 7, RCX);
      if (op == '%') mov_rr(RAX, RDX);
    }
  }
  convert(ty, ty);
  pop_rcx();
  store_indirect(ty->size);
  return ty;
}

static Type *assign(void) {
  int probe = 0;
  if (t.kind == L_IDENT) {
    i64 ev0 = 0;
    if (!str_eq(t.text, "sizeof") && !enum_find(t.text, &ev0)) {
      Sym *sf = sym_find(t.text);
      if (loc_find(t.text) || (sf && !sf->is_func)) probe = 1;
    }
  } else if (tok_is(&t, "*")) {
    probe = 1;
  }
  if (probe) {
    u64 code = im->code.n;
    u64 ro = im->rodata.n;
    int fix = n_fix;
    int lbl = n_lbl;
    int odd = sp_odd;
    LexState st;
    Type *ty;
    st.pos = t.pos;
    st.line = t.line;
    st.col = t.col;
    ty = lvalue();
    if (tok_is(&t, "+=") || tok_is(&t, "-=") || tok_is(&t, "*=") ||
        tok_is(&t, "/=") || tok_is(&t, "%=") || tok_is(&t, "&=") ||
        tok_is(&t, "|=") || tok_is(&t, "^=") || tok_is(&t, "<<=") || tok_is(&t, ">>="))
      return compound(ty, t.text[0]);
    if (tok_is(&t, "=")) {
      Type *rt;
      adv();
      if (ty->kind == T_ARR) diag_exit(D_UNSUP, "array assignment is not supported", EXIT_INPUT);
      if (ty->kind == T_STRUCT || ty->kind == T_UNION) {
        push_rax();
        rt = assign();
        (void)rt;
        mov_rr(RSI, RAX);
        pop_r(RDI);
        rex(1, 0, RCX);
        e8(0xB9);
        e64((u64)ty->size);
        e8(0xF3);
        e8(0xA4);
        mov_rr(RAX, RDI);
        return ty;
      }
      push_rax();
      rt = assign();
      convert(ty, rt);
      pop_rcx();
      store_indirect(ty->size);
      return ty;
    }
    /* Discard speculative code too: a[i++] must not increment twice. */
    im->code.n = code;
    im->rodata.n = ro;
    n_fix = fix;
    n_lbl = lbl;
    sp_odd = odd;
    lex_restore(&st);
    lex_next(&t);
  }
  return conditional();
}

static Type *expr(void) { return assign(); }

/* ---- statements ---- */
static void epilogue(void) {
  mov_rr(RSP, RBP);
  e8(0x5D);
  e8(0xC3);
}

static void local_decl(void) {
  Type *base;
  saw_extern = 0;
  base = declspec();
  for (;;) {
    char *nm = 0;
    Type *ty = declarator(base, &nm);
    if (ty->kind == T_FUN) {
      if (nm) {
        Sym *s = sym_get(nm);
        s->is_func = 1;
        s->ty = ty;
      }
    } else if (nm) {
      int off;
      if (ty->kind == T_VOID) diag_exit(D_TYPE, "void variable", EXIT_INPUT);
      off = loc_add(nm, ty);
      if (eat("=")) {
        Type *it;
        if (ty->kind == T_ARR || ty->kind == T_STRUCT || ty->kind == T_UNION) {
          diag_exit(D_UNSUP, "aggregate initializer is not supported", EXIT_INPUT);
        }
        it = expr();
        convert(ty, it);
        store_reg_slot(off, RAX, ty->size);
      }
    }
    if (eat(",")) continue;
    break;
  }
  need(";");
}

static void block_parse(void) {
  int save = n_locs;
  while (!tok_is(&t, "}")) {
    if (t.kind == L_EOF) diag_exit(D_SYNTAX, "unterminated block", EXIT_INPUT);
    stmt();
  }
  adv();
  n_locs = save;
}

/* Function-local labels and nested switch ranges. Cases are emitted in
 * source order; the dispatch chain at the end runs only on entry. */
static char *jump_names[256];
static int jump_ids[256];
static int n_jump;
static int n_case;
static int n_switch;
static int case_start[32];
static int default_id[32];
static Type *switch_type[32];
static i64 case_value[1024];
static int case_id[1024];

static int label_for(char *name) {
  int i;
  for (i = 0; i < n_jump; i = i + 1) {
    if (str_eq(jump_names[i], name)) return jump_ids[i];
  }
  if (n_jump == 256) diag_exit(D_LIMIT, "too many named labels", EXIT_LIMIT);
  jump_names[n_jump] = name;
  jump_ids[n_jump] = new_lbl();
  n_jump = n_jump + 1;
  return jump_ids[n_jump - 1];
}

static void switch_body(void) {
  int dispatch = new_lbl();
  int end = new_lbl();
  int first = n_case;
  int i;
  int k = n_switch;
  Type *ty;
  if (n_loop >= 32 || k >= 32) diag_exit(D_LIMIT, "switch nesting", EXIT_LIMIT);
  need("(");
  ty = expr();
  need(")");
  if (!ty_is_int(ty)) diag_exit(D_TYPE, "integer switch expected", EXIT_INPUT);
  switch_type[k] = ty;
  default_id[k] = -1;
  case_start[k] = first;
  n_switch = k + 1;
  break_lbl[n_loop] = end;
  cont_lbl[n_loop] = -1;
  n_loop = n_loop + 1;
  jmp_lbl(dispatch);
  stmt();
  jmp_lbl(end);
  def_lbl(dispatch);
  mov_rr(RCX, RAX);
  for (i = first; i < n_case; i = i + 1) {
    mov_rax_imm((u64)case_value[i]);
    alu_rr(0x39, RCX, RAX);
    jcc_lbl(CC_E, case_id[i]);
  }
  if (default_id[k] >= 0) jmp_lbl(default_id[k]);
  def_lbl(end);
  n_loop = n_loop - 1;
  n_switch = k;
  n_case = first;
}

static void case_label(void) {
  int k = n_switch - 1;
  int id = new_lbl();
  if (k < 0) diag_exit(D_SYNTAX, "case outside switch", EXIT_INPUT);
  if (eat("default")) {
    if (default_id[k] >= 0) diag_exit(D_SYNTAX, "duplicate default", EXIT_INPUT);
    default_id[k] = id;
  } else {
    i64 v = 0;
    int neg;
    int i;
    Type *ty = switch_type[k];
    need("case");
    neg = eat("-");
    if (t.kind == L_NUM || t.kind == L_CHR) v = t.val;
    else if (t.kind != L_IDENT || !enum_find(t.text, &v))
      diag_exit(D_UNSUP, "expected literal or enum case", EXIT_INPUT);
    adv();
    if (neg) v = -v;
    if (ty->size <= 4) {
      if (ty->size == 4 && ty->is_unsigned) v = (u32)v;
      else v = (i32)v;
    }
    for (i = case_start[k]; i < n_case; i = i + 1) {
      if (case_value[i] == v) diag_exit(D_SYNTAX, "duplicate case", EXIT_INPUT);
    }
    if (n_case >= 1024) diag_exit(D_LIMIT, "too many cases", EXIT_LIMIT);
    case_value[n_case] = v;
    case_id[n_case] = id;
    n_case = n_case + 1;
  }
  need(":");
  def_lbl(id);
  stmt();
}

static void stmt(void) {
  if (eat("switch")) { switch_body(); return; }
  if (tok_is(&t, "case") || tok_is(&t, "default")) { case_label(); return; }
  if (eat("goto")) {
    if (t.kind != L_IDENT) diag_exit(D_SYNTAX, "label expected", EXIT_INPUT);
    jmp_lbl(label_for(t.text));
    adv();
    need(";");
    return;
  }
  if (eat("do")) {
    int body = new_lbl();
    int cond = new_lbl();
    int end = new_lbl();
    if (n_loop >= 32) diag_exit(D_LIMIT, "loop nesting", EXIT_LIMIT);
    break_lbl[n_loop] = end;
    cont_lbl[n_loop] = cond;
    n_loop = n_loop + 1;
    def_lbl(body);
    stmt();
    def_lbl(cond);
    need("while");
    need("(");
    expr();
    need(")");
    need(";");
    cmp_zero();
    jcc_lbl(CC_NE, body);
    def_lbl(end);
    n_loop = n_loop - 1;
    return;
  }
  if (eat("{")) {
    block_parse();
    return;
  }
  if (eat(";")) return;
  if (tok_is(&t, "return")) {
    adv();
    if (eat(";")) {
      mov_rax_imm(0);
    } else {
      expr();
      need(";");
    }
    epilogue();
    return;
  }
  if (tok_is(&t, "if")) {
    int lelse = new_lbl();
    adv();
    need("(");
    expr();
    need(")");
    cmp_zero();
    jcc_lbl(CC_E, lelse);
    stmt();
    if (tok_is(&t, "else")) {
      int lend = new_lbl();
      adv();
      jmp_lbl(lend);
      def_lbl(lelse);
      stmt();
      def_lbl(lend);
    } else {
      def_lbl(lelse);
    }
    return;
  }
  if (tok_is(&t, "while")) {
    int lcond = new_lbl();
    int lend = new_lbl();
    adv();
    def_lbl(lcond);
    need("(");
    expr();
    need(")");
    cmp_zero();
    jcc_lbl(CC_E, lend);
    if (n_loop >= 32) diag_exit(D_LIMIT, "loop nesting too deep", EXIT_LIMIT);
    break_lbl[n_loop] = lend;
    cont_lbl[n_loop] = lcond;
    n_loop = n_loop + 1;
    stmt();
    n_loop = n_loop - 1;
    jmp_lbl(lcond);
    def_lbl(lend);
    return;
  }
  if (tok_is(&t, "for")) {
    int lcond;
    int saved_locs = n_locs;
    int lstep;
    int lbody;
    int lend;
    adv();
    need("(");
    if (!tok_is(&t, ";")) {
      if (is_type_start()) local_decl();
      else {
        expr();
        need(";");
      }
    } else {
      adv();
    }
    lcond = new_lbl();
    lstep = new_lbl();
    lbody = new_lbl();
    lend = new_lbl();
    def_lbl(lcond);
    if (!tok_is(&t, ";")) {
      expr();
      cmp_zero();
      jcc_lbl(CC_E, lend);
    }
    need(";");
    jmp_lbl(lbody);
    def_lbl(lstep);
    if (!tok_is(&t, ")")) {
      expr();
    }
    need(")");
    jmp_lbl(lcond);
    def_lbl(lbody);
    if (n_loop >= 32) diag_exit(D_LIMIT, "loop nesting too deep", EXIT_LIMIT);
    break_lbl[n_loop] = lend;
    cont_lbl[n_loop] = lstep;
    n_loop = n_loop + 1;
    stmt();
    n_loop = n_loop - 1;
    jmp_lbl(lstep);
    def_lbl(lend);
    n_locs = saved_locs;
    return;
  }
  if (tok_is(&t, "break")) {
    adv();
    need(";");
    if (n_loop == 0) diag_exit(D_SYNTAX, "break outside loop", EXIT_INPUT);
    jmp_lbl(break_lbl[n_loop - 1]);
    return;
  }
  if (tok_is(&t, "continue")) {
    adv();
    need(";");
    {
      int i = n_loop - 1;
      while (i >= 0 && cont_lbl[i] < 0) i = i - 1;
      if (i < 0) diag_exit(D_SYNTAX, "continue outside loop", EXIT_INPUT);
      jmp_lbl(cont_lbl[i]);
    }
    return;
  }
  if (t.kind == L_IDENT) {
    LexState saved;
    char *name = t.text;
    saved.pos = t.pos;
    saved.line = t.line;
    saved.col = t.col;
    adv();
    if (eat(":")) {
      int id = label_for(name);
      if (lbl_def[id]) diag_exit(D_SYNTAX, "duplicate label", EXIT_INPUT);
      def_lbl(id);
      stmt();
      return;
    }
    lex_restore(&saved);
    lex_next(&t);
  }
  if (is_type_start()) {
    local_decl();
    return;
  }
  expr();
  need(";");
}

/* ---- functions and globals ---- */
static void func_def(Sym *s, Type *fty) {
  int i;
  s->defined = 1;
  s->is_func = 1;
  s->ty = fty;
  s->off = im->code.n;
  e8(0x55);
  mov_rr(RBP, RSP);
  rex(1, 0, RSP);
  e8(0x81);
  modrm_rr(5, RSP);
  sub_rsp_at = im->code.n;
  e32(0);
  n_locs = 0;
  frame_cur = 0;
  sp_odd = 0;
  n_loop = 0;
  n_switch = 0;
  n_case = 0;
  n_jump = 0;
  for (i = 0; i < n_params; i = i + 1) {
    int off;
    int r;
    if (!param_name[i]) continue;
    off = loc_add(param_name[i], param_ty[i]);
    if (i == 0) r = RDI;
    else if (i == 1) r = RSI;
    else if (i == 2) r = RDX;
    else if (i == 3) r = RCX;
    else if (i == 4) r = 8;
    else r = 9;
    store_reg_slot(off, r, param_ty[i]->size);
  }
  need("{");
  for (;;) {
    if (tok_is(&t, "}")) {
      adv();
      break;
    }
    if (t.kind == L_EOF) diag_exit(D_SYNTAX, "unterminated function", EXIT_INPUT);
    stmt();
  }
  for (i = 0; i < n_jump; i = i + 1) {
    if (!lbl_def[jump_ids[i]]) diag_exit(D_SYNTAX, "undefined label", EXIT_INPUT);
  }
  epilogue();
  {
    u64 fsz = ((u64)frame_cur + 15) & ~15UL;
    buf_patch32(&im->code, sub_rsp_at, (u32)fsz);
  }
}

static void data_ensure(u64 upto) {
  while (im->data.n < upto) buf_u8(&im->data, 0);
}

static void data_put(u64 off, int size, u64 v) {
  int i;
  for (i = 0; i < size && i < 8; i = i + 1) {
    im->data.p[off + (u64)i] = (u8)((v >> (i * 8)) & 0xFF);
  }
}

static void global_init(Sym *s, Type *ty) {
  data_ensure(s->off + (u64)ty->size);
  if (t.kind == L_STR) {
    int id = add_string(t.text, t.len);
    adv();
    if (ty->kind == T_PTR) {
      add_fix(4, 1, s->off, 0, id);
    } else {
      diag_exit(D_UNSUP, "array string initializer is not supported", EXIT_INPUT);
    }
    return;
  }
  if (t.kind == L_NUM || t.kind == L_CHR || tok_is(&t, "-")) {
    i64 v;
    int neg = 0;
    if (eat("-")) neg = 1;
    if (t.kind == L_NUM || t.kind == L_CHR) {
      v = t.val;
      adv();
    } else {
      diag_exit(D_SYNTAX, "constant initializer expected", EXIT_INPUT);
      v = 0;
    }
    if (neg) v = -v;
    data_put(s->off, ty->size, (u64)v);
    return;
  }
  diag_exit(D_UNSUP, "unsupported global initializer", EXIT_INPUT);
}

static void global_var(Type *base, char *nm, Type *ty) {
  for (;;) {
    Sym *s;
    int ext;
    if (!nm) diag_exit(D_SYNTAX, "identifier expected", EXIT_INPUT);
    s = sym_get(nm);
    s->ty = ty;
    ext = saw_extern && !tok_is(&t, "=");
    if (!ext) {
      int al = ty->align < 1 ? 1 : ty->align;
      data_size = (data_size + (u64)al - 1) / (u64)al * (u64)al;
      s->off = data_size;
      data_size = data_size + (u64)ty->size;
      s->defined = 1;
      if (eat("=")) global_init(s, ty);
    }
    if (eat(",")) {
      char *n2 = 0;
      ty = declarator(base, &n2);
      nm = n2;
      continue;
    }
    break;
  }
  need(";");
}

/* ---- driver ---- */
void compile_unit(const char *path, const char *src, i64 len, Image *img) {
  im = img;
  n_syms = 0;
  n_locs = 0;
  n_fix = 0;
  n_lbl = 0;
  n_tags = 0;
  n_typedefs = 0;
  n_enums = 0;
  n_loop = 0;
  sp_odd = 0;
  frame_cur = 0;
  saw_extern = 0;
  data_size = 0;
  im->code.n = 0;
  im->rodata.n = 0;
  im->data.n = 0;
  im->data_size = 0;
  im->entry = 0;
  lex_begin(path, src, len);
  adv();
  /* entry stub: main(argc = [rsp], argv = rsp + 8); exit(main()) */
  e8(0x48);
  e8(0x8B);
  e8(0x3C);
  e8(0x24);
  e8(0x48);
  e8(0x8D);
  e8(0x74);
  e8(0x24);
  e8(0x08);
  call_sym("main");
  e8(0x89);
  e8(0xC7);
  e8(0xB8);
  e32(60);
  e8(0x0F);
  e8(0x05);
  while (t.kind != L_EOF) {
    if (eat(";")) continue;
    if (t.kind == L_IDENT && str_eq(t.text, "typedef")) {
      Type *base;
      adv();
      saw_extern = 0;
      base = declspec();
      for (;;) {
        char *nm = 0;
        Type *ty = declarator(base, &nm);
        if (nm) dt_add(nm, ty);
        if (eat(",")) continue;
        break;
      }
      need(";");
      continue;
    }
    {
      Type *base;
      char *nm = 0;
      Type *ty;
      saw_extern = 0;
      base = declspec();
      ty = declarator(base, &nm);
      if (ty->kind == T_FUN) {
        Sym *s = sym_find(nm);
        if (!s) s = sym_get(nm);
        s->is_func = 1;
        s->ty = ty;
        if (tok_is(&t, "{")) func_def(s, ty);
        else need(";");
      } else if (!nm) {
        need(";");
      } else {
        global_var(base, nm, ty);
      }
    }
  }
  im->data_size = data_size;
}

void compile_finish(Image *img) {
  u64 ro_off;
  u64 data_off;
  u64 code_v;
  u64 ro_v;
  u64 data_v;
  int i;
  elf_layout(img, &ro_off, &data_off);
  code_v = (u64)ELF_BASE + (u64)ELF_CODE_OFF;
  ro_v = (u64)ELF_BASE + ro_off;
  data_v = (u64)ELF_BASE + data_off;
  for (i = 0; i < n_fix; i = i + 1) {
    Fix *f = &fixes[i];
    u64 target = 0;
    if (f->lbl >= 0) {
      if (!lbl_def[f->lbl]) diag_exit(D_RELOC, "undefined local label", EXIT_INPUT);
      if (lbl_sec[f->lbl] == 0) target = code_v + lbl_off[f->lbl];
      else if (lbl_sec[f->lbl] == 1) target = ro_v + lbl_off[f->lbl];
      else target = data_v + lbl_off[f->lbl];
    } else {
      Sym *s = sym_find(f->sym);
      if (!s || !s->defined) diag_exit(D_RELOC, f->sym, EXIT_INPUT);
      if (s->is_func) target = code_v + s->off;
      else target = data_v + s->off;
    }
    if (f->kind == 0 || f->kind == 1) {
      buf_patch32(&img->code, f->pos, (u32)(target - (code_v + f->pos + 4)));
    } else if (f->kind == 2 || f->kind == 3) {
      buf_patch64(&img->code, f->pos, target);
    } else if (f->kind == 4) {
      buf_patch64(&img->data, f->pos, target);
    }
  }
  img->entry = 0;
}
