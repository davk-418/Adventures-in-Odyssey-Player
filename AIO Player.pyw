"""Double-click to open AIO Player. The program itself is in the "app" folder."""
import sys
import traceback
from pathlib import Path

sys.dont_write_bytecode = True                  # no __pycache__ folders
sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))


def show_problem(text):
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text[-1800:], "AIO Player could not start", 0x10)
    else:
        print(text, file=sys.__stderr__)


try:
    import aio_player
    if aio_player.mutagen is None or aio_player.webview is None:
        show_problem('AIO Player is not set up yet. Double-click "Setup (run once).bat" first.')
        sys.exit(1)
    sys.exit(aio_player.main())
except Exception:
    show_problem(traceback.format_exc())
    raise SystemExit(1)
