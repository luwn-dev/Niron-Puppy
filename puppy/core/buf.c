/* puppy/core/buf.c — checked growable byte buffers backed by the output arena.
 *
 * Apache-2.0 (Niron-Puppy).
 */
#include "puppy.h"

enum { BUF_CHUNK = 4096 };

static void buf_grow(Buf *b, u64 need) {
  u64 want;
  u8 *np;
  if (b->cap >= need) return;
  want = b->cap + (u64)BUF_CHUNK;
  while (want < need) {
    if (want > 0x3FFFFFFFUL) {
      diag_exit(D_LIMIT, "buffer size overflow", EXIT_LIMIT);
    }
    want = want + (u64)BUF_CHUNK;
  }
  np = (u8 *)ar_alloc(AR_OUT, want);
  if (b->n != 0) mem_copy(np, b->p, b->n);
  b->p = np;
  b->cap = want;
}

void buf_u8(Buf *b, int v) {
  buf_grow(b, b->n + 1);
  b->p[b->n] = (u8)v;
  b->n = b->n + 1;
}

void buf_bytes(Buf *b, const void *p, u64 n) {
  if (n == 0) return;
  if (n > 0x3FFFFFFFUL || b->n > 0x3FFFFFFFUL - n) {
    diag_exit(D_LIMIT, "buffer size overflow", EXIT_LIMIT);
  }
  buf_grow(b, b->n + n);
  mem_copy(b->p + b->n, p, n);
  b->n = b->n + n;
}

void buf_u32(Buf *b, u32 v) {
  buf_u8(b, (int)(v & 0xFF));
  buf_u8(b, (int)((v >> 8) & 0xFF));
  buf_u8(b, (int)((v >> 16) & 0xFF));
  buf_u8(b, (int)((v >> 24) & 0xFF));
}

void buf_u64(Buf *b, u64 v) {
  buf_u32(b, (u32)(v & 0xFFFFFFFFUL));
  buf_u32(b, (u32)(v >> 32));
}

void buf_pad(Buf *b, u64 align) {
  if (align == 0) return;
  while ((b->n % align) != 0) buf_u8(b, 0);
}

u64 buf_place_u32(Buf *b) {
  u64 at = b->n;
  buf_u32(b, 0);
  return at;
}

u64 buf_place_u64(Buf *b) {
  u64 at = b->n;
  buf_u64(b, 0);
  return at;
}

void buf_patch32(Buf *b, u64 pos, u32 v) {
  if (pos + 4 > b->n) {
    diag_exit(D_LIMIT, "patch32 outside buffer", EXIT_LIMIT);
  }
  b->p[pos] = (u8)(v & 0xFF);
  b->p[pos + 1] = (u8)((v >> 8) & 0xFF);
  b->p[pos + 2] = (u8)((v >> 16) & 0xFF);
  b->p[pos + 3] = (u8)((v >> 24) & 0xFF);
}

void buf_patch64(Buf *b, u64 pos, u64 v) {
  buf_patch32(b, pos, (u32)(v & 0xFFFFFFFFUL));
  buf_patch32(b, pos + 4, (u32)(v >> 32));
}
