/* Apache-2.0. Hosted C90 smoke test. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int compare(const void *a, const void *b) {
    return *(const int *)a - *(const int *)b;
}

int main(void) {
    int a[4] = {23, 1, 15, 19};
    char *s = malloc(32);
    if (!s) return 1;
    qsort(a, 4, sizeof(int), compare);
    sprintf(s, "Puppy %d", a[2] + a[3]);
    if (strcmp(s, "Puppy 42")) return 2;
    puts(s);
    free(s);
    return 0;
}
