/* tests/core/arith.c — locals, loops, pointers, arrays, structs, calls (exit 42). */
struct P { int x; int y; } q;

int add(int a, int b) {
  return a + b;
}

int main(void) {
  int i;
  int s;
  int *p;
  int arr[4];
  struct P *pp;
  s = 0;
  for (i = 0; i < 5; i = i + 1) {
    s = s + i;
  }
  arr[0] = 1;
  arr[1] = 2;
  arr[2] = 3;
  arr[3] = 4;
  p = arr;
  s = s + *(p + 2);
  q.x = 7;
  q.y = add(s, 5);
  pp = &q;
  s = pp->y + pp->x;
  if (s == 25) {
    s = s + 17;
  }
  return s;
}
