"""S01E01 - Where interpreter overhead disappears, where it returns, and the GIL
(beats 5.2, 5.3, 5.4).

Sections:
  1. One call over many items (compiled code) vs a Python-level loop.
  2. Many tiny calls vs one big call: overhead is paid per call.
  3. The global interpreter lock: threads do not speed up pure-Python CPU work.

NumPy is optional. Install it for the vectorized comparison:
    pip install numpy
Without NumPy the file falls back to the standard library (``sum`` vs a loop)
and says so. PyTorch is not used.

Run:  python s01e01_compiled_code_and_gil.py
Timings differ between machines and versions; read the ratios, not the numbers.
"""
import sys
import sysconfig
import threading
import time
import timeit

try:
    import numpy as np
except ImportError:  # keep the file runnable with the standard library only
    np = None


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def best(fn, repeat: int = 5, number: int = 3) -> float:
    """Best-of-N seconds per call. timeit turns garbage collection off while timing."""
    return min(timeit.repeat(fn, repeat=repeat, number=number)) / number


def python_loop_sum(values) -> float:
    total = 0.0
    for v in values:  # several bytecode instructions per element
        total += v
    return total


def show_compiled_vs_loop() -> None:
    section("1. One call over many items vs a Python loop")
    n = 1_000_000
    as_list = [float(i) for i in range(n)]
    t_loop = best(lambda: python_loop_sum(as_list))
    t_builtin = best(lambda: sum(as_list))
    print(f"Python for-loop       : {t_loop * 1000:8.2f} ms")
    print(f"built-in sum (C loop) : {t_builtin * 1000:8.2f} ms  ({t_loop / t_builtin:.1f}x faster)")
    if np is None:
        print("NumPy not installed: skipping the array comparison (pip install numpy).")
        return
    array = np.arange(n, dtype=np.float64)  # one dtype, contiguous raw values
    t_numpy = best(lambda: array.sum())
    print(f"NumPy array.sum()     : {t_numpy * 1000:8.2f} ms  ({t_loop / t_numpy:.0f}x faster than the loop)")
    print(f"dtype={array.dtype}, bytes per element={array.itemsize}: no Python object per item")


def show_per_call_overhead() -> None:
    section("2. The overhead returns when work per call is small")
    rows, width = 20_000, 8
    if np is not None:
        data = np.random.default_rng(0).random((rows, width))

        def per_row():
            return [row.sum() for row in data]  # 20,000 interpreter-to-C hand-offs

        def one_call():
            return data.sum(axis=1)  # one hand-off, all rows

        label = "NumPy"
    else:
        data = [[float(i + j) for j in range(width)] for i in range(rows)]

        def per_row():
            return [sum(row) for row in data]

        def one_call():
            return sum(map(sum, data))  # fewer Python-level steps, still not vectorized

        label = "stdlib (no NumPy: the gap is smaller)"
    t_small = best(per_row)
    t_big = best(one_call)
    print(f"{label}")
    print(f"{rows:,} tiny calls : {t_small * 1000:8.2f} ms")
    print(f"one large call     : {t_big * 1000:8.2f} ms  ({t_small / t_big:.1f}x faster)")
    print("Habit: let one call process many items; keep Python for orchestration.")


def count_down(n: int) -> None:
    while n:  # pure-Python CPU work: holds the interpreter lock while it runs
        n -= 1


def show_gil() -> None:
    section("3. The global interpreter lock: one thread at a time through bytecode")
    gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)()
    free_threaded_build = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    print(f"Python {sys.version.split()[0]} | free-threaded build: {free_threaded_build}"
          f" | GIL enabled now: {gil_enabled}")

    work = 3_000_000
    start = time.perf_counter()
    count_down(work)
    count_down(work)
    sequential = time.perf_counter() - start

    threads = [threading.Thread(target=count_down, args=(work,)) for _ in range(2)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    threaded = time.perf_counter() - start

    print(f"two jobs one after the other : {sequential:6.2f} s")
    print(f"same two jobs on two threads : {threaded:6.2f} s")
    if gil_enabled:
        print("About the same (or slower): only one thread runs bytecode at a time.")
    else:
        print("GIL is off in this build, so threads can run in parallel.")
    print("The full story (and the fixes) belongs to the later performance episode.")


if __name__ == "__main__":
    show_compiled_vs_loop()
    show_per_call_overhead()
    show_gil()
