/* puppy/core/type.c — target type table and layout.
 *
 * Apache-2.0 (Niron-Puppy). LP64 Linux target.
 */
#include "puppy.h"

Type *ty_void, *ty_i8, *ty_u8, *ty_i16, *ty_u16, *ty_i32, *ty_u32, *ty_i64,
    *ty_u64, *ty_char;

void ty_init(void) {
  ty_void = ty_new(T_VOID, 1, 1, 0);
  ty_i8 = ty_new(T_I8, 1, 1, 0);
  ty_u8 = ty_new(T_U8, 1, 1, 1);
  ty_i16 = ty_new(T_I16, 2, 2, 0);
  ty_u16 = ty_new(T_U16, 2, 2, 1);
  ty_i32 = ty_new(T_I32, 4, 4, 0);
  ty_u32 = ty_new(T_U32, 4, 4, 1);
  ty_i64 = ty_new(T_I64, 8, 8, 0);
  ty_u64 = ty_new(T_U64, 8, 8, 1);
  ty_char = ty_i8;
}

Type *ty_new(int kind, int size, int align, int is_unsigned) {
  Type *t = (Type *)ar_alloc(AR_TYPE, sizeof(Type));
  t->kind = kind;
  t->size = size;
  t->align = align;
  t->is_unsigned = is_unsigned;
  t->complete = 1;
  t->len = -1;
  t->n_mem = 0;
  t->cap_mem = 0;
  t->base = 0;
  t->mem = 0;
  t->tag = 0;
  return t;
}

Type *ty_ptr(Type *base) {
  Type *t = ty_new(T_PTR, 8, 8, 1);
  t->base = base;
  return t;
}

Type *ty_arr(Type *base, int len) {
  Type *t = ty_new(T_ARR, len < 0 ? 0 : len * base->size, base->align, 0);
  t->base = base;
  t->len = len;
  return t;
}

Type *ty_struct(int kind, char *tag) {
  Type *t = ty_new(kind, 0, 1, 0);
  t->complete = 0;
  t->tag = tag;
  return t;
}

void ty_add_mem(Type *t, char *name, Type *mt) {
  Member *nm;
  int i;
  if (t->n_mem == t->cap_mem) {
    int nc = t->cap_mem ? t->cap_mem * 2 : 8;
    nm = (Member *)ar_alloc(AR_TYPE, (u64)nc * (u64)sizeof(Member));
    for (i = 0; i < t->n_mem; i = i + 1) nm[i] = t->mem[i];
    t->mem = nm;
    t->cap_mem = nc;
  }
  t->mem[t->n_mem].name = name;
  t->mem[t->n_mem].ty = mt;
  t->mem[t->n_mem].off = 0;
  t->n_mem = t->n_mem + 1;
}

void ty_layout(Type *t) {
  int off = 0;
  int align = 1;
  int i;
  for (i = 0; i < t->n_mem; i = i + 1) {
    Member *m = &t->mem[i];
    int a = m->ty->align;
    if (a < 1) a = 1;
    if (t->kind == T_UNION) {
      m->off = 0;
      if (m->ty->size > off) off = m->ty->size;
    } else {
      off = (off + a - 1) / a * a;
      m->off = off;
      off = off + m->ty->size;
    }
    if (a > align) align = a;
  }
  if (align < 1) align = 1;
  t->align = align;
  t->size = (off + align - 1) / align * align;
  if (t->size == 0) t->size = 1;
  t->complete = 1;
}

int ty_is_int(const Type *t) {
  return (t->kind >= T_I8 && t->kind <= T_U64) || t->kind == T_ENUM;
}

int ty_is_ptr(const Type *t) { return t->kind == T_PTR || t->kind == T_ARR; }

int ty_is_scalar(const Type *t) { return ty_is_int(t) || t->kind == T_PTR; }
