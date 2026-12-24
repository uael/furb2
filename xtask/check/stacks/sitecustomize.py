"""xtask/check/all.py puts this folder before a check, so that one that is stopped can say where each of its threads stands. What the check starts finds nothing of it."""
import faulthandler, os, signal, sys

faulthandler.register(signal.SIGUSR1, all_threads=True)
sys.path[:] = [path for path in sys.path if path != os.path.dirname(__file__)]
if rest := os.environ.pop("PYTHONPATH", "").partition(os.pathsep)[2]: os.environ["PYTHONPATH"] = rest
