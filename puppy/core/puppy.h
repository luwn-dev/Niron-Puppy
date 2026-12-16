/* puppy/core/puppy.h — shared declarations for the Puppy Core compiler.
 *
 * Apache-2.0 (Niron-Puppy). Freestanding C subset compiler: no libc, no host
 * headers. The only external surface is the `puppy_syscall` builtin, lowered
 * by the code generator to the target `syscall` instruction.
 *
 * Single translation unit profile: this header has no include guards because
 * the bootstrap profile concatenates all core sources into one file.
 */

typedef unsigned char  u8;
typedef signed char    i8;
typedef unsigned short u16;
typedef short          i16;
typedef unsigned int   u32;
typedef int            i32;
typedef unsigned long  u64;
typedef long           i64;
typedef u64            usize;
typedef i64            isize;

/* ---- process exit codes (fixed contract) ---- */
#define EXIT_OK    0
#define EXIT_IO    1
#define EXIT_INPUT 2
#define EXIT_LIMIT 3

/* ---- stable diagnostic codes ---- */
#define D_SYNTAX 1
#define D_TYPE   2
#define D_MACRO  3
#define D_VLA    4
#define D_UNSUP  5
#define D_ABI    6
#define D_RELOC  7
#define D_LIMIT  8
#define D_IO     9

/* ---- ELF layout constants (static, non-PIE seed profile) ---- */
#define ELF_BASE     0x400000UL
#define ELF_CODE_OFF 0x100UL

/* ---- byte buffer ---- */
typedef struct {
  u8 *p;
  u64 n;
  u64 cap;
} Buf;

void buf_u8(Buf *b, int v);
void buf_u32(Buf *b, u32 v);
void buf_u64(Buf *b, u64 v);
void buf_bytes(Buf *b, const void *p, u64 n);
void buf_pad(Buf *b, u64 align);
u64  buf_place_u32(Buf *b);
u64  buf_place_u64(Buf *b);
void buf_patch32(Buf *b, u64 pos, u32 v);
void buf_patch64(Buf *b, u64 pos, u64 v);

/* ---- runtime helpers (runtime/mini.c) ---- */
void *mem_set(void *p, int v, u64 n);
void *mem_copy(void *d, const void *s, u64 n);
i64   str_len(const char *s);
int   str_eq(const char *a, const char *b);
int   str_eq_n(const char *a, const char *b, i64 n);

/* ---- linux syscall surface (runtime/sys_linux_x86_64.S) ---- */
i64  puppy_syscall(i64 n, i64 a, i64 b, i64 c);
i64  sys_write(i64 fd, const void *buf, i64 n);
i64  sys_read(i64 fd, void *buf, i64 n);
i64  sys_open(const char *path, i64 flags, i64 mode);
i64  sys_close(i64 fd);
void sys_exit(i64 code);

/* ---- bounded arenas ---- */
enum {
  AR_INPUT = 0, AR_TOK, AR_SYM, AR_TYPE, AR_STR, AR_MACRO, AR_REL, AR_OUT, AR_N
};
void  arena_bind(int id, u8 *base, u64 cap);
void *ar_alloc(int id, u64 n);
u64   ar_used(int id);

/* ---- diagnostics ---- */
void set_loc(const char *file, int line, int col);
void diag(int code, const char *msg);
void diag_exit(int code, const char *msg, int exit_code);

/* ---- lexer ---- */
enum { L_EOF = 0, L_IDENT, L_NUM, L_STR, L_CHR, L_PUNCT };

typedef struct {
  int kind;
  char *text;
  int len;
  i64 val;
  int line;
  int col;
  i64 pos;
} Token;

typedef struct {
  i64 pos;
  int line;
  int col;
} LexState;

void lex_begin(const char *file, const char *src, i64 len);
int  lex_next(Token *t);
void lex_restore(LexState *s);
int  tok_is(const Token *t, const char *s);

/* ---- types ---- */
enum {
  T_VOID = 0, T_I8, T_U8, T_I16, T_U16, T_I32, T_U32, T_I64, T_U64,
  T_PTR, T_ARR, T_FUN, T_STRUCT, T_UNION, T_ENUM
};

typedef struct Type Type;
typedef struct Member Member;

struct Member {
  char *name;
  Type *ty;
  int off;
};

struct Type {
  int kind;
  int size;
  int align;
  int is_unsigned;
  int complete;
  int len;
  int n_mem;
  int cap_mem;
  Type *base;
  Member *mem;
  char *tag;
};

extern Type *ty_void, *ty_i8, *ty_u8, *ty_i16, *ty_u16, *ty_i32, *ty_u32,
    *ty_i64, *ty_u64, *ty_char;

void  ty_init(void);
Type *ty_new(int kind, int size, int align, int is_unsigned);
Type *ty_ptr(Type *base);
Type *ty_arr(Type *base, int len);
Type *ty_struct(int kind, char *tag);
void  ty_add_mem(Type *t, char *name, Type *mt);
void  ty_layout(Type *t);
int   ty_is_int(const Type *t);
int   ty_is_ptr(const Type *t);
int   ty_is_scalar(const Type *t);

/* ---- translation unit ---- */
typedef struct {
  Buf code;
  Buf rodata;
  Buf data;
  u64 entry;
} Image;

void compile_unit(const char *path, const char *src, i64 len, Image *img);
void compile_finish(Image *img);
void elf_layout(Image *img, u64 *ro_off, u64 *data_off);
void elf_emit(const char *path, Image *img);
