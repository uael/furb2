// The clock of a play. SKIPPED names a file with one double: so many seconds have gone by that nobody waited for.
// check/play.py builds it and loads it into furb and all that furb starts, since the life of a cache is counted by the clock of the wall.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <time.h>

static double skipped(void) {
  static const volatile double *at;
  static const double none = 0;
  if (!at) {
    const char *path = getenv("SKIPPED");
    int file = path ? open(path, O_RDONLY | O_CLOEXEC) : -1;
    void *seen = file < 0 ? MAP_FAILED : mmap(0, sizeof *at, PROT_READ, MAP_SHARED, file, 0);  // it stays open, so a later start of the same process sees it too
    at = seen == MAP_FAILED ? &none : seen;
  }
  return *at;
}

#ifdef __APPLE__
#define TAKES(name, args, pass, ...) \
  static int my_##name args { int got = name pass; __VA_ARGS__ return got; } \
  __attribute__((used, section("__DATA,__interpose"))) static const struct { const void *mine, *its; } at_##name = {(const void *)my_##name, (const void *)name};
#else
#define TAKES(name, args, pass, ...) \
  int name args { static int(*its) args; if (!its) its = (int(*) args)dlsym(RTLD_NEXT, #name); int got = its pass; __VA_ARGS__ return got; }
#endif

TAKES(clock_gettime, (clockid_t which, struct timespec *out), (which, out), {
  if (!got && which == CLOCK_REALTIME) {
    double all = skipped() + out->tv_nsec / 1e9;
    out->tv_sec += (time_t)floor(all);
    out->tv_nsec = (long)((all - floor(all)) * 1e9);
  }
})

// A file that was written whole and then took its name bears the time of the play, as one that is touched does.
TAKES(rename, (const char *from, const char *to), (from, to), {
  struct stat is;
  struct timeval now[2];
  if (!got && skipped() > 0 && !stat(to, &is) && S_ISREG(is.st_mode) && !gettimeofday(now, 0) && labs((long)(now->tv_sec - is.st_mtime)) < 10) {
    now->tv_sec += (time_t)skipped();
    now[1] = now[0];
    utimes(to, now);
  }
})
