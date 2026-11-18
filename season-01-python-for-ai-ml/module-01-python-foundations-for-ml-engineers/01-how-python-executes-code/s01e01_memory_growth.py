"""S01E01 - Memory growth from lingering references and the cost of small objects
(beats 3.3 and 3.4).

Sections:
  1. A module-level list that every iteration appends to keeps every batch alive.
  2. The fix: keep only what you need (one number instead of the whole batch).
  3. Who still holds a reference? ``sys.getrefcount`` and ``gc.get_referrers``.
  4. Why a list of numbers is heavy: every int is a full object, the list holds
     pointers, and small objects come from CPython's ``pymalloc`` allocator.

Run:  python s01e01_memory_growth.py
Only the standard library is needed. Byte counts depend on Python version and
platform (the numbers below are for 64-bit CPython); the direction never changes.
"""
import gc
import sys
import tracemalloc


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def make_batch(size: int = 20_000):
    """One batch of per-sample values (stand-in for features)."""
    return [float(i) for i in range(size)]


# --- 1 and 2: lingering references -------------------------------------------
all_results = []  # module-level: lives as long as the process does


def process_keep_everything(batches: int) -> None:
    for _ in range(batches):
        batch = make_batch()
        all_results.append(batch)  # whole batch stays reachable -> never freed


def process_keep_one_number(batches: int) -> float:
    total = 0.0
    for _ in range(batches):
        batch = make_batch()
        total += sum(batch)  # keep a single number; the batch is freed
    return total


def measure(fn, *args):
    """Return (result, peak bytes allocated while fn ran, bytes still held)."""
    gc.collect()
    tracemalloc.start()
    result = fn(*args)
    held, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, peak, held


def show_lingering_references() -> None:
    section("1. A reference you forgot you were holding")
    _, peak, held = measure(process_keep_everything, 20)
    print(f"keep every batch : peak {peak / 1e6:6.1f} MB, still held {held / 1e6:6.1f} MB")
    all_results.clear()  # drop the references -> the batches become freeable

    section("2. Keep only what you need")
    _, peak, held = measure(process_keep_one_number, 20)
    print(f"keep one number  : peak {peak / 1e6:6.1f} MB, still held {held / 1e6:6.2f} MB")
    print("Same work, same data. Only the references differ.")


def show_who_holds_it() -> None:
    section("3. Diagnosis: who still points at this object?")
    batch = make_batch(10)
    all_results.append(batch)
    print("getrefcount (name + list + argument):", sys.getrefcount(batch))
    holders = [r for r in gc.get_referrers(batch) if r is all_results]
    print("module-level 'all_results' holds it   :", bool(holders))
    all_results.clear()
    print("after clear(), getrefcount           :", sys.getrefcount(batch))


# --- 4: small objects ----------------------------------------------------------
def show_small_object_cost() -> None:
    section("4. Why a list of numbers is heavy")
    n = 100_000
    numbers = list(range(1000, 1000 + n))  # avoid the cached small ints (-5..256)

    pointer = sys.getsizeof(numbers[:2]) - sys.getsizeof(numbers[:1])  # one slot
    int_object = sys.getsizeof(numbers[0])
    print(f"one list slot (a pointer)      : {pointer} bytes")
    print(f"one int object (header + value): {int_object} bytes")
    print(f"cost per element (pointer+int) : {pointer + int_object} bytes")
    total = sys.getsizeof(numbers) + sum(sys.getsizeof(x) for x in numbers)
    print(f"{n:,} ints in a list           : about {total / 1e6:.1f} MB")

    limit = 512
    print(f"\nint object ({int_object} B) <= {limit} B, so it is served by pymalloc,")
    print("which carves small objects out of 1 MiB arenas instead of asking the")
    print("operating system for each one. That is fast, but the header stays.")
    if hasattr(sys, "_debugmallocstats"):
        print("\n(Optional detail: sys._debugmallocstats() prints the arena and pool")
        print(" statistics to stderr. It is a CPython internal and may change.)")


if __name__ == "__main__":
    show_lingering_references()
    show_who_holds_it()
    show_small_object_cost()
