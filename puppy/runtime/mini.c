/* puppy/runtime/mini.c — minimal freestanding memory/string/syscall runtime.
 *
 * Apache-2.0 (Niron-Puppy). No libc: every call goes through puppy_syscall.
 */
#include "../core/puppy.h"

void *mem_set(void *p, int v, u64 n) {
  u8 *d = (u8 *)p;
  u64 i;
  for (i = 0; i < n; i = i + 1) d[i] = (u8)v;
  return p;
}

void *mem_copy(void *d, const void *s, u64 n) {
  u8 *a = (u8 *)d;
  const u8 *b = (const u8 *)s;
  u64 i;
  if (a == b) return d;
  for (i = 0; i < n; i = i + 1) a[i] = b[i];
  return d;
}

i64 str_len(const char *s) {
  i64 n = 0;
  while (s[n]) n = n + 1;
  return n;
}

int str_eq(const char *a, const char *b) {
  i64 i = 0;
  while (a[i] && a[i] == b[i]) i = i + 1;
  return a[i] == b[i];
}

int str_eq_n(const char *a, const char *b, i64 n) {
  i64 i;
  for (i = 0; i < n; i = i + 1) {
    if (a[i] != b[i]) return 0;
    if (!a[i]) return 1;
  }
  return 1;
}

i64 sys_write(i64 fd, const void *buf, i64 n) {
  return puppy_syscall(1, fd, (i64)buf, n);
}

i64 sys_read(i64 fd, void *buf, i64 n) {
  return puppy_syscall(0, fd, (i64)buf, n);
}

i64 sys_open(const char *path, i64 flags, i64 mode) {
  return puppy_syscall(2, (i64)path, flags, mode);
}

i64 sys_close(i64 fd) {
  return puppy_syscall(3, fd, 0, 0);
}

void sys_exit(i64 code) {
  puppy_syscall(60, code, 0, 0);
  for (;;) {
  }
}

void puppy_trace(const char *s) {
  sys_write(2, s, str_len(s));
  sys_write(2, "\n", 1);
}

void puppy_mark(int c) {
  char b[2];
  b[0] = (char)('A' + c);
  b[1] = '\n';
  sys_write(2, b, 2);
}
