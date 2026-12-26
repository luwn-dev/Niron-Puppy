/* Puppy hosted profile. Linux amd64 glibc ABI. Apache-2.0. */
#define TCC_VERSION "0.9.27"
#define TCC_TARGET_X86_64 1
#define CONFIG_TRIPLET "x86_64-linux-gnu"
#ifndef __x86_64__
#define __x86_64__ 1
#endif
#define CONFIG_TCCBOOT 1
#define NDEBUG 1
#define assert(x) ((void)0)
#define NULL ((void *)0)
#define O_RDONLY 0
#define O_WRONLY 1
#define O_CREAT 64
#define O_TRUNC 512
#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2
#define EOF (-1)
#define EINTR 4
#define ENOENT 2
#define EEXIST 17
#define ERANGE 34
#define errno (*__errno_location())
#define INT_MAX 2147483647
#define LONG_MAX 9223372036854775807L
#ifndef __TINYC__
#define va_start(list,last) __puppy_va(list)
#define va_end(list) ((void)0)
typedef long va_list[3];
extern void __puppy_va(long *);
#else
#include <stdarg.h>
#endif
typedef signed char int8_t;
typedef unsigned char uint8_t;
typedef short int16_t;
typedef unsigned short uint16_t;
typedef int int32_t;
typedef unsigned int uint32_t;
typedef long int64_t;
typedef unsigned long uint64_t;
typedef unsigned long uintptr_t;
typedef long intptr_t;
typedef unsigned long size_t;
typedef long ssize_t;
typedef long time_t;
typedef int wchar_t;
typedef void FILE;
typedef long jmp_buf[25];
struct tm { int tm_sec, tm_min, tm_hour, tm_mday, tm_mon, tm_year; };
struct timeval { long tv_sec, tv_usec; };
extern FILE *stdin, *stdout, *stderr;
extern int *__errno_location(void);
extern void *malloc(size_t), *calloc(size_t,size_t), *realloc(void *,size_t);
extern void free(void *);
extern void *memcpy(void *,const void *,size_t), *memmove(void *,const void *,size_t), *memset(void *,int,size_t);
extern void *memchr(const void *,int,size_t);
extern size_t strlen(const char *), strspn(const char *,const char *), strcspn(const char *,const char *);
extern char *strchr(const char *,int), *strrchr(const char *,int), *strstr(const char *,const char *), *strdup(const char *), *strerror(int);
extern char *strcpy(char *,const char *), *strncpy(char *,const char *,size_t), *strcat(char *,const char *), *strtok(char *,const char *);
extern long strtol(const char *,char **,int), strtoll(const char *,char **,int);
extern unsigned long strtoul(const char *,char **,int), strtoull(const char *,char **,int);
extern double strtod(const char *,char **), ldexp(double,int);
extern FILE *fopen(const char *,const char *), *fdopen(int,const char *);
extern char *fgets(char *,int,FILE *), *getenv(const char *), *getcwd(char *,size_t);
extern struct tm *localtime(time_t *);
extern long time(time_t *), lseek(int,long,int), read(int,void *,size_t), write(int,const void *,size_t), ftell(FILE *);
extern unsigned long fread(void *,size_t,size_t,FILE *), fwrite(const void *,size_t,size_t,FILE *);
extern void exit(int), abort(void), longjmp(jmp_buf,int);
extern int printf(const char *,...), fprintf(FILE *,const char *,...), snprintf(char *,size_t,const char *,...), sprintf(char *,const char *,...), sscanf(const char *,const char *,...);
extern int memcmp(const void *, const void *, size_t), strcmp(const char *,const char *), strncmp(const char *, const char *,size_t);
extern int open(const char *,int,...), close(int), unlink(const char *), remove(const char *), atoi(const char *);
extern int fclose(FILE *), fflush(FILE *), fputs(const char *,FILE *), fputc(int,FILE *), fseek(FILE *,long,int);
extern int vsnprintf(char *,size_t,const char *,va_list), setjmp(jmp_buf);
extern void qsort(void *,size_t,size_t,int (*)(const void *,const void *));
extern int execvp(const char *,char **), gettimeofday(struct timeval *,void *);
#define PROT_READ 1
#define PROT_WRITE 2
#define PROT_EXEC 4
#define RTLD_DEFAULT ((void *)0)
#define RTLD_GLOBAL 256
#define RTLD_LAZY 1
extern void *dlopen(const char *,int), *dlsym(void *,const char *);
extern int dlclose(void *), mprotect(void *,size_t,int);
