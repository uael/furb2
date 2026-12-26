/* interpreter: stock CPython as one value. The memory of an instance is its whole state, so a copy of the memory is a copy of the agent.

   The host answers three doors: `library` gives the text of a module, `clock_time_get` the time of the event, `random_get` a chance that
   its row alone decides. Each other door of WASI is defined and shut here, so interpreter.wasm has no name for a file, a socket or a process.

   room(size) lends the memory for an argument. boot(size) reads [kernel, engine, kits] as JSON and makes the snapshot; step(size) reads
   [now, row, event]. Both return the size of the answer that stands at said() until the next one. Below zero it is the text of a fault. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#define EXPORT(name) __attribute__((export_name(#name))) name
#define SHUT(error, name, ...) int32_t __imported_wasi_snapshot_preview1_##name(__VA_ARGS__) { return error; }
typedef int32_t I; typedef int64_t L;
enum { BADF = 8, NOSYS = 52 };

SHUT(BADF, fd_advise, I a, L b, L c, I d) SHUT(BADF, fd_allocate, I a, L b, L c) SHUT(BADF, fd_close, I a) SHUT(BADF, fd_datasync, I a)
SHUT(BADF, fd_fdstat_get, I a, I b) SHUT(BADF, fd_fdstat_set_flags, I a, I b) SHUT(BADF, fd_filestat_get, I a, I b)
SHUT(BADF, fd_filestat_set_size, I a, L b) SHUT(BADF, fd_filestat_set_times, I a, L b, L c, I d) SHUT(BADF, fd_pread, I a, I b, I c, L d, I e)
SHUT(BADF, fd_prestat_get, I a, I b) SHUT(BADF, fd_prestat_dir_name, I a, I b, I c) SHUT(BADF, fd_pwrite, I a, I b, I c, L d, I e)
SHUT(BADF, fd_read, I a, I b, I c, I d) SHUT(BADF, fd_readdir, I a, I b, I c, L d, I e) SHUT(BADF, fd_renumber, I a, I b)
SHUT(BADF, fd_seek, I a, L b, I c, I d) SHUT(BADF, fd_sync, I a) SHUT(BADF, fd_tell, I a, I b) SHUT(BADF, fd_write, I a, I b, I c, I d)
SHUT(NOSYS, path_create_directory, I a, I b, I c) SHUT(NOSYS, path_filestat_get, I a, I b, I c, I d, I e)
SHUT(NOSYS, path_filestat_set_times, I a, I b, I c, I d, L e, L f, I g) SHUT(NOSYS, path_link, I a, I b, I c, I d, I e, I f, I g)
SHUT(NOSYS, path_open, I a, I b, I c, I d, I e, L f, L g, I h, I i) SHUT(NOSYS, path_readlink, I a, I b, I c, I d, I e, I f)
SHUT(NOSYS, path_remove_directory, I a, I b, I c) SHUT(NOSYS, path_rename, I a, I b, I c, I d, I e, I f)
SHUT(NOSYS, path_symlink, I a, I b, I c, I d, I e) SHUT(NOSYS, path_unlink_file, I a, I b, I c) SHUT(NOSYS, poll_oneoff, I a, I b, I c, I d)
SHUT(NOSYS, sock_accept, I a, I b, I c) SHUT(NOSYS, sock_recv, I a, I b, I c, I d, I e, I f) SHUT(NOSYS, sock_send, I a, I b, I c, I d, I e)
SHUT(NOSYS, sock_shutdown, I a, I b) SHUT(NOSYS, environ_get, I a, I b) SHUT(0, sched_yield, void)
int32_t __imported_wasi_snapshot_preview1_environ_sizes_get(I count, I size) { *(I *)count = *(I *)size = 0; return 0; }
int32_t __imported_wasi_snapshot_preview1_clock_res_get(I clock, I at) { *(int64_t *)at = 1; return 0; }
_Noreturn void __imported_wasi_snapshot_preview1_proc_exit(I code) { __builtin_trap(); }

__attribute__((import_module("furb"), import_name("library"))) int host_library(const char *name, int size);
void __wasm_call_ctors(void);
extern char __stack_low, __stack_high;
static char *lent;
static PyObject *answer, *start;
static long ahead; /* me.zone: how many seconds the clock of the person is ahead of UTC. The libc knows UTC alone. */

struct tm *localtime_r(const time_t *at, struct tm *into) {
  time_t there = *at + ahead;
  gmtime_r(&there, into);
  into->tm_gmtoff = ahead; into->tm_zone = "local"; return into;
}
time_t mktime(struct tm *at) { return timegm(at) - ahead; }

void *EXPORT(room)(int size) { free(lent); if (!(lent = malloc((size_t)size + 1))) __builtin_trap(); return lent; }
const char *EXPORT(said)(void) { return PyBytes_AS_STRING(answer); }

static PyObject *library(PyObject *self, PyObject *name) {
  Py_ssize_t size; const char *text = PyUnicode_AsUTF8AndSize(name, &size);
  if (!text) return NULL;
  size = host_library(text, (int)size); /* it may move lent */
  return PyBytes_FromStringAndSize(lent, size);
}
/* Python ends a deep chain of frees by the depth of the stack of the memory, and a free takes nothing of it, so each one takes a slot here. */
void __real__Py_Dealloc(PyObject *op);
void __wrap__Py_Dealloc(PyObject *op) { volatile char slot = 0; __real__Py_Dealloc(op); (void)slot; }

static PyMethodDef methods[] = {{"library", library, METH_O, "The text of a module that the snapshot does not hold, after p for a package or m, or nothing."}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "_furb", NULL, -1, methods};
static PyObject *make(void) { return PyModule_Create(&module); }

/* It runs before Python has an encoding, so it reaches only what is built in: from here on each import comes through the one door. */
static const char START[] =
  "import sys, _furb\n"
  "class Early:\n"
  "  def __init__(self, code): self.code = code\n"
  "  def create_module(self, spec): return None\n"
  "  def exec_module(self, module): exec(compile(self.code, module.__name__, 'exec'), module.__dict__)\n"
  "  @staticmethod\n"
  "  def find_spec(name, path=None, target=None):\n"
  "    got = _furb.library(name)\n"
  "    return sys.modules['_frozen_importlib'].ModuleSpec(name, Early(got[1:]), is_package=got[:1] == b'p') if got else None\n"
  "sys.meta_path.append(Early)\n"
  "def boot(asked):\n"
  "  import json, types\n"
  "  text, engine, kits = json.loads(asked)\n"
  "  kernel = sys.modules['kernel'] = types.ModuleType('kernel')\n"
  "  exec(compile(text, 'kernel', 'exec'), kernel.__dict__)\n"
  "  kernel.begin(engine, kits, sys.modules['__main__'].__dict__)\n"
  "  sys.meta_path.remove(Early)\n"
  "  kernel.seal()\n"
  "  return b''\n"
  "def zone(): return int(sys.modules['furb'].me.zone)\n"
  "def step(data): return sys.modules['kernel'].step(data)\n"
  "def fault(x):\n"
  "  import traceback\n"
  "  return ''.join(traceback.format_exception(x)).encode(errors='backslashreplace')\n";

static int say(PyObject *got) {
  int sign = 1;
  if (!got) {
    PyObject *x = PyErr_GetRaisedException();
    sign = -1; got = PyObject_CallMethod(start, "fault", "O", x);
    if (!got) { PyErr_Clear(); got = PyBytes_FromString(Py_TYPE(x)->tp_name); }
    Py_DECREF(x);
  }
  Py_XSETREF(answer, got);
  return sign * (int)PyBytes_GET_SIZE(got);
}

int EXPORT(boot)(int size) {
  __wasm_call_ctors();
  PyConfig config; PyConfig_InitIsolatedConfig(&config);
  config.use_hash_seed = 1; config.hash_seed = 0; config.site_import = 0; config.write_bytecode = 0; config.module_search_paths_set = 1; config._init_main = 0;
  PyImport_AppendInittab("_furb", make);
  PyStatus status = Py_InitializeFromConfig(&config);
  if (PyStatus_Exception(status)) __builtin_trap();
  /* Python guesses 4 MB of stack. It counts the stack of the memory alone, and a call takes up to 80 times more of the stack of the host. */
  PyUnstable_ThreadState_SetStackProtection(PyThreadState_Get(), &__stack_low, &__stack_high - &__stack_low);
  start = PyImport_AddModuleRef("start");
  PyObject *asked = PyBytes_FromStringAndSize(lent, size); /* the first import takes lent */
  if (!PyRun_String(START, Py_file_input, PyModule_GetDict(start), PyModule_GetDict(start))) __builtin_trap();
  status = _Py_InitializeMain();
  if (PyStatus_Exception(status)) __builtin_trap();
  return say(PyObject_CallMethod(start, "boot", "N", asked));
}
int EXPORT(step)(int size) {
  PyObject *zone = PyObject_CallMethod(start, "zone", NULL);
  ahead = zone ? PyLong_AsLong(zone) : 0;
  Py_XDECREF(zone); PyErr_Clear();
  return say(PyObject_CallMethod(start, "step", "y#", lent, (Py_ssize_t)size));
}
