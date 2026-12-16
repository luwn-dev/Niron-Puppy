/* puppy/core/arena.c — bounded, deterministic arenas (no heap, no realloc).
 *
 * Apache-2.0 (Niron-Puppy).
 */
#include "puppy.h"

typedef struct {
  u8 *base;
  u64 cap;
  u64 off;
  int bound;
} Slot;

static Slot slots[AR_N];

void arena_bind(int id, u8 *base, u64 cap) {
  if (id < 0 || id >= AR_N) {
    diag_exit(D_LIMIT, "arena id out of range", EXIT_LIMIT);
  }
  slots[id].base = base;
  slots[id].cap = cap;
  slots[id].off = 0;
  slots[id].bound = 1;
}

u64 ar_used(int id) {
  if (id < 0 || id >= AR_N) return 0;
  return slots[id].off;
}

void *ar_alloc(int id, u64 n) {
  Slot *s;
  u64 off;
  u64 need;
  if (id < 0 || id >= AR_N) {
    diag_exit(D_LIMIT, "arena id out of range", EXIT_LIMIT);
  }
  s = &slots[id];
  if (!s->bound) {
    diag_exit(D_LIMIT, "arena is not bound", EXIT_LIMIT);
  }
  if (n > 0xFFFFFFFFFFFFFFF8UL) {
    diag_exit(D_LIMIT, "arena request overflow", EXIT_LIMIT);
  }
  need = (n + 7UL) & ~7UL;
  if (need > s->cap || s->off > s->cap - need) {
    diag_exit(D_LIMIT, "arena budget exhausted", EXIT_LIMIT);
  }
  off = s->off;
  s->off = off + need;
  mem_set(s->base + off, 0, need);
  return (void *)(s->base + off);
}
