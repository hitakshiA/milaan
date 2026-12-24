import sys, traceback, pathlib; sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[2])]; import test_chain as T
for n in dir(T):
    if n.startswith("test_"):
        try: getattr(T, n)(); print("ok", n)
        except Exception: print("FAIL", n); traceback.print_exc(limit=-1)
