/* The first two byte parameters arrive in DIL and SIL on SysV AMD64. */
static int diff(unsigned char a, signed char b) {
  return (int)a - (int)b;
}
int main(void) {
  return diff(35, -7);
}
