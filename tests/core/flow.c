enum { TWO = 2 };
int main(void) {
  int i = -2;
  int n = 0;
  do {
    ++i;
    switch (i) {
      case -1: continue;
      case 0: n += 1;
      case 1: n += 2; break;
      case TWO:
        switch (n) {
          case 5: n *= 8; break;
          default: return 1;
        }
        break;
      default: goto done;
    }
  } while (i < 9);
  return 2;
done:
  if (n == 40) goto add;
  return n;
add:
  n += 2;
  goto done;
}
