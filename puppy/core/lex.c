/* puppy/core/lex.c — deterministic C-subset lexer with rewind support.
 *
 * Apache-2.0 (Niron-Puppy). Comments, line continuations and string/char
 * escapes are handled here; macro expansion is a separate milestone.
 */
#include "puppy.h"

static const char *src;
static const char *src_file = "?";
static i64 src_len;
static i64 src_pos;
static int src_line;
static int src_col;

void lex_begin(const char *file, const char *s, i64 len) {
  src = s;
  src_file = file;
  src_len = len;
  src_pos = 0;
  src_line = 1;
  src_col = 1;
  set_loc(file, 1, 1);
}

static int at_eof(void) { return src_pos >= src_len; }

static int peek(int k) {
  if (src_pos + (i64)k >= src_len) return 0;
  return (int)(u8)src[src_pos + (i64)k];
}

static int bump(void) {
  int c;
  if (at_eof()) return 0;
  c = (int)(u8)src[src_pos];
  src_pos = src_pos + 1;
  if (c == '\n') {
    src_line = src_line + 1;
    src_col = 1;
  } else {
    src_col = src_col + 1;
  }
  return c;
}

static int is_space(int c) {
  return c == ' ' || c == '\t' || c == '\r' || c == '\n' || c == '\v' || c == '\f';
}

static int is_digit(int c) { return c >= '0' && c <= '9'; }

static int is_ident0(int c) {
  return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_';
}

static int is_ident1(int c) { return is_ident0(c) || is_digit(c); }

static int hexval(int c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

static void skip_block_comment(void) {
  for (;;) {
    if (at_eof()) {
      diag(D_SYNTAX, "unterminated block comment");
      return;
    }
    if (peek(0) == '*' && peek(1) == '/') {
      bump();
      bump();
      return;
    }
    bump();
  }
}

static void skip_line_comment(void) {
  while (!at_eof() && peek(0) != '\n') bump();
}

static void skip_trivia(void) {
  for (;;) {
    int c = peek(0);
    if (is_space(c)) {
      bump();
    } else if (c == '\\' && peek(1) == '\n') {
      bump();
      bump();
    } else if (c == '\\' && peek(1) == '\r' && peek(2) == '\n') {
      bump();
      bump();
      bump();
    } else if (c == '/' && peek(1) == '*') {
      bump();
      bump();
      skip_block_comment();
    } else if (c == '/' && peek(1) == '/') {
      bump();
      bump();
      skip_line_comment();
    } else {
      return;
    }
  }
}

static char *slice(i64 from, i64 to) {
  i64 n = to - from;
  char *p = (char *)ar_alloc(AR_TOK, (u64)n + 1);
  i64 i;
  for (i = 0; i < n; i = i + 1) p[i] = src[from + i];
  p[n] = 0;
  return p;
}

static int lex_escape(void) {
  int c = bump();
  if (c == 'n') return '\n';
  if (c == 't') return '\t';
  if (c == 'r') return '\r';
  if (c == '0') return 0;
  if (c == 'a') return 7;
  if (c == 'b') return 8;
  if (c == 'f') return 12;
  if (c == 'v') return 11;
  if (c == '\\') return '\\';
  if (c == '\'') return '\'';
  if (c == '"') return '"';
  if (c == 'x') {
    int v = 0;
    int h = hexval(peek(0));
    int k = 0;
    while (h >= 0 && k < 2) {
      v = v * 16 + h;
      bump();
      k = k + 1;
      h = hexval(peek(0));
    }
    return v;
  }
  if (c >= '0' && c <= '7') {
    int v = c - '0';
    int k = 0;
    while (k < 2 && peek(0) >= '0' && peek(0) <= '7') {
      v = v * 8 + (bump() - '0');
      k = k + 1;
    }
    return v;
  }
  return c;
}

static int is_punct(int c) {
  return c == '(' || c == ')' || c == '[' || c == ']' || c == '{' || c == '}' ||
         c == ';' || c == ',' || c == '.' || c == '?' || c == ':' ||
         c == '+' || c == '-' || c == '*' || c == '/' || c == '%' || c == '&' ||
         c == '|' || c == '^' || c == '~' || c == '!' || c == '=' || c == '<' ||
         c == '>';
}

int lex_next(Token *t) {
  int c;
  int line, col;
  i64 from;
  skip_trivia();
  line = src_line;
  col = src_col;
  from = src_pos;
  set_loc(src_file, line, col);
  t->line = line;
  t->col = col;
  t->pos = from;
  t->text = 0;
  t->len = 0;
  t->val = 0;
  if (at_eof()) {
    t->kind = L_EOF;
    return L_EOF;
  }
  c = peek(0);
  if (is_ident0(c)) {
    while (is_ident1(peek(0))) bump();
    t->kind = L_IDENT;
    t->len = (int)(src_pos - from);
    t->text = slice(from, src_pos);
    return L_IDENT;
  }
  if (is_digit(c)) {
    i64 v = 0;
    if (c == '0' && (peek(1) == 'x' || peek(1) == 'X')) {
      bump();
      bump();
      if (hexval(peek(0)) < 0) diag_exit(D_SYNTAX, "hex literal without digits", EXIT_INPUT);
      while (hexval(peek(0)) >= 0) v = v * 16 + (i64)hexval(bump());
    } else if (c == '0' && peek(1) >= '0' && peek(1) <= '7') {
      bump();
      while (peek(0) >= '0' && peek(0) <= '7') v = v * 8 + (i64)(bump() - '0');
    } else {
      while (is_digit(peek(0))) v = v * 10 + (i64)(bump() - '0');
    }
    while (peek(0) == 'u' || peek(0) == 'U' || peek(0) == 'l' || peek(0) == 'L') bump();
    t->kind = L_NUM;
    t->val = v;
    return L_NUM;
  }
  if (c == '"') {
    char *tmp;
    i64 n = 0;
    i64 keep;
    i64 out;
    bump();
    keep = src_pos;
    for (;;) {
      int d = peek(0);
      if (at_eof()) diag_exit(D_SYNTAX, "unterminated string literal", EXIT_INPUT);
      if (d == '"') {
        bump();
        break;
      }
      if (d == '\\') {
        bump();
        lex_escape();
        n = n + 1;
      } else {
        bump();
        n = n + 1;
      }
    }
    tmp = (char *)ar_alloc(AR_TOK, (u64)n + 1);
    out = 0;
    {
      i64 i = keep;
      i64 end = src_pos - 1;
      while (i < end && out < n) {
        int d = (int)(u8)src[i];
        if (d == '\\') {
          int e = (int)(u8)src[i + 1];
          i = i + 2;
          if (e == 'n') tmp[out] = '\n';
          else if (e == 't') tmp[out] = '\t';
          else if (e == 'r') tmp[out] = '\r';
          else if (e == '0') tmp[out] = 0;
          else if (e == 'a') tmp[out] = 7;
          else if (e == 'b') tmp[out] = 8;
          else if (e == 'f') tmp[out] = 12;
          else if (e == 'v') tmp[out] = 11;
          else if (e == 'x') {
            int v = 0;
            int k = 0;
            int h;
            while (k < 2) {
              h = hexval((int)(u8)src[i]);
              if (h < 0) break;
              v = v * 16 + h;
              i = i + 1;
              k = k + 1;
            }
            tmp[out] = (char)v;
          } else {
            tmp[out] = (char)e;
          }
          out = out + 1;
        } else {
          tmp[out] = (char)d;
          out = out + 1;
          i = i + 1;
        }
      }
      tmp[out] = 0;
      t->len = (int)out;
    }
    t->kind = L_STR;
    t->text = tmp;
    return L_STR;
  }
  if (c == '\'') {
    int v;
    bump();
    if (peek(0) == '\\') {
      bump();
      v = lex_escape();
    } else if (peek(0) == '\'') {
      diag_exit(D_SYNTAX, "empty character literal", EXIT_INPUT);
      v = 0;
    } else {
      v = bump();
    }
    if (peek(0) == '\'') {
      bump();
    } else {
      diag_exit(D_SYNTAX, "unterminated character literal", EXIT_INPUT);
    }
    t->kind = L_CHR;
    t->val = (i64)v;
    return L_CHR;
  }
  if (is_punct(c)) {
    int c1 = peek(1);
    int two = 0;
    if ((c == '-' && c1 == '>') || (c == '&' && c1 == '&') ||
        (c == '|' && c1 == '|') || (c == '=' && c1 == '=') ||
        (c == '!' && c1 == '=') || (c == '<' && c1 == '=') ||
        (c == '>' && c1 == '=') || (c == '<' && c1 == '<') ||
        (c == '>' && c1 == '>') || (c == '+' && c1 == '+') ||
        (c == '-' && c1 == '-') || (c == '+' && c1 == '=') ||
        (c == '-' && c1 == '=') || (c == '*' && c1 == '=') ||
        (c == '/' && c1 == '=') || (c == '%' && c1 == '=') ||
        (c == '&' && c1 == '=') || (c == '|' && c1 == '=') ||
        (c == '^' && c1 == '=') || (c == '#' && c1 == '#')) {
      two = 1;
    }
    bump();
    if (two) bump();
    if ((c == '<' || c == '>') && c1 == c && peek(0) == '=') bump();
    t->kind = L_PUNCT;
    t->len = (int)(src_pos - from);
    t->text = slice(from, src_pos);
    return L_PUNCT;
  }
  diag_exit(D_SYNTAX, "unexpected character", EXIT_INPUT);
  return L_EOF;
}

void lex_restore(LexState *s) {
  src_pos = s->pos;
  src_line = s->line;
  src_col = s->col;
}

/* Compare a token against a keyword or punctuator. String, character and
 * numeric tokens never match: their text/val must not be confused with an
 * operator (e.g. the string literal "-" is not a minus sign). */
int tok_is(const Token *t, const char *s) {
  if (t->kind != L_IDENT && t->kind != L_PUNCT) return 0;
  if (!t->text) return 0;
  return str_eq(t->text, s);
}
