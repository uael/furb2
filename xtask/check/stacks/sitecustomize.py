"""xtask/check/all.py puts this folder before a check, so that one that is stopped can say where each of its threads stands. What the check starts finds nothing of it."""
import faulthandler, os, signal, sys

faulthandler.register(signal.SIGUSR1, all_threads=True)
if most := float(os.environ.pop("FURB_MOST", 0)): faulthandler.dump_traceback_later(abs(most), exit=most > 0)  # a command of xtask that takes longer says where it stands and ends. Below 0 it only says that, for one whom `cargo xtask try` ends itself
sys.path[:] = [path for path in sys.path if path != os.path.dirname(__file__)]
if rest := os.environ.pop("PYTHONPATH", "").partition(os.pathsep)[2]: os.environ["PYTHONPATH"] = rest
