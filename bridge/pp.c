/* Apache-2.0. Freestanding bootstrap preprocessor for Puppy Core.
 * Reads trusted sources, buffers all output until processing succeeds.
 * Run from the repository root for --core. See docs/NATIVE.md. */
typedef long word;
word puppy_syscall(word n, word a, word b, word c);
enum { SIZE = 4194304, MAX_NAMES = 8192, MAX_DEPTH = 32 };
static char input[SIZE];
static char output[SIZE];
static int used;
static int count;
static char *names[MAX_NAMES];
static char *values[MAX_NAMES];
static int active[MAX_NAMES];
static int entries;
static int enabled[64];
static int taken[64];
static int matched[64];
static int buckets[4096], links[MAX_NAMES];
static char *include_dir;
static char *file;
static char *context;
static int len(char *p);
static int level;
static int core_mode;
static int got_header;

static void die(int n) {
  if (file) puppy_syscall(1,2,(word)file,len(file));
  if (context) {
    int m = len(context);
    puppy_syscall(1,2,(word)": ",2);
    puppy_syscall(1,2,(word)context,m > 120 ? 120 : m);
  }
  puppy_syscall(1,2,(word)"\n",1);
  puppy_syscall(60,n,0,0);
}
static int len(char *p) {
  int n = 0;
  while (p[n]) n = n + 1;
  return n;
}
static int same(char *a, char *b) {
  int i = 0;
  while (a[i] && a[i] == b[i]) i = i + 1;
  return a[i] == b[i];
}
static int space(int c) { return c == 32 || c == 9 || c == 13; }
static char *skip(char *p) {
  while (space(*p)) p = p + 1;
  return p;
}
static int first(int c) {
  return c == 95 || (c >= 65 && c <= 90) || (c >= 97 && c <= 122);
}
static int part(int c) { return first(c) || (c >= 48 && c <= 57); }
static char *endname(char *p) {
  if (!first(*p)) die(2);
  while (part(*p)) p = p + 1;
  return p;
}
static int bucket(char *p) {
  unsigned int h = 0;
  while (*p) { h = h * 33 + *p; p = p + 1; }
  return h & 4095;
}
static int lookup(char *p) {
  int i = buckets[bucket(p)];
  while (i) {
    i = i - 1;
    if (same(names[i],p)) return i;
    i = links[i];
  }
  return -1;
}
static void put(int c) {
  if (count >= SIZE - 2) die(3);
  output[count] = c;
  count = count + 1;
}
static char *quoted(char *p) {
  char q = *p;
  p = p + 1;
  while (*p && *p != q) {
    if (*p == 92) {
      p = p + 1;
      if (!*p) die(2);
    }
    p = p + 1;
  }
  if (!*p) die(2);
  return p + 1;
}
/* Function macro arguments live in scratch until the outer rescan returns.
 * Stringify and paste use the argument spelling before expansion. */
static char *params[131072];
static int arity[MAX_NAMES];
static int function_macro[MAX_NAMES];
static char scratch[SIZE];
static int mark;
static void expand(char *p, int depth);
static int parameter(int k, char *s) {
  int i;
  for (i = 0; i < arity[k]; i = i + 1)
    if (same(params[k * 16 + i],s)) return i;
  return -1;
}
static char *parameters(int k, char *p) {
  p = skip(p);
  arity[k] = 0;
  if (*p != 41) {
    for (;;) {
      char *e = endname(p);
      char c = *e;
      if (arity[k] >= 16) die(3);
      if (!c) die(2);
      *e = 0;
      if (parameter(k,p) >= 0) die(2);
      params[k * 16 + arity[k]] = p;
      arity[k] = arity[k] + 1;
      p = skip(e + 1);
      if (space(c)) {
        c = *p;
        if (!c) die(2);
        p = skip(p + 1);
      }
      if (c == 41) return p;
      if (c != 44) die(2);
    }
  }
  return skip(p + 1);
}
static void save(int c) {
  if (mark >= SIZE) die(3);
  scratch[mark] = c;
  mark = mark + 1;
}
static char *invoke(int k, char *p, int depth) {
  char *args[16];
  char *raw[16];
  int paste = 0;
  int base = mark;
  int i = 0;
  char *s;
  char *body;
  if (depth >= MAX_DEPTH) die(3);
  p = skip(p + 1);
  while (i < arity[k]) {
    int nesting = 0;
    int pos = count;
    char *start = p;
    char sep;
    while (*p) {
      if (!nesting && (*p == 44 || *p == 41)) break;
      if (*p == 40) nesting = nesting + 1;
      if (*p == 41) nesting = nesting - 1;
      if (*p == 34 || *p == 39) p = quoted(p);
      else p = p + 1;
    }
    sep = *p;
    if (i + 1 == arity[k]) { if (sep != 41) die(2); }
    else if (sep != 44) die(2);
    *p = 0;
    raw[i] = scratch + mark;
    s = skip(start);
    while (*s) { save(*s); s = s + 1; }
    while (mark > base && space(scratch[mark - 1])) mark = mark - 1;
    save(0);
    expand(start,depth + 1);
    *p = sep;
    args[i] = scratch + mark;
    s = output + pos;
    while (s < output + count) { save(*s); s = s + 1; }
    save(0);
    count = pos;
    if (sep == 44) p = p + 1;
    i = i + 1;
  }
  if (*p != 41) die(2);
  body = scratch + mark;
  s = values[k];
  while (*s) {
    if (*s == 35 && s[1] == 35) {
      while (mark > base && space(scratch[mark - 1])) mark = mark - 1;
      if (scratch + mark <= body) die(2);
      s = skip(s + 2);
      if (!*s) die(2);
      paste = 1;
      continue;
    }
    if (*s == 35) {
      char *end;
      char *a;
      char c;
      s = skip(s + 1);
      end = endname(s);
      c = *end;
      *end = 0;
      i = parameter(k,s);
      *end = c;
      if (i < 0) die(2);
      save(34);
      a = raw[i];
      while (*a) {
        if (*a == 34 || *a == 92) save(92);
        save(*a);
        a = a + 1;
      }
      save(34);
      s = end;
      continue;
    }
    if (*s == 34 || *s == 39) {
      char *end = quoted(s);
      while (s < end) { save(*s); s = s + 1; }
    } else if (first(*s)) {
      char *end = endname(s);
      char c = *end;
      *end = 0;
      i = parameter(k,s);
      *end = c;
      if (i < 0) {
        while (s < end) { save(*s); s = s + 1; }
      } else {
        char *after = skip(end);
        int right = *after == 35 && after[1] == 35;
        char *a = args[i];
        if (paste || right) a = raw[i];
        if (!paste) save(32);
        while (*a) { save(*a); a = a + 1; }
        if (!right) save(32);
        s = end;
      }
    } else if (*s >= 48 && *s <= 57) {
      while (part(*s)) { save(*s); s = s + 1; }
    } else { save(*s); s = s + 1; }
    paste = 0;
  }
  save(0);
  active[k] = 1;
  expand(body,depth + 1);
  active[k] = 0;
  mark = base;
  return p + 1;
}
static void expand(char *p, int depth) {
  if (depth > MAX_DEPTH) die(3);
  while (*p) {
    if (*p == 34 || *p == 39) {
      char *e = quoted(p);
      while (p < e) { put(*p); p = p + 1; }
    } else if (first(*p)) {
      char *e = endname(p);
      char c = *e;
      int k;
      *e = 0;
      k = lookup(p);
      *e = c;
      if (*skip(e) == 40) {
        int step = 0;
        int target = k;
        while (target >= 0 && values[target] && !function_macro[target] && step < MAX_DEPTH) {
          char *v = values[target];
          char *end;
          char sep;
          if (!first(*v)) break;
          end = endname(v);
          if (*skip(end)) break;
          sep = *end;
          *end = 0;
          target = lookup(v);
          *end = sep;
          step = step + 1;
        }
        if (target >= 0 && function_macro[target] && values[target]) k = target;
      }
      if (k >= 0 && values[k] && !active[k] && function_macro[k] && *skip(e) == 40) {
        int previous = count;
        put(32);
        p = invoke(k,skip(e),depth);
        if (*skip(p) == 40) {
          char *name;
          output[count] = 0;
          name = skip(output + previous);
          if (first(*name) && !*skip(endname(name))) {
            int target;
            char *end = endname(name);
            char saved = *end;
            *end = 0;
            target = lookup(name);
            *end = saved;
            if (target >= 0 && target != k && function_macro[target] && values[target] && !active[target]) {
              count = previous + 1;
              p = invoke(target,skip(p),depth);
            }
          }
        }
        put(32);
      } else if (k >= 0 && values[k] && !active[k] && !function_macro[k]) {
        active[k] = 1;
        put(32);
        expand(values[k],depth + 1);
        put(32);
        active[k] = 0;
        p = e;
      } else {
        while (p < e) { put(*p); p = p + 1; }
      }
    } else if (*p >= 48 && *p <= 57) {
      while (part(*p)) { put(*p); p = p + 1; }
    } else {
      if (*p == 35) die(2);
      put(*p);
      p = p + 1;
    }
  }
}
/* Splice lines before stripping comments. Preserve token boundaries. */
static void clean(char *s) {
  char *p = s;
  char *q = s;
  while (*p) {
    if (*p == 92 && p[1] == 10) p = p + 2;
    else if (*p == 92 && p[1] == 13 && p[2] == 10) p = p + 3;
    else { *q = *p; q = q + 1; p = p + 1; }
  }
  *q = 0;
  p = s;
  while (*p) {
    if (*p == 34 || *p == 39) p = quoted(p);
    else if (*p == 47 && p[1] == 47) {
      while (*p && *p != 10) { *p = 32; p = p + 1; }
    } else if (*p == 47 && p[1] == 42) {
      *p = 32;
      p[1] = 32;
      p = p + 2;
      while (*p && !(*p == 42 && p[1] == 47)) {
        if (*p != 10) *p = 32;
        p = p + 1;
      }
      if (!*p) die(2);
      *p = 32;
      p[1] = 32;
      p = p + 2;
    } else p = p + 1;
  }
}
static void process(char *path, int depth);
static void include_file(char *path, char *p, int depth) {
  char buf[1024];
  int i = 0;
  int prefix = 0;
  char *e;
  if (*p == 60 && include_dir) {
    int j = 0;
    while (include_dir[j]) {
      if (j >= 1000) die(3);
      buf[j] = include_dir[j];
      j = j + 1;
    }
    buf[j] = 47;
    j = j + 1;
    p = p + 1;
    while (*p && *p != 62) {
      if (j >= 1023) die(3);
      if (!part(*p) && *p != 46 && *p != 47) die(2);
      if (*p == 46 && p[1] == 46) die(2);
      buf[j] = *p;
      j = j + 1;
      p = p + 1;
    }
    if (*p != 62 || *skip(p + 1)) die(2);
    buf[j] = 0;
    process(buf,depth + 1);
    return;
  }
  if (*p != 34) die(2);
  e = quoted(p);
  if (*skip(e)) die(2);
  e = e - 1;
  *e = 0;
  p = p + 1;
  if (core_mode && (same(p,"puppy.h") || same(p,"../core/puppy.h"))) {
    if (!got_header) {
      got_header = 1;
      process("puppy/core/puppy.h",depth + 1);
    }
    return;
  }
  if (!*p || *p == 47) die(2);
  while (path[i]) {
    if (path[i] == 47) prefix = i + 1;
    i = i + 1;
  }
  if (prefix + len(p) >= 1024) die(3);
  i = 0;
  while (i < prefix) { buf[i] = path[i]; i = i + 1; }
  while (*p) { buf[i] = *p; i = i + 1; p = p + 1; }
  buf[i] = 0;
  process(buf,depth + 1);
}
/* Restricted #if grammar for the pinned hosted sources. */
static char *cursor;
static int condition(int depth);
static int atom(int depth) {
  char *p = skip(cursor);
  char *end;
  char c;
  int k;
  int result;
  int paren;
  if (depth > MAX_DEPTH) die(3);
  if (*p == 33) { cursor = p + 1; return !atom(depth + 1); }
  if (*p == 40) {
    cursor = p + 1;
    result = condition(depth + 1);
    if (*cursor != 41) die(2);
    cursor = cursor + 1;
    return result;
  }
  if (*p >= 48 && *p <= 57) {
    int v = 0;
    while (*p >= 48 && *p <= 57) {
      if (v > 214748364 || (v == 214748364 && *p > 55)) die(3);
      v = v * 10 + *p - 48;
      p = p + 1;
    }
    cursor = p;
    return v;
  }
  end = endname(p);
  c = *end;
  *end = 0;
  result = same(p,"defined");
  k = lookup(p);
  *end = c;
  cursor = skip(end);
  if (!result) {
    if (k < 0 || !values[k] || function_macro[k]) return 0;
    p = cursor;
    cursor = values[k];
    result = atom(depth + 1);
    if (*skip(cursor)) die(2);
    cursor = p;
    return result;
  }
  paren = *cursor == 40;
  p = cursor;
  if (paren) p = skip(p + 1);
  end = endname(p);
  c = *end;
  *end = 0;
  k = lookup(p);
  *end = c;
  cursor = skip(end);
  if (paren) {
    if (*cursor != 41) die(2);
    cursor = cursor + 1;
  }
  return k >= 0 && values[k] != 0;
}
static int compare(int depth) {
  int left = atom(depth);
  char *p = skip(cursor);
  if (*p == 45) {
    cursor = p + 1;
    left = left - atom(depth);
    p = skip(cursor);
  }
  if ((*p == 61 || *p == 33) && p[1] == 61) {
    cursor = p + 2;
    return (left == atom(depth)) == (*p == 61);
  }
  if (*p == 60 || *p == 62) {
    cursor = p + 1;
    if (*p == 60) return left < atom(depth);
    return left > atom(depth);
  }
  return left;
}
static int conjunction(int depth) {
  int value = compare(depth) != 0;
  cursor = skip(cursor);
  while (*cursor == 38 && cursor[1] == 38) {
    cursor = cursor + 2;
    value = value & (compare(depth) != 0);
    cursor = skip(cursor);
  }
  return value;
}
static int condition(int depth) {
  int value = conjunction(depth);
  while (*cursor == 124 && cursor[1] == 124) {
    cursor = cursor + 2;
    value = value | conjunction(depth);
  }
  return value;
}
static void directive(char *path, char *cmd, int depth, int floor) {
  char *p;
  int on = enabled[level];
  if (!*cmd) return;
  p = endname(cmd);
  if (*p) {
    if (!space(*p)) die(2);
    *p = 0;
    p = skip(p + 1);
  }
  if (same(cmd,"elif")) {
    if (level <= floor || taken[level]) die(2);
    enabled[level] = 0;
    if (enabled[level - 1] && !matched[level]) {
      cursor = p;
      enabled[level] = condition(0);
      if (*cursor) die(2);
      matched[level] = enabled[level];
    }
  } else if (same(cmd,"else")) {
    if (*p || level <= floor || taken[level]) die(2);
    taken[level] = 1;
    enabled[level] = enabled[level - 1] && !matched[level];
  } else if (same(cmd,"endif")) {
    if (*p || level <= floor) die(2);
    level = level - 1;
  } else if (same(cmd,"if") || same(cmd,"ifdef") || same(cmd,"ifndef")) {
    int yes;
    if (level >= 63) die(3);
    if (!on) yes = 0;
    else if (same(cmd,"if")) {
      cursor = p;
      yes = condition(0);
      if (*cursor) die(2);
    } else {
      char *e = endname(p);
      int k;
      if (*skip(e)) die(2);
      *e = 0;
      k = lookup(p);
      yes = k >= 0 && values[k] != 0;
      if (same(cmd,"ifndef")) yes = !yes;
    }
    level = level + 1;
    taken[level] = 0;
    enabled[level] = on && yes;
    matched[level] = enabled[level];
  } else if (on) {
    if (same(cmd,"include")) include_file(path,p,depth);
    else if (same(cmd,"define") || same(cmd,"undef")) {
      char *e = endname(p);
      int k;
      int fn = *e == 40;
      if (*e) {
        if (!space(*e) && !fn) die(2);
        *e = 0;
        e = skip(e + 1);
      }
      k = lookup(p);
      if (k < 0) {
        if (entries == MAX_NAMES) die(3);
        k = entries;
        entries = entries + 1;
        names[k] = p;
        links[k] = buckets[bucket(p)];
        buckets[bucket(p)] = k + 1;
      }
      if (same(cmd,"undef")) {
        if (*e || fn) die(2);
        values[k] = 0;
      } else {
        if (values[k] && (fn || function_macro[k] || !same(values[k],e))) die(2);
        function_macro[k] = fn;
        if (fn) e = parameters(k,e);
        values[k] = e;
      }
    } else die(2);
  }
}
/* Coalesce open argument lists up to a directive boundary. */
static char *group(char *p) {
  int open = 0;
  while (*p) {
    if (*p == 34 || *p == 39) p = quoted(p);
    else {
      if (*p == 40) open = open + 1;
      if (*p == 41 && open) open = open - 1;
      if (*p == 10) {
        if (!open || *skip(p + 1) == 35) break;
        *p = 32;
      }
      p = p + 1;
    }
  }
  return p;
}
static void process(char *path, int depth) {
  char *previous = file;
  int floor = level;
  int start = used;
  word fd;
  char *p;
  if (depth > MAX_DEPTH) die(3);
  file = path;
  context = 0;
  fd = puppy_syscall(2,(word)path,0,0);
  if (fd < 0) die(1);
  for (;;) {
    word n;
    if (used >= SIZE - 1) die(3);
    n = puppy_syscall(0,fd,(word)(input + used),SIZE - 1 - used);
    if (n == -4) continue;
    if (n < 0) die(1);
    if (!n) break;
    used = used + n;
  }
  if (puppy_syscall(3,fd,0,0) < 0) die(1);
  p = input + start;
  if (len(p) != used - start) die(2);
  used = used + 1;
  clean(p);
  while (*p) {
    char *s = p;
    char *t;
    if (*skip(p) != 35 && enabled[level]) p = group(p);
    else while (*p && *p != 10) p = p + 1;
    if (*p) { *p = 0; p = p + 1; }
    t = skip(s);
    context = t;
    if (*t == 35) directive(path,skip(t + 1),depth,floor);
    else if (enabled[level] && *t) { expand(s,0); put(10); }
  }
  if (level != floor) die(2);
  file = previous;
  context = 0;
}
int main(int argc, char **argv) {
  int n = 0;
  int i = 1;
  enabled[0] = 1;
  if (argc < 2) return 2;
  if (same(argv[1],"--core")) { core_mode = 1; i = 2; }
  if (argc > 3 && same(argv[1],"-I")) { include_dir = argv[2]; i = 3; }
  if (i == argc) return 2;
  while (i < argc) { process(argv[i],0); i = i + 1; }
  while (n < count) {
    word r = puppy_syscall(1,1,(word)(output + n),count - n);
    if (r == -4) continue;
    if (r <= 0) return 1;
    n = n + r;
  }
  return 0;
}
