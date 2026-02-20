import sys
import traceback
from typing import NoReturn


def first_exec() -> NoReturn:
    raise AttributeError

def second_exec() -> NoReturn:
    first_exec()

try:
    second_exec()
except Exception:
    exc_type, exc_val, exc_tb = sys.exc_info()
    tb = traceback.TracebackException(exc_type, exc_val, exc_tb)
    print("".join(tb.format()))
