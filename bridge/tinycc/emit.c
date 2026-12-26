/* Puppy hosted C bridge for TinyCC 0.9.27, Linux x86-64.
 * Apache-2.0. Input is a single preprocessed translation unit on stdin.
 * Tokens and nodes live in permanent bounded storage. */
long puppy_syscall(long n, long a, long b, long c);
typedef unsigned long U;
enum
{
  CAP = 16777216,
  NT = 400000
};
static char src[2097152];
static char pool[CAP];
static char nodes[CAP];
static char output[CAP];
static int np;
static int nn;
static int no;
static int pos;
static int nt;
static int line;
static char *tokens[NT];
static int lines[NT];
static int seq;
static int depth;
static int frame;
static int fn;
static int brk;
static int cont;
static int sw;
static int retlab;
static void leave(int code)
{
  puppy_syscall(60, code, 0, 0);
}

static int len(char *p)
{
  int n = 0;
  while (p[n])
    n = n + 1;

  return n;
}

static int eq(char *a, char *b)
{
  if ((!a) || (!b))
    return 0;
  while ((*a) && ((*a) == (*b)))
  {
    a = a + 1;
    b = b + 1;
  }

  return (*a) == (*b);
}

static void msg(char *p)
{
  puppy_syscall(1, 2, (long) p, len(p));
}

static void limit(void)
{
  msg("bridge limit\n");
  leave(3);
}

static char *alloc(int n)
{
  char *p;
  if ((n < 0) || (n > ((CAP - np) - 8)))
    limit();
  p = pool + np;
  np = ((np + n) + 7) & (-8);
  return p;
}

static char *copy(char *p, int n)
{
  char *q = alloc(n + 1);
  int i;
  for (i = 0; i < n; i = i + 1)
    q[i] = p[i];

  return q;
}

static char *decimal(long v)
{
  char *p = alloc(32) + 31;
  U x = (U) v;
  if (v < 0)
    x = 0 - x;
  do
  {
    p = p - 1;
    *p = 48 + (x % 10);
    x = x / 10;
  }
  while (x);
  if (v < 0)
  {
    p = p - 1;
    *p = 45;
  }
  return p;
}

static void fail(char *s)
{
  int i;
  msg("line ");
  msg(decimal(lines[pos]));
  msg(": ");
  msg(s);
  msg(" near ");
  for (i = pos; (i < nt) && (i < (pos + 6)); i = i + 1)
  {
    msg(tokens[i]);
    msg(" ");
  }

  msg("\n");
  leave(2);
}

static void put(int c)
{
  if (no >= CAP)
    limit();
  output[no] = c;
  no = no + 1;
}

static void out(char *s)
{
  while (*s)
  {
    put(*s);
    s = s + 1;
  }
}

static void emit(char *s)
{
  out(s);
  put(10);
}

static void num(long v)
{
  U u = (U) v;
  char b[32];
  int n = 0;
  if (v < 0)
  {
    put(45);
    u = 0 - u;
  }
  do
  {
    b[n] = 48 + (u % 10);
    n = n + 1;
    u = u / 10;
  }
  while (u);
  while (n)
  {
    n = n - 1;
    put(b[n]);
  }
}

static void ins(char *s, long n)
{
  out(s);
  num(n);
  put(10);
}

static void label(int l)
{
  out(".L");
  num(l);
  emit(":");
}

static int fresh(void)
{
  seq = seq + 1;
  return seq;
}

static int digit(int c)
{
  return (c >= 48) && (c <= 57);
}

static int alpha(int c)
{
  return ((c == 95) || ((c >= 65) && (c <= 90))) || ((c >= 97) && (c <= 122));
}

static int hex(int c)
{
  if (digit(c))
    return c - 48;
  c = c | 32;
  if ((c >= 97) && (c <= 102))
    return c - 87;
  return 100;
}

static int has(char *s, int c)
{
  while (*s)
  {
    if ((*s) == c)
      return 1;
    s = s + 1;
  }

  return 0;
}

/* Scanner for the preprocessed, pinned translation unit. */
static void lex(void)
{
  int n = 0;
  int i = 0;
  line = 1;
  for (;;)
  {
    long r = puppy_syscall(0, 0, (long) (src + n), 2097150 - n);
    if (r == (-4))
      continue;
    if (r < 0)
      leave(1);
    if (!r)
      break;
    n = n + r;
    if (n >= 2097150)
      limit();
  }

  while (i < n)
  {
    int a = i;
    int c = src[i];
    int d = src[i + 1];
    i = i + 1;
    if (!c)
      fail("NUL");
    if (c == 10)
      line = line + 1;
    if (c <= 32)
      continue;
    if (nt >= (NT - 2))
      limit();
    lines[nt] = line;
    if (alpha(c) || digit(c))
    {
      while ((alpha(src[i]) || digit(src[i])) || (digit(c) && (src[i] == 46)))
        i = i + 1;

    }
    else
      if ((c == 34) || (c == 39))
    {
      while ((i < n) && (src[i] != c))
      {
        if (src[i] == 92)
          i = i + 1;
        i = i + 1;
      }

      if (i >= n)
        fail("quote");
      i = i + 1;
    }
    else
      if (((c == 46) && (d == 46)) && (src[i + 1] == 46))
      i = i + 2;
    else
      if ((((d == 61) && has("!~<>=+-*/%&|^", c)) || ((c == d) && has("+-<>&|", c))) || ((c == 45) && (d == 62)))
    {
      i = i + 1;
      if ((((c == 60) || (c == 62)) && (d == c)) && (src[i] == 61))
        i = i + 1;
    }
    tokens[nt] = copy(src + a, i - a);
    nt = nt + 1;
  }

  tokens[nt] = "";
  tokens[nt + 1] = "";
}

static char *now(void)
{
  return tokens[pos];
}

static char *take(void)
{
  if (pos >= nt)
    fail("EOF");
  pos = pos + 1;
  return tokens[pos - 1];
}

static int is(char *s)
{
  return eq(s, now());
}

static int eat(char *s)
{
  if (!is(s))
    return 0;
  take();
  return 1;
}

static void need(char *s)
{
  if (!eat(s))
    fail(s);
}

static char *ident(void)
{
  if (!alpha(*now()))
    fail("name");
  return take();
}

static int align(int x, int a)
{
  return ((x + a) - 1) & (-a);
}

/* Types and symbols share the permanent pool. Restore the symbol stack at scope exit. */
typedef struct Type Type;
typedef struct Sym Sym;
typedef struct Node Node;
struct Type
{
  int k;
  int sz;
  int al;
  int u;
  Type *base;
  Sym *fields;
  Node *bound;
};
struct Sym
{
  char *name;
  int k;
  Type *ty;
  int off;
  int bit;
  int width;
  long v;
  Sym *next;
  Sym *prev;
  int hash;
  int init;
};
struct Node
{
  char *op;
  Type *ty;
  Node *a;
  Node *b;
  Node *c;
  Node *next;
  long v;
  Sym *s;
};
enum
{
  INT = 1,
  PTR,
  ARR,
  FUN,
  REC,
  FP,
  VOID
};
enum
{
  TYPEDEF = 1,
  TAG,
  CONST,
  GLOBAL,
  LOCAL,
  FIELD,
  PARAM
};
static Type *ti;
static Type *tu;
static Type *tl;
static Type *tul;
static Type *tc;
static Type *tv;
static Type *td;
static Sym *table[8192];
static Sym *top;
static int hash(char *s, int tag)
{
  unsigned int h = tag;
  while (*s)
  {
    h = (h * 31) + (*s);
    s = s + 1;
  }

  return h & 8191;
}

static Sym *lookup(char *s, int tag)
{
  Sym *p = table[hash(s, tag)];
  while (p)
  {
    if (((p->k == TAG) == tag) && eq(s, p->name))
      return p;
    p = p->next;
  }

  return 0;
}

static Sym *symbol(char *name, int k, Type *t)
{
  Sym *p = (Sym *) alloc(sizeof(Sym));
  p->name = name;
  p->k = k;
  p->ty = t;
  return p;
}

static void bind(Sym *p)
{
  int h = hash(p->name, p->k == TAG);
  p->hash = h;
  p->next = table[h];
  table[h] = p;
  p->prev = top;
  top = p;
}

static void restore(Sym *save)
{
  while (top != save)
  {
    table[top->hash] = top->next;
    top = top->prev;
  }
}

static Type *type(int k, int size, int u, Type *base)
{
  Type *t = (Type *) alloc(sizeof(Type));
  t->k = k;
  t->sz = size;
  t->al = (size) ? (size) : (1);
  t->u = u;
  t->base = base;
  return t;
}

static Type *ptr(Type *t)
{
  return type(PTR, 8, 1, t);
}

static Type *array(Type *t, int n)
{
  Type *a;
  if (((n < 0) || (n > CAP)) || (t->sz > (CAP / (n + 1))))
    limit();
  a = type(ARR, t->sz * n, 1, t);
  a->al = t->al;
  return a;
}

static Type *decay(Type *t)
{
  if (t->k == ARR)
    return ptr(t->base);
  if (t->k == FUN)
    return ptr(t);
  return t;
}

static Type *common(Type *a, Type *b)
{
  a = decay(a);
  b = decay(b);
  if (a->k == PTR)
    return a;
  if (b->k == PTR)
    return b;
  if ((a->k == FP) || (b->k == FP))
  {
    if (a->k != FP)
      return b;
    if (b->k != FP)
      return a;
    return (a->sz > b->sz) ? (a) : (b);
  }
  if (a->sz < 4)
    a = ti;
  if (b->sz < 4)
    b = ti;
  if (a->sz != b->sz)
    return (a->sz > b->sz) ? (a) : (b);
  return (a->u) ? (a) : (b);
}

static int st;
static int ext;
static int alias;
static Node *expr(int min);
static long constant(Node *n);
static Type *spec(void);
static Type *decl(Type *base, char **name);
static Type *suffix(Type *base)
{
  if (eat("["))
  {
    int n = 0;
    if (!is("]"))
    {
      Node *e = expr(2);
      if ((fn && eq(e->op, "var")) && (e->s->k == LOCAL))
      {
        Type *a = array(base, 0);
        a->bound = e;
        need("]");
        return a;
      }
      n = constant(e);
    }
    need("]");
    return array(suffix(base), n);
  }
  if (eat("("))
  {
    Type *f = type(FUN, 1, 0, base);
    Sym *last = 0;
    if (is("void") && eq(tokens[pos + 1], ")"))
      take();
    if (!eat(")"))
    {
      for (;;)
      {
        char *nm = 0;
        Type *t;
        Sym *p;
        if (eat("..."))
        {
          f->u = 1;
          break;
        }
        t = spec();
        if (!t)
          fail("parameter type");
        t = decay(decl(t, &nm));
        p = symbol(nm, PARAM, t);
        if (last)
          last->next = p;
        else
          f->fields = p;
        last = p;
        if (!eat(","))
          break;
      }

      need(")");
    }
    return f;
  }
  return base;
}

/* The hole in a parenthesized declarator is completed after its suffix. */
static Type *decl(Type *b, char **name)
{
  while (eat("*"))
  {
    b = ptr(b);
    while ((eat("const") || eat("volatile")) || eat("restrict"))
    {
    }

  }

  if (eat("("))
  {
    Type *hole = type(0, 0, 0, 0);
    Type *t = decl(hole, name);
    Type *end;
    need(")");
    end = suffix(b);
    hole->k = end->k;
    hole->base = end->base;
    hole->fields = end->fields;
    hole->al = end->al;
    hole->sz = end->sz;
    hole->u = end->u;
    return t;
  }
  if (alpha(*now()))
    *name = take();
  return suffix(b);
}

static Type *record(int un)
{
  char *nm = 0;
  Sym *tag = 0;
  Type *r;
  Sym *tail = 0;
  int sz = 0;
  int bits = 0;
  if (alpha(*now()))
  {
    nm = take();
    tag = lookup(nm, 1);
  }
  if (tag)
    r = tag->ty;
  else
  {
    r = type(REC, 0, 0, 0);
    if (nm)
      bind(symbol(nm, TAG, r));
  }
  if (!eat("{"))
    return r;
  while (!eat("}"))
  {
    Type *b = spec();
    if (!b)
      fail("field type");
    do
    {
      char *name = 0;
      Type *t = decl(b, &name);
      Sym *f = symbol(name, FIELD, t);
      if (t->al > r->al)
        r->al = t->al;
      if (eat(":"))
      {
        int w = constant(expr(2));
        if (((w <= 0) || (w > (t->sz * 8))) || (w > 31))
          fail("bit width");
        if ((!bits) || ((bits + w) > (t->sz * 8)))
        {
          sz = align(sz, t->al) + t->sz;
          bits = 0;
        }
        f->off = sz - t->sz;
        f->width = w;
        f->bit = bits;
        bits = bits + w;
      }
      else
      {
        bits = 0;
        if (un)
        {
          if (sz < t->sz)
            sz = t->sz;
        }
        else
        {
          f->off = align(sz, t->al);
          sz = f->off + t->sz;
        }
      }
      if (tail)
        tail->next = f;
      else
        r->fields = f;
      tail = f;
    }
    while (eat(","));
    need(";");
  }

  r->sz = align(sz, r->al);
  return r;
}

static Type *spec(void)
{
  int u = 0;
  int sz = 0;
  int fp = 0;
  Type *t = 0;
  for (;;)
  {
    if (eat("static"))
      st = 1;
    else
      if (eat("extern"))
      ext = 1;
    else
      if (eat("typedef"))
      alias = 1;
    else
      if (((eat("inline") || eat("const")) || eat("register")) || eat("volatile"))
    {
    }
    else
      if (eat("__attribute__"))
    {
      need("(");
      need("(");
      need("noreturn");
      need(")");
      need(")");
    }
    else
      if (eat("void"))
      t = tv;
    else
      if (eat("char"))
      sz = 1;
    else
      if (eat("short"))
      sz = 2;
    else
      if (eat("long"))
      sz = 8;
    else
      if (eat("unsigned"))
    {
      u = 1;
      if (!sz)
        sz = 4;
    }
    else
      if (eat("int") || eat("signed"))
    {
      if (!sz)
        sz = 4;
    }
    else
      if (eat("float"))
      fp = 4;
    else
      if (eat("double"))
      fp = (sz == 8) ? (16) : (8);
    else
      if (eat("struct"))
      t = record(0);
    else
      if (eat("union"))
      t = record(1);
    else
      if (eat("enum"))
    {
      long v = 0;
      if (alpha(*now()))
        take();
      if (eat("{"))
      {
        while (!eat("}"))
        {
          Sym *e = symbol(ident(), CONST, ti);
          if (eat("="))
            v = constant(expr(2));
          e->v = v;
          bind(e);
          v = v + 1;
          if (!eat(","))
          {
            need("}");
            break;
          }
        }

      }
      t = ti;
    }
    else
    {
      Sym *a = lookup(now(), 0);
      if (((((!t) && (!sz)) && (!fp)) && a) && (a->k == TYPEDEF))
      {
        t = a->ty;
        take();
      }
      else
        break;
    }
  }

  if (fp)
    return type(FP, fp, 0, 0);
  if (sz)
    return type(INT, sz, u, 0);
  return t;
}

/* Expression storage can be reused after each top-level declaration. */
static Node *node(char *op, Node *a, Node *b, Type *ty)
{
  Node *n;
  if (nn > (CAP - ((int) (sizeof(Node)))))
    limit();
  n = (Node *) (nodes + nn);
  nn = nn + (sizeof(Node));
  n->op = op;
  n->a = a;
  n->b = b;
  n->ty = ty;
  n->v = 0;
  n->s = 0;
  n->c = 0;
  n->next = 0;
  return n;
}

static Node *lit(long v)
{
  Node *n = node("#", 0, 0, ti);
  n->v = v;
  return n;
}

static char *strcur;
static int unescape(void)
{
  int c = *strcur;
  strcur = strcur + 1;
  if (c != 92)
    return c;
  c = *strcur;
  strcur = strcur + 1;
  if (c == 110)
    return 10;
  if (c == 116)
    return 9;
  if (c == 114)
    return 13;
  if (c == 118)
    return 11;
  if (c == 102)
    return 12;
  if (c == 98)
    return 8;
  if (c == 97)
    return 7;
  if (c == 120)
  {
    int v = 0;
    while (hex(*strcur) < 16)
    {
      v = (v * 16) + hex(*strcur);
      strcur = strcur + 1;
    }

    return v;
  }
  if ((c >= 48) && (c <= 55))
  {
    int v = c - 48;
    int i = 0;
    while ((i < 2) && (hex(*strcur) < 8))
    {
      v = (v * 8) + hex(*strcur);
      strcur = strcur + 1;
      i = i + 1;
    }

    return v;
  }
  return c;
}

static int string(int max)
{
  int n = 0;
  while ((*now()) == 34)
  {
    strcur = take() + 1;
    while ((*strcur) != 34)
    {
      if (max && (n == max))
        fail("string too long");
      ins(".byte ", unescape() & 255);
      n = n + 1;
    }

  }

  if ((!max) || (n < max))
  {
    emit(".byte 0");
    n = n + 1;
  }
  return n;
}

static Node *field(Node *a, Type *t, char *s, int off)
{
  Sym *f = t->fields;
  while (f)
  {
    if (eq(f->name, s))
    {
      Node *n = node("field", a, 0, f->ty);
      n->v = off + f->off;
      n->s = f;
      return n;
    }
    if ((!f->name) && (f->ty->k == REC))
    {
      Node *b = field(a, f->ty, s, off + f->off);
      if (b)
        return b;
    }
    f = f->next;
  }

  return 0;
}

static Node *unary(void);
static Node *binary(char *op, Node *a, Node *b)
{
  Type *t = common(a->ty, b->ty);
  if ((eq(op, "-") && (decay(a->ty)->k == PTR)) && (decay(b->ty)->k == PTR))
    t = tl;
  if (eq(op, "<<") || eq(op, ">>"))
    t = common(a->ty, ti);
  if (eq(op, ","))
    t = b->ty;
  if (((((((eq(op, "==") || eq(op, "!=")) || eq(op, "<")) || eq(op, ">")) || eq(op, "<=")) || eq(op, ">=")) || eq(op, "&&")) || eq(op, "||"))
    t = ti;
  return node(op, a, b, t);
}

static Node *primary(void)
{
  char *s = now();
  Node *n;
  if (eat("("))
  {
    n = expr(1);
    need(")");
    return n;
  }
  if ((*s) == 39)
  {
    strcur = take() + 1;
    n = lit(unescape());
    if ((*strcur) != 39)
      fail("multi-character literal");
    return n;
  }
  if ((*s) == 34)
  {
    int id = fresh();
    emit(".pushsection .rodata");
    label(id);
    n = node("string", 0, 0, array(tc, string(CAP)));
    n->v = id;
    emit(".popsection");
    return n;
  }
  if (digit(*s))
  {
    int base = 10;
    int u = 0;
    int l = 0;
    U v = 0;
    take();
    if (has(s, 46))
    {
      int id = fresh();
      emit(".pushsection .rodata");
      label(id);
      out(".double ");
      emit(s);
      emit(".popsection");
      n = node("real", 0, 0, td);
      n->v = id;
      return n;
    }
    if (s[0] == 48)
    {
      base = 8;
      if ((s[1] | 32) == 120)
      {
        s = s + 2;
        base = 16;
      }
    }
    while (hex(*s) < base)
    {
      v = (v * base) + hex(*s);
      s = s + 1;
    }

    while (*s)
    {
      if (((*s) | 32) == 117)
        u = 1;
      else
        if (((*s) | 32) == 108)
        l = 1;
      else
        fail("literal");
      s = s + 1;
    }

    if ((v > 4294967295UL) || (((base == 10) && (!u)) && (v > 2147483647UL)))
      l = 1;
    if ((!l) && (v > 2147483647UL))
      u = 1;
    n = lit(v);
    if (l)
      n->ty = (u) ? (tul) : (tl);
    else
      if (u)
      n->ty = tu;
    return n;
  }
  s = ident();
  {
    Sym *p = lookup(s, 0);
    if (!p)
    {
      msg(s);
      fail(" undeclared identifier");
    }
    if (p->k == CONST)
      return lit(p->v);
    n = node("var", 0, 0, p->ty);
    n->s = p;
    return n;
  }
}

static Node *post(void)
{
  Node *a = primary();
  for (;;)
  {
    if (eat("["))
    {
      Node *idx = expr(1);
      Node *sum = binary("+", a, idx);
      need("]");
      if (!sum->ty->base)
        fail("subscript");
      a = node("deref", sum, 0, sum->ty->base);
    }
    else
      if (is(".") || is("->"))
    {
      char *name;
      if (eat("->"))
      {
        Type *t = a->ty->base;
        if (!t)
          fail("indirection");
        a = node("deref", a, 0, t);
      }
      else
        need(".");
      name = ident();
      a = field(a, a->ty, name, 0);
      if (!a)
      {
        msg(name);
        fail(" bad member");
      }
    }
    else
      if (eat("("))
    {
      Type *f = decay(a->ty)->base;
      Node *tail = 0;
      int k = 0;
      if ((!f) || (f->k != FUN))
        fail("not callable");
      a = node("call", a, 0, f->base);
      if (!eat(")"))
      {
        do
        {
          Node *arg = expr(2);
          if (tail)
            tail->next = arg;
          else
            a->b = arg;
          tail = arg;
          k = k + 1;
          if (k > 32)
            limit();
        }
        while (eat(","));
        need(")");
      }
      a->v = k;
    }
    else
      if (is("++") || is("--"))
    {
      a = node((eat("++")) ? ("post+") : ("post-"), a, 0, a->ty);
      if (eq(a->op, "post-"))
        need("--");
    }
    else
      return a;
  }

  return a;
}

static Node *unary(void)
{
  char *op = now();
  Node *a;
  int size = eat("sizeof");
  if (is("("))
  {
    Type *t;
    take();
    t = spec();
    if (t)
    {
      char *nm = 0;
      t = decl(t, &nm);
      need(")");
      if (size)
        return lit(t->sz);
      return node("cast", unary(), 0, t);
    }
    pos = pos - 1;
  }
  if (size)
  {
    a = unary();
    return lit(a->ty->sz);
  }
  if (eat("&"))
  {
    a = unary();
    return node("address", a, 0, ptr(a->ty));
  }
  if (eat("*"))
  {
    a = unary();
    if (!decay(a->ty)->base)
      fail("bad dereference");
    return node("deref", a, 0, decay(a->ty)->base);
  }
  if (eat("++") || eat("--"))
  {
    a = unary();
    return node(op, a, 0, a->ty);
  }
  if (eat("!"))
    return node(op, unary(), 0, ti);
  if ((eat("-") || eat("+")) || eat("~"))
  {
    a = unary();
    return node(op, a, 0, common(a->ty, ti));
  }
  return post();
}

static int prec(char *s)
{
  if (eq(s, ","))
    return 1;
  if (eq(s, "?"))
    return 3;
  if (eq(s, "||"))
    return 4;
  if (eq(s, "&&"))
    return 5;
  if (eq(s, "|"))
    return 6;
  if (eq(s, "^"))
    return 7;
  if (eq(s, "&"))
    return 8;
  if (eq(s, "==") || eq(s, "!="))
    return 9;
  if (((eq(s, ">=") || eq(s, "<=")) || eq(s, ">")) || eq(s, "<"))
    return 10;
  if (eq(s, "<<") || eq(s, ">>"))
    return 11;
  if (eq(s, "+") || eq(s, "-"))
    return 12;
  if ((eq(s, "*") || eq(s, "/")) || eq(s, "%"))
    return 13;
  if (((*s) == 61) || (has("+-*/%&^|<>", *s) && ((s[1] == 61) || (s[1] && (s[2] == 61)))))
    return 2;
  return 0;
}

static Node *expr(int min)
{
  Node *a = unary();
  for (;;)
  {
    int p = prec(now());
    char *op;
    Node *b;
    if (p < min)
      return a;
    op = take();
    if (p == 3)
    {
      Node *c;
      b = expr(1);
      need(":");
      c = expr(3);
      a = node("?", a, b, common(b->ty, c->ty));
      a->c = c;
    }
    else
      if (p == 2)
    {
      b = expr(2);
      a = node(op, a, b, a->ty);
    }
    else
    {
      b = expr(p + 1);
      a = binary(op, a, b);
    }
  }
}

static long constant(Node *n)
{
  char *o = n->op;
  long x;
  long y;
  if (eq(o, "#"))
    return n->v;
  if (!n->a)
    fail("constant required");
  x = constant(n->a);
  if (eq(o, "field"))
    return x + n->v;
  if ((eq(o, "address") || eq(o, "deref")) || eq(o, "cast"))
    return x;
  if (eq(o, "?"))
    return (x) ? (constant(n->b)) : (constant(n->c));
  if (eq(o, "~"))
    return ~x;
  if (eq(o, "!"))
    return !x;
  if (!n->b)
    return (eq(o, "-")) ? (-x) : (x);
  y = constant(n->b);
  if (eq(o, "+"))
    return x + y;
  if (eq(o, "-"))
    return x - y;
  if (eq(o, "*"))
    return x * y;
  if (eq(o, "/") && y)
    return x / y;
  if (eq(o, "%") && y)
    return x % y;
  if (eq(o, "|"))
    return x | y;
  if (eq(o, "&"))
    return x & y;
  if (eq(o, "^"))
    return x ^ y;
  if (eq(o, "<<"))
    return x << y;
  if (eq(o, ">>"))
    return x >> y;
  if (eq(o, "=="))
    return x == y;
  if (eq(o, "!="))
    return x != y;
  if (eq(o, ">"))
    return x > y;
  if (eq(o, "<"))
    return x < y;
  if (eq(o, ">="))
    return x >= y;
  if (eq(o, "<="))
    return x <= y;
  fail("constant operator");
  return 0;
}

/* SysV integer registers and x87 floating-point temporaries. Values use RAX or ST(0). */
static char *regs[6];
static int named;
static void gen(Node *n);
static void ref(Sym *s)
{
  if (s->off)
  {
    out(".L");
    num(s->off);
  }
  else
    out(s->name);
}

static void address(Node *n)
{
  if (eq(n->op, "var"))
  {
    if (n->s->k == LOCAL)
    {
      out("lea rax,[rbp-");
      num(n->s->off);
      emit("]");
    }
    else
    {
      out("lea rax,[rip+");
      ref(n->s);
      emit("]");
    }
  }
  else
    if (eq(n->op, "deref"))
    gen(n->a);
  else
    if (eq(n->op, "field"))
  {
    gen(n->a);
    if (n->v)
      ins("add rax,", n->v);
  }
  else
    if (eq(n->op, "string"))
  {
    out("lea rax,[rip+.L");
    num(n->v);
    emit("]");
  }
  else
    fail("address");
}

static void push(void)
{
  emit("push rax");
  depth = depth + 8;
}

static void pop(char *r)
{
  out("pop ");
  emit(r);
  depth = depth - 8;
}

static void norm(Type *t)
{
  if (t->k != INT)
    return;
  if (t->sz == 1)
    emit((t->u) ? ("movzx eax,al") : ("movsx rax,al"));
  if (t->sz == 2)
    emit((t->u) ? ("movzx eax,ax") : ("movsx rax,ax"));
  if (t->sz == 4)
    emit((t->u) ? ("mov eax,eax") : ("movsxd rax,eax"));
}

static void cvt(Type *f, Type *t)
{
  if ((f->k == FP) && (t->k == VOID))
  {
    emit("fstp st(0)");
    return;
  }
  if ((f->k == FP) && (t->k != FP))
    emit("fisttp QWORD PTR [rsp-8]\nmov rax,[rsp-8]");
  if ((f->k != FP) && (t->k == FP))
    emit("mov [rsp-8],rax\nfild QWORD PTR [rsp-8]");
  norm(t);
}

static void loadval(Node *n)
{
  Type *t = n->ty;
  if (((t->k == ARR) || (t->k == FUN)) || (t->k == REC))
    return;
  if (t->k == FP)
  {
    if (t->sz == 16)
      emit("fld TBYTE PTR [rax]");
    else
      emit((t->sz == 8) ? ("fld QWORD PTR [rax]") : ("fld DWORD PTR [rax]"));
    return;
  }
  if (t->sz == 8)
    emit("mov rax,[rax]");
  if (t->sz == 4)
    emit((t->u) ? ("mov eax,[rax]") : ("movsxd rax,DWORD PTR [rax]"));
  if (t->sz == 2)
    emit((t->u) ? ("movzx eax,WORD PTR [rax]") : ("movsx rax,WORD PTR [rax]"));
  if (t->sz == 1)
    emit((t->u) ? ("movzx eax,BYTE PTR [rax]") : ("movsx rax,BYTE PTR [rax]"));
  if (n->s && n->s->width)
  {
    ins("shr rax,", n->s->bit);
    ins("and eax,", (1 << n->s->width) - 1);
  }
}

static void storeval(Node *n)
{
  Type *t = n->ty;
  if (t->k == REC)
  {
    emit("mov rsi,rax\nmov rdi,rcx\nmov rax,rcx");
    ins("mov ecx,", t->sz);
    emit("rep movsb");
    return;
  }
  if (t->k == FP)
  {
    if (t->sz == 16)
      emit("fld st(0)\nfstp TBYTE PTR [rcx]");
    else
      emit((t->sz == 8) ? ("fst QWORD PTR [rcx]") : ("fst DWORD PTR [rcx]"));
    return;
  }
  if (n->s && n->s->width)
  {
    long mask = (1L << n->s->width) - 1;
    ins("and eax,", mask);
    emit("mov rdx,rax");
    ins("shl rdx,", n->s->bit);
    emit((t->sz == 2) ? ("movzx esi,WORD PTR [rcx]") : ("mov esi,[rcx]"));
    ins("and rsi,", ~(mask << n->s->bit));
    emit("or rsi,rdx");
    emit((t->sz == 2) ? ("mov [rcx],si") : ("mov [rcx],esi"));
    return;
  }
  if (t->sz == 1)
    emit("mov [rcx],al");
  else
    if (t->sz == 2)
    emit("mov [rcx],ax");
  else
    if (t->sz == 4)
    emit("mov [rcx],eax");
  else
    if (t->sz == 8)
    emit("mov [rcx],rax");
  else
    fail("unsupported store");
}

static void discard(Type *t)
{
  if (t->k == FP)
    emit("fstp st(0)");
}

static void truth(Type *t)
{
  if (t->k == FP)
    emit("fldz\nfucomip st,st(1)\nfstp st(0)\nsetne al\nmovzx eax,al");
  emit("test rax,rax");
}

/* Stage argument values in reverse order. Keep RSP aligned across nested calls. */
static void callfn(Node *n)
{
  Node *args[32];
  int fl[32];
  Node *arg = n->b;
  int i = 0;
  int g = 0;
  int x = 0;
  int pad;
  int stack;
  if (n->a->s && eq(n->a->s->name, "__puppy_va"))
  {
    if (n->v != 1)
      fail("expected va_list");
    gen(arg);
    out("mov DWORD PTR [rax],");
    num(named * 8);
    emit("\nmov DWORD PTR [rax+4],48\nlea rcx,[rbp+16]\nmov [rax+8],rcx\nlea rcx,[rbp-176]\nmov [rax+16],rcx");
    return;
  }
  while (arg)
  {
    args[i] = arg;
    fl[i] = arg->ty->k == FP;
    if (fl[i] && (g > 6))
      fail("mixed stack FP");
    if (fl[i])
      x = x + 1;
    else
      g = g + 1;
    i = i + 1;
    arg = arg->next;
  }

  stack = (g > 6) ? ((g - 6) * 8) : (0);
  pad = (depth + stack) & 15;
  if (pad)
  {
    emit("sub rsp,8");
    depth = depth + 8;
  }
  while (i)
  {
    i = i - 1;
    arg = args[i];
    gen(arg);
    if (fl[i])
    {
      emit("sub rsp,8\nfstp QWORD PTR [rsp]");
      depth = depth + 8;
    }
    else
      push();
  }

  gen(n->a);
  emit("mov r11,rax");
  g = 0;
  x = 0;
  for (i = 0; i < n->v; i = i + 1)
  {
    if (fl[i])
    {
      if (x >= 8)
        fail("too many FP args");
      out("movq xmm");
      num(x);
      emit(",QWORD PTR [rsp]\nadd rsp,8");
      depth = depth - 8;
      x = x + 1;
    }
    else
      if (g < 6)
    {
      pop(regs[g]);
      g = g + 1;
    }
  }

  ins("mov eax,", x);
  emit("call r11");
  if (stack + pad)
  {
    ins("add rsp,", stack + pad);
    depth = (depth - stack) - pad;
  }
  norm(n->ty);
  if ((n->ty->k == FP) && (n->ty->sz < 16))
  {
    emit("movq [rsp-8],xmm0");
    emit((n->ty->sz == 4) ? ("fld DWORD PTR [rsp-8]") : ("fld QWORD PTR [rsp-8]"));
  }
}

static void compare(char *op, int u)
{
  if (eq(op, "=="))
    emit("sete al");
  else
    if (eq(op, "!="))
    emit("setne al");
  else
    if (eq(op, "<"))
    emit((u) ? ("setb al") : ("setl al"));
  else
    if (eq(op, ">"))
    emit((u) ? ("seta al") : ("setg al"));
  else
    if (eq(op, "<="))
    emit((u) ? ("setbe al") : ("setle al"));
  else
    if (eq(op, ">="))
    emit((u) ? ("setae al") : ("setge al"));
  else
    fail("binary operator");
  emit("movzx eax,al");
}

static int stride(Type *t)
{
  if (t->base && t->base->sz)
    return t->base->sz;
  return 1;
}

static void operation(char *o, Type *a, Node *b)
{
  Type *r = decay(b->ty);
  Type *t = common(a, r);
  int u = t->u;
  if (t->k == FP)
  {
    cvt(a, t);
    gen(b);
    cvt(r, t);
    if (eq(o, "+"))
      emit("faddp");
    else
      if (eq(o, "-"))
      emit("fsubp");
    else
      if (eq(o, "*"))
      emit("fmulp");
    else
      if (eq(o, "/"))
      emit("fdivp");
    else
    {
      emit("fxch\nfucomip st,st(1)\nfstp st(0)");
      compare(o, 1);
    }
    return;
  }
  norm(t);
  push();
  gen(b);
  norm(t);
  if (eq(o, "+") || eq(o, "-"))
  {
    if ((a->k == PTR) && (r->k != PTR))
      ins("imul rax,", stride(a));
    pop("rcx");
    if ((a->k != PTR) && (r->k == PTR))
      ins("imul rcx,", stride(r));
    if (eq(o, "+"))
      emit("add rax,rcx");
    else
    {
      emit("sub rcx,rax\nmov rax,rcx");
      if ((a->k == PTR) && (r->k == PTR))
      {
        ins("mov rcx,", stride(a));
        emit("cqo\nidiv rcx");
      }
    }
    return;
  }
  emit("mov rcx,rax");
  pop("rax");
  if (eq(o, "*"))
    emit("imul rax,rcx");
  else
    if (eq(o, "/") || eq(o, "%"))
  {
    emit((u) ? ("xor edx,edx\ndiv rcx") : ("cqo\nidiv rcx"));
    if (eq(o, "%"))
      emit("mov rax,rdx");
  }
  else
    if (eq(o, "&"))
    emit("and rax,rcx");
  else
    if (eq(o, "|"))
    emit("or rax,rcx");
  else
    if (eq(o, "^"))
    emit("xor rax,rcx");
  else
    if (eq(o, "<<"))
    emit("shl rax,cl");
  else
    if (eq(o, ">>"))
    emit((a->u) ? ("shr rax,cl") : ("sar rax,cl"));
  else
  {
    emit("cmp rax,rcx");
    compare(o, u);
  }
}

static void gen(Node *n)
{
  char *o = n->op;
  Node *a = n->a;
  Node *b = n->b;
  Type *t = n->ty;
  if (eq(o, "#"))
  {
    ins("mov rax,", n->v);
    return;
  }
  if (eq(o, "real"))
  {
    out("fld QWORD PTR [rip+.L");
    num(n->v);
    emit("]");
    return;
  }
  if (((eq(o, "var") || eq(o, "field")) || eq(o, "string")) || eq(o, "deref"))
  {
    address(n);
    loadval(n);
    return;
  }
  if (eq(o, "address"))
  {
    address(a);
    return;
  }
  if (eq(o, "cast"))
  {
    gen(a);
    cvt(a->ty, t);
    return;
  }
  if (eq(o, "call"))
  {
    callfn(n);
    return;
  }
  if (eq(o, "?"))
  {
    int l = fresh();
    int end = fresh();
    gen(a);
    truth(a->ty);
    ins("jz .L", l);
    gen(b);
    cvt(b->ty, t);
    ins("jmp .L", end);
    label(l);
    gen(n->c);
    cvt(n->c->ty, t);
    label(end);
    return;
  }
  if (eq(o, "&&") || eq(o, "||"))
  {
    int l = fresh();
    gen(a);
    truth(a->ty);
    ins((eq(o, "&&")) ? ("jz .L") : ("jnz .L"), l);
    gen(b);
    truth(b->ty);
    label(l);
    emit("setne al\nmovzx eax,al");
    return;
  }
  if (((eq(o, "++") || eq(o, "--")) || eq(o, "post+")) || eq(o, "post-"))
  {
    address(a);
    push();
    loadval(a);
    if ((*o) == 112)
      emit("mov r8,rax");
    ins((has(o, 43)) ? ("add rax,") : ("sub rax,"), stride(t));
    norm(t);
    pop("rcx");
    storeval(a);
    if ((*o) == 112)
      emit("mov rax,r8");
    return;
  }
  if (prec(o) == 2)
  {
    address(a);
    push();
    if (eq(o, "="))
    {
      gen(b);
      cvt(b->ty, t);
    }
    else
    {
      loadval(a);
      operation(copy(o, len(o) - 1), t, b);
      norm(t);
    }
    pop("rcx");
    storeval(a);
    return;
  }
  gen(a);
  if (!b)
  {
    if (eq(o, "!"))
    {
      truth(a->ty);
      emit("sete al\nmovzx eax,al");
    }
    if (eq(o, "-"))
      emit((t->k == FP) ? ("fchs") : ("neg rax"));
    if (eq(o, "~"))
      emit("not rax");
  }
  else
    if (eq(o, ","))
  {
    discard(a->ty);
    gen(b);
  }
  else
    operation(o, decay(a->ty), b);
  norm(t);
}

static void pad(int bytes)
{
  if (bytes < 0)
    fail("initializer exceeds object");
  if (bytes)
    ins(".zero ", bytes);
}

/* Emit static initializers in declaration order including layout padding. */
static void init(Type *t)
{
  int n = 0;
  if ((t->k == ARR) && ((*now()) == 34))
  {
    n = string(t->sz);
  }
  else
    if ((t->k == ARR) || (t->k == REC))
  {
    Sym *f = t->fields;
    need("{");
    while (!eat("}"))
    {
      if (t->k == ARR)
      {
        init(t->base);
        n = n + t->base->sz;
      }
      else
      {
        if (!f)
          fail("excess field");
        pad(f->off - n);
        init(f->ty);
        n = f->off + f->ty->sz;
        f = f->next;
      }
      if (!eat(","))
      {
        need("}");
        break;
      }
    }

  }
  else
  {
    Node *e = expr(2);
    if (eq(e->op, "string"))
      ins(".quad .L", e->v);
    else
      if (eq(e->op, "var") && (e->ty->k == FUN))
    {
      out(".quad ");
      ref(e->s);
      put(10);
    }
    else
    {
      long v = constant(e);
      if (t->sz == 1)
        ins(".byte ", v & 255);
      else
        if (t->sz == 2)
        ins(".short ", v & 65535);
      else
        if (t->sz == 4)
        ins(".long ", v & 4294967295UL);
      else
        ins(".quad ", v);
    }
    return;
  }
  if (!t->sz)
    t->sz = n;
  pad(t->sz - n);
}

static void statement(void);
static void block(void)
{
  Sym *save = top;
  while (!eat("}"))
    statement();

  restore(save);
}

static int slot(int size)
{
  frame = align(frame + size, 16);
  if (frame > 1048576)
    limit();
  return frame;
}

static Type *returns;
/* Reserve room for register spills, then resolve the frame size after the body. */
static void function(Sym *s, Type *t)
{
  Sym *p = t->fields;
  Sym *save = top;
  int i = 0;
  fn = fresh();
  frame = 176;
  depth = 0;
  named = 0;
  retlab = fresh();
  returns = t->base;
  emit(".text");
  out(".globl ");
  emit(s->name);
  out(s->name);
  emit(":\npush rbp\nmov rbp,rsp");
  ins("sub rsp, OFFSET FLAT:.FS", fn);
  if (t->u)
  {
    for (i = 0; i < 6; i = i + 1)
    {
      out("mov [rbp-");
      num(176 - (8 * i));
      out("],");
      emit(regs[i]);
    }

    for (i = 0; i < 8; i = i + 1)
    {
      out("movaps [rbp-");
      num(128 - (16 * i));
      out("],xmm");
      num(i);
      put(10);
    }

  }
  i = 0;
  while (p)
  {
    Sym *v = symbol(p->name, LOCAL, p->ty);
    if (!v->name)
      fail("missing parameter name");
    v->off = slot(8);
    bind(v);
    if (v->ty->k == FP)
    {
      if (i)
        fail("FP ABI");
      emit("movq rax,xmm0");
    }
    else
      if (i < 6)
    {
      out("mov rax,");
      emit(regs[i]);
    }
    else
    {
      out("mov rax,[rbp+");
      num(16 + (8 * (i - 6)));
      emit("]");
    }
    out("mov [rbp-");
    num(v->off);
    emit("],rax");
    p = p->next;
    i = i + 1;
  }

  named = i;
  block();
  emit("xor eax,eax");
  label(retlab);
  emit("leave\nret");
  out(".set .FS");
  num(fn);
  ins(",", frame);
  if (depth)
    fail("unbalanced stack");
  restore(save);
  fn = 0;
}

static void declaration(Type *base)
{
  int istype = alias;
  int external = ext;
  int stat = st;
  if (eat(";"))
    return;
  do
  {
    char *name = 0;
    Type *t = decl(base, &name);
    Sym *s;
    if (!name)
      fail("expected declarator");
    if (istype)
    {
      bind(symbol(name, TYPEDEF, t));
      continue;
    }
    if (t->bound)
    {
      if (((!fn) || (t->base->sz != 1)) || stat)
        fail("unsupported VLA");
      s = symbol(name, LOCAL, ptr(t->base));
      s->off = slot(8);
      bind(s);
      gen(t->bound);
      emit("cmp rax,1048576\njbe 1f\nmov edi,3\ncall exit\n1: add rax,15\nand rax,-16\nsub rsp,rax");
      out("mov [rbp-");
      num(s->off);
      emit("],rsp");
    }
    else
      if ((((fn && (!external)) && (!stat)) && (t->k != FUN)) && (!(((t->k == ARR) && (t->sz == 0)) && is("="))))
    {
      s = symbol(name, LOCAL, t);
      s->off = slot(t->sz);
      bind(s);
      if (eat("="))
      {
        Node *var = node("var", 0, 0, t);
        var->s = s;
        if (eat("{"))
        {
          need("0");
          need("}");
          address(var);
          emit("mov rdi,rax\nxor eax,eax");
          ins("mov ecx,", t->sz);
          emit("rep stosb");
        }
        else
        {
          Node *e = expr(2);
          address(var);
          push();
          gen(e);
          cvt(e->ty, t);
          pop("rcx");
          storeval(var);
          discard(t);
        }
      }
    }
    else
    {
      s = lookup(name, 0);
      if (((!s) || (s->k != GLOBAL)) || fn)
      {
        s = symbol(name, GLOBAL, t);
        if (((fn || stat) && (t->k != FUN)) && (!external))
          s->off = fresh();
        bind(s);
      }
      s->ty = t;
      if ((t->k == FUN) && eat("{"))
      {
        function(s, t);
        return;
      }
      if ((t->k == FUN) || external)
        continue;
      if (eat("="))
      {
        emit(".pushsection .data\n.balign 16");
        ref(s);
        emit(":");
        init(t);
        emit(".popsection");
        s->init = 1;
      }
      else
        if (!s->init)
      {
        out(".comm ");
        ref(s);
        out(",");
        num(t->sz);
        emit(",16");
        s->init = 1;
      }
    }
  }
  while (eat(","));
  need(";");
}

static int case_n;
static int defaults[64];
static int ids[2048];
static long values[2048];
static void named_label(char *name)
{
  out(".J");
  num(fn);
  put(95);
  out(name);
}

static void condition(int target)
{
  Node *n;
  need("(");
  n = expr(1);
  need(")");
  gen(n);
  truth(n->ty);
  ins("jz .L", target);
}

/* Generate local branches and defer switch dispatch until all cases are known. */
static void statement(void)
{
  int l = fresh();
  int end = fresh();
  int oldb = brk;
  int oldc = cont;
  Type *t;
  if (eat(";"))
    return;
  if (eat("{"))
  {
    block();
    return;
  }
  if (eat("return"))
  {
    if (!eat(";"))
    {
      Node *n = expr(1);
      gen(n);
      cvt(n->ty, returns);
      need(";");
    }
    ins("jmp .L", retlab);
    return;
  }
  if (eat("if"))
  {
    condition(l);
    statement();
    if (eat("else"))
    {
      ins("jmp .L", end);
      label(l);
      statement();
      label(end);
    }
    else
      label(l);
    return;
  }
  if (eat("while"))
  {
    cont = l;
    brk = end;
    label(l);
    condition(end);
    statement();
    ins("jmp .L", l);
    label(end);
    brk = oldb;
    cont = oldc;
    return;
  }
  if (eat("do"))
  {
    cont = fresh();
    brk = end;
    label(l);
    statement();
    label(cont);
    need("while");
    condition(end);
    need(";");
    ins("jmp .L", l);
    label(end);
    brk = oldb;
    cont = oldc;
    return;
  }
  if (eat("for"))
  {
    Sym *save = top;
    Node *step = 0;
    cont = fresh();
    brk = end;
    need("(");
    statement();
    label(l);
    if (!eat(";"))
    {
      Node *n = expr(1);
      gen(n);
      truth(n->ty);
      ins("jz .L", end);
      need(";");
    }
    if (!eat(")"))
    {
      step = expr(1);
      need(")");
    }
    statement();
    label(cont);
    if (step)
    {
      gen(step);
      discard(step->ty);
    }
    ins("jmp .L", l);
    label(end);
    brk = oldb;
    cont = oldc;
    restore(save);
    return;
  }
  if (eat("switch"))
  {
    int i;
    int from = case_n;
    Node *val;
    need("(");
    val = expr(1);
    need(")");
    gen(val);
    brk = end;
    sw = sw + 1;
    if (sw >= 64)
      limit();
    defaults[sw] = end;
    ins("jmp .L", l);
    statement();
    ins("jmp .L", end);
    label(l);
    for (i = from; i < case_n; i = i + 1)
    {
      ins("mov rcx,", values[i]);
      emit((val->ty->sz <= 4) ? ("cmp eax,ecx") : ("cmp rax,rcx"));
      ins("je .L", ids[i]);
    }

    ins("jmp .L", defaults[sw]);
    label(end);
    brk = oldb;
    sw = sw - 1;
    case_n = from;
    return;
  }
  if (eat("case"))
  {
    if (case_n >= 2048)
      limit();
    if (!sw)
      fail("case");
    values[case_n] = constant(expr(2));
    ids[case_n] = l;
    case_n = case_n + 1;
    need(":");
    label(l);
    return;
  }
  if (eat("default"))
  {
    need(":");
    defaults[sw] = l;
    label(l);
    return;
  }
  if (eat("break"))
  {
    if (!brk)
      fail("break");
    ins("jmp .L", brk);
    need(";");
    return;
  }
  if (eat("continue"))
  {
    if (!cont)
      fail("continue");
    ins("jmp .L", cont);
    need(";");
    return;
  }
  if (eat("goto"))
  {
    out("jmp ");
    named_label(ident());
    put(10);
    need(";");
    return;
  }
  if (alpha(*now()) && eq(tokens[pos + 1], ":"))
  {
    named_label(ident());
    need(":");
    emit(":");
    statement();
    return;
  }
  st = 0;
  ext = 0;
  alias = 0;
  t = spec();
  if (t)
    declaration(t);
  else
  {
    Node *n = expr(1);
    need(";");
    gen(n);
    discard(n->ty);
  }
}

/* Publish assembly only after the translation unit has been parsed. */
int main(void)
{
  int off = 0;
  ti = type(INT, 4, 0, 0);
  tu = type(INT, 4, 1, 0);
  tl = type(INT, 8, 0, 0);
  tul = type(INT, 8, 1, 0);
  tc = type(INT, 1, 0, 0);
  tv = type(VOID, 1, 0, 0);
  td = type(FP, 8, 0, 0);
  regs[0] = "rdi";
  regs[1] = "rsi";
  regs[2] = "rdx";
  regs[3] = "rcx";
  regs[4] = "r8";
  regs[5] = "r9";
  lex();
  emit(".intel_syntax noprefix");
  while (pos < nt)
  {
    Type *t;
    nn = 0;
    if (eat(";"))
      continue;
    st = 0;
    ext = 0;
    alias = 0;
    t = spec();
    if (!t)
      fail("declaration");
    declaration(t);
  }

  emit(".section .note.GNU-stack,\"\",@progbits");
  while (off < no)
  {
    long n = puppy_syscall(1, 1, (long) (output + off), no - off);
    if (n == (-4))
      continue;
    if (n <= 0)
      leave(1);
    off = off + n;
  }

  return 0;
}

