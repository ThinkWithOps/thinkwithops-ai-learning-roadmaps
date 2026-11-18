"""S01E01 - Import lab: finders, importtime, sys.path shadowing, circular imports
(beats 4.1, 4.2, 4.3).

The lab builds tiny throw-away modules in a temporary folder and runs Python
on them in separate processes, so nothing in your own folders is touched and
each experiment starts with a clean ``sys.modules``.

Sections:
  1. Finders, the ``sys.modules`` cache, and "importing is running"
  2. ``python -X importtime``: which import is slow to start?
  3. ``sys.path`` order and a file that shadows the standard library
  4. A circular import and the error it produces, plus the fix

Run:  python s01e01_import_lab.py
Only the standard library is needed.
"""
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def write(folder: Path, name: str, source: str) -> None:
    (folder / name).write_text(textwrap.dedent(source), encoding="utf-8")


def run(folder: Path, *args: str) -> subprocess.CompletedProcess:
    """Run python in ``folder`` as a separate process; capture all output."""
    return subprocess.run(
        [sys.executable, *args], cwd=folder, capture_output=True, text=True, timeout=60
    )


def show_finders_and_cache(folder: Path) -> None:
    section("1. Finders, the sys.modules cache, importing is running")
    print("sys.meta_path finders (asked in this order):")
    for finder in sys.meta_path:
        print("  ", getattr(finder, "__name__", finder))

    write(folder, "noisy.py", """
        print("noisy.py top-level code is running now")
        VALUE = 42
    """)
    write(folder, "use_noisy.py", """
        import sys
        print("before import:", "noisy" in sys.modules)
        import noisy            # finder locates it, loader RUNS it
        print("after import :", "noisy" in sys.modules)
        import noisy            # second import: a dictionary lookup, no output
        print("second import did not print again; value =", noisy.VALUE)
    """)
    print("\n" + run(folder, "use_noisy.py").stdout.rstrip())


def show_importtime(folder: Path) -> None:
    section("2. python -X importtime")
    write(folder, "slow_lib.py", """
        import time
        time.sleep(0.2)         # stands in for a heavy library loading data
    """)
    write(folder, "start.py", "import slow_lib\n")
    result = run(folder, "-X", "importtime", "start.py")
    lines = [ln for ln in result.stderr.splitlines() if "slow_lib" in ln or "self [us]" in ln]
    for line in lines:
        print(line)
    print("Columns: self time, cumulative time (microseconds), module name.")
    print("The slow import stands out; that is how you find what delays startup.")


def show_shadowing(folder: Path) -> None:
    section("3. sys.path order: your file can replace a real module")
    write(folder, "random.py", """
        # A file you named 'random.py' because it holds your random utilities.
        MARKER = "this is MY random.py, not the standard library"
    """)
    write(folder, "check_random.py", """
        import sys, random
        print("sys.path[0]      :", sys.path[0] == "" or sys.path[0])
        print("loaded from      :", random.__file__)
        print("has randint()    :", hasattr(random, "randint"))
        print("has MARKER       :", hasattr(random, "MARKER"))
    """)
    print(run(folder, "check_random.py").stdout.rstrip())
    print("\nThe script folder comes first on sys.path, so it wins. Printing")
    print("module.__file__ and sys.path is the fastest way to find this.")


def show_circular_import(folder: Path) -> None:
    section("4. Circular import and the fix")
    write(folder, "mod_a.py", """
        from mod_b import helper_b      # a starts, then pauses to import b
        def helper_a():
            return "a"
    """)
    write(folder, "mod_b.py", """
        from mod_a import helper_a      # a is in sys.modules but only half run
        def helper_b():
            return "b"
    """)
    result = run(folder, "-c", "import mod_a")
    print("--- broken: a imports b, b imports a ---")
    print((result.stderr.strip().splitlines() or ["(no error?)"])[-1])

    # Fix: import inside the function that needs it, so it runs at call time.
    write(folder, "mod_b.py", """
        def helper_b():
            from mod_a import helper_a   # imported late: both modules are done
            return "b calls " + helper_a()
    """)
    result = run(folder, "-c", "import mod_a, mod_b; print(mod_b.helper_b())")
    print("--- fixed: import inside the function ---")
    print((result.stdout or result.stderr).strip())
    print("The other fix: move shared code into a third module both files import.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        lab = Path(tmp)
        show_finders_and_cache(lab)
        show_importtime(lab)
        show_shadowing(lab)
        show_circular_import(lab)
