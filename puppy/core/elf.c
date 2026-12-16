/* puppy/core/elf.c — ELF64 executable writer (static, fixed-base seed profile).
 *
 * Apache-2.0 (Niron-Puppy). Two PT_LOAD segments: RX (headers+code+rodata)
 * and RW (data). The seed profile is a documented fixed-base exception to the
 * project default of PIE userland; position-independent output is a later
 * milestone.
 */
#include "puppy.h"

void elf_layout(Image *im, u64 *ro_off, u64 *data_off) {
  u64 ro = (ELF_CODE_OFF + im->code.n + 7UL) & ~7UL;
  u64 d = (ro + im->rodata.n + 0xFFFUL) & ~0xFFFUL;
  *ro_off = ro;
  *data_off = d;
}

static void p16(u8 *b, int o, int v) {
  b[o] = (u8)(v & 0xFF);
  b[o + 1] = (u8)((v >> 8) & 0xFF);
}

static void p32(u8 *b, int o, u32 v) {
  b[o] = (u8)(v & 0xFF);
  b[o + 1] = (u8)((v >> 8) & 0xFF);
  b[o + 2] = (u8)((v >> 16) & 0xFF);
  b[o + 3] = (u8)((v >> 24) & 0xFF);
}

static void p64(u8 *b, int o, u64 v) {
  p32(b, o, (u32)(v & 0xFFFFFFFFUL));
  p32(b, o + 4, (u32)(v >> 32));
}

static void wr(i64 fd, const void *p, u64 n) {
  const u8 *b = (const u8 *)p;
  u64 off = 0;
  while (off < n) {
    i64 r = sys_write(fd, b + off, (i64)(n - off));
    if (r == -4) continue;
    if (r <= 0) diag_exit(D_IO, "short write while emitting ELF", EXIT_IO);
    off = off + (u64)r;
  }
}

void elf_emit(const char *path, Image *im) {
  u8 hdr[0x100];
  u64 ro_off;
  u64 data_off;
  u64 text_filesz;
  u64 vaddr;
  u64 i;
  i64 fd;
  elf_layout(im, &ro_off, &data_off);
  vaddr = ELF_BASE;
  text_filesz = ro_off + im->rodata.n;
  mem_set(hdr, 0, (u64)sizeof(hdr));
  hdr[0] = 0x7F;
  hdr[1] = 'E';
  hdr[2] = 'L';
  hdr[3] = 'F';
  hdr[4] = 2;
  hdr[5] = 1;
  hdr[6] = 1;
  p16(hdr, 16, 2);
  p16(hdr, 18, 0x3E);
  p32(hdr, 20, 1);
  p64(hdr, 24, ELF_BASE + ELF_CODE_OFF + im->entry);
  p64(hdr, 32, 64);
  p64(hdr, 40, 0);
  p32(hdr, 48, 0);
  p16(hdr, 52, 64);
  p16(hdr, 54, 56);
  p16(hdr, 56, 2);
  p16(hdr, 58, 0);
  p16(hdr, 60, 0);
  p16(hdr, 62, 0);
  p32(hdr, 64, 1);
  p32(hdr, 68, 5);
  p64(hdr, 72, 0);
  p64(hdr, 80, ELF_BASE);
  p64(hdr, 88, ELF_BASE);
  p64(hdr, 96, text_filesz);
  p64(hdr, 104, text_filesz);
  p64(hdr, 112, 0x1000);
  p32(hdr, 120, 1);
  p32(hdr, 124, 6);
  p64(hdr, 128, data_off);
  p64(hdr, 136, ELF_BASE + data_off);
  p64(hdr, 144, ELF_BASE + data_off);
  p64(hdr, 152, im->data.n);
  p64(hdr, 160, im->data.n);
  p64(hdr, 168, 0x1000);
  fd = sys_open(path, 0x241, 0755);
  if (fd < 0) diag_exit(D_IO, "cannot create output file", EXIT_IO);
  wr(fd, hdr, 0x100);
  wr(fd, im->code.p, im->code.n);
  for (i = im->code.n; i < ro_off; i = i + 1) {
    u8 z = 0;
    wr(fd, &z, 1);
  }
  wr(fd, im->rodata.p, im->rodata.n);
  for (i = ro_off + im->rodata.n; i < data_off; i = i + 1) {
    u8 z = 0;
    wr(fd, &z, 1);
  }
  wr(fd, im->data.p, im->data.n);
  if (sys_close(fd) < 0) diag_exit(D_IO, "cannot close output file", EXIT_IO);
}
