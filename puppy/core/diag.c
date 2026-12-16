/* puppy/core/diag.c — stable diagnostics for Puppy Core.
 *
 * Apache-2.0 (Niron-Puppy). Format:
 *   <file>:<line>:<col>: error: E-C-<NAME>: <message>
 */
#include "puppy.h"

static const char *cur_file = "?";
static int cur_line = 0;
static int cur_col = 0;

void set_loc(const char *file, int line, int col) {
  cur_file = file;
  cur_line = line;
  cur_col = col;
}

static const char *code_name(int code) {
  if (code == D_SYNTAX) return "E-C-SYNTAX";
  if (code == D_TYPE) return "E-C-TYPE";
  if (code == D_MACRO) return "E-C-MACRO";
  if (code == D_VLA) return "E-C-VLA";
  if (code == D_UNSUP) return "E-C-UNSUPPORTED";
  if (code == D_ABI) return "E-C-ABI";
  if (code == D_RELOC) return "E-C-RELOC";
  if (code == D_LIMIT) return "E-C-LIMIT";
  if (code == D_IO) return "E-C-IO";
  return "E-C-SYNTAX";
}

static void out(const char *s) {
  i64 n = str_len(s);
  if (n > 0) sys_write(2, s, n);
}

static void outnum(i64 v) {
  char b[24];
  char r[24];
  int n = 0;
  int i = 0;
  u64 u;
  if (v < 0) {
    out("-");
    u = (u64)(-v);
  } else {
    u = (u64)v;
  }
  if (u == 0) {
    out("0");
    return;
  }
  while (u > 0 && n < 23) {
    b[n] = (char)('0' + (int)(u % 10));
    u = u / 10;
    n = n + 1;
  }
  while (n > 0) {
    n = n - 1;
    r[i] = b[n];
    i = i + 1;
  }
  r[i] = 0;
  out(r);
}

void diag(int code, const char *msg) {
  out(cur_file);
  out(":");
  outnum((i64)cur_line);
  out(":");
  outnum((i64)cur_col);
  out(": error: ");
  out(code_name(code));
  out(": ");
  out(msg);
  out("\n");
}

void diag_exit(int code, const char *msg, int exit_code) {
  diag(code, msg);
  sys_exit((i64)exit_code);
}
