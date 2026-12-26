/* C90 update operators. Check address evaluation and the value returned. */
int twice(int x) { return x * 2; }
int main(void) {
  int a[4];
  int *p = a;
  int i = 0;
  unsigned char c = 255;
  int n = -17;
  a[0] = 4;
  a[1] = 8;
  if (a[i++] != 4 || i != 1) return 1;
  if ((a[i++] += twice(3)) != 14 || i != 2) return 2;
  if (*p++ != 4 || p != a + 1) return 3;
  if (*--p != 4 || p != a) return 4;
  p += 2;
  p -= 1;
  if (p != a + 1) return 5;
  if (c++ != 255 || c != 0) return 6;
  if (--c != 255) return 7;
  n /= 3;
  if (n != -5) return 8;
  n %= 3;
  if (n != -2) return 9;
  n *= -5;
  n <<= 3;
  n >>= 1;
  n |= 7;
  n &= 46;
  n ^= 4;
  return n;
}
