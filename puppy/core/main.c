/* puppy/core/main.c — Puppy Core driver.
 *
 * Apache-2.0 (Niron-Puppy). Usage: puppy-core [-o out] file.c
 * Exit codes: 0 ok, 1 I/O, 2 invalid input, 3 budget exceeded.
 */
#include "puppy.h"

enum {
  CAP_INPUT = 1048576,
  CAP_TOK = 1048576,
  CAP_SYM = 262144,
  CAP_TYPE = 262144,
  CAP_STR = 262144,
  CAP_MACRO = 65536,
  CAP_REL = 65536,
  CAP_OUT = 8388608
};

static u8 a_input[CAP_INPUT];
static u8 a_tok[CAP_TOK];
static u8 a_sym[CAP_SYM];
static u8 a_type[CAP_TYPE];
static u8 a_str[CAP_STR];
static u8 a_macro[CAP_MACRO];
static u8 a_rel[CAP_REL];
static u8 a_out[CAP_OUT];

static Image the_img;

static char *args_src(int argc, char **argv, char **out_path) {
  char *src = 0;
  int i;
  for (i = 1; i < argc; i = i + 1) {
    if (str_eq(argv[i], "-o") && i + 1 < argc) {
      i = i + 1;
      *out_path = argv[i];
    } else if (argv[i][0] == '-') {
      diag_exit(D_SYNTAX, "unknown option", EXIT_INPUT);
    } else {
      src = argv[i];
    }
  }
  return src;
}

int main(int argc, char **argv) {
  char *out = "a.out";
  char *src;
  i64 fd;
  i64 n = 0;
  puppy_trace("M:main");
  src = args_src(argc, argv, &out);
  if (!src) {
    sys_write(2, "usage: puppy-core [-o out] file.c\n", 34);
    sys_exit(EXIT_INPUT);
  }
  arena_bind(AR_INPUT, a_input, CAP_INPUT);
  arena_bind(AR_TOK, a_tok, CAP_TOK);
  arena_bind(AR_SYM, a_sym, CAP_SYM);
  arena_bind(AR_TYPE, a_type, CAP_TYPE);
  arena_bind(AR_STR, a_str, CAP_STR);
  arena_bind(AR_MACRO, a_macro, CAP_MACRO);
  arena_bind(AR_REL, a_rel, CAP_REL);
  arena_bind(AR_OUT, a_out, CAP_OUT);
  fd = sys_open(src, 0, 0);
  if (fd < 0) diag_exit(D_IO, "cannot open source file", EXIT_IO);
  for (;;) {
    i64 r = sys_read(fd, a_input + n, (i64)CAP_INPUT - n - 1);
    if (r < 0) {
      if (r == -4) continue;
      diag_exit(D_IO, "cannot read source file", EXIT_IO);
    }
    if (r == 0) break;
    n = n + r;
    if (n >= (i64)CAP_INPUT - 1) {
      diag_exit(D_LIMIT, "input exceeds the input arena budget", EXIT_LIMIT);
    }
  }
  sys_close(fd);
  a_input[n] = 0;
  puppy_trace("M:read-done");
  ty_init();
  puppy_trace("M:tyinit-done");
  compile_unit(src, (const char *)a_input, n, &the_img);
  puppy_trace("M:cu-done");
  compile_finish(&the_img);
  puppy_trace("M:cf-done");
  elf_emit(out, &the_img);
  puppy_trace("M:emit-done");
  return 0;
}
