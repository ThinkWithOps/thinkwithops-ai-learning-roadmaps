"""S01E01 - The opening bug (beats 1.1, 1.2) and its cause (beat 2.5 revisited).

The narration opens with a function that cleans one batch of records for a
training run. The second call also returns records from the first call.
Nothing crashes and the code looks ordinary.

This file is the imaginary ``train.py`` from the episode: load records,
clean them, hand them to a training step. It shows:
  1. The bug as a learner would meet it (call twice, second result is wrong).
  2. The exact moment it is created: when the ``def`` statement runs.
  3. The fix: ``None`` as the default.

Run:  python s01e01_opening_bug.py
Only the standard library is needed.
"""


# --- the buggy version -------------------------------------------------------
def clean_batch(records, bucket=[]):  # noqa: B006 - the bug is deliberate
    """Keep non-empty records. ``bucket`` is created ONCE, at ``def`` time."""
    for record in records:
        if record:
            bucket.append(record.strip().lower())
    return bucket


# --- the fixed version -------------------------------------------------------
def clean_batch_fixed(records, bucket=None):
    """Same logic, but a fresh list is created on every call that needs one."""
    if bucket is None:
        bucket = []
    for record in records:
        if record:
            bucket.append(record.strip().lower())
    return bucket


def load_records():
    """Stand-in for loading data from disk: two small batches."""
    return [["  Cat ", "DOG", ""], ["  Bird", "FISH  "]]


def train_step(batch):
    """Stand-in for a training step: it only reports what it received."""
    print(f"  training on {len(batch)} records: {batch}")


def main() -> None:
    first, second = load_records()

    print("=== Buggy version: the second batch contains the first ===")
    train_step(clean_batch(first))
    train_step(clean_batch(second))

    print("\n=== Where did the extra records come from? ===")
    # The default list lives on the function object, created when `def` ran.
    stored_default = clean_batch.__defaults__[0]
    print("default list stored on the function:", stored_default)
    again = clean_batch([])  # no records added, no bucket passed
    print("returned list IS the stored default:", again is stored_default)

    print("\n=== Fixed version: None as the default ===")
    train_step(clean_batch_fixed(first))
    train_step(clean_batch_fixed(second))
    print("stored default is now:", clean_batch_fixed.__defaults__)


if __name__ == "__main__":
    # Running this file as a script sets __name__ to "__main__", so main() runs.
    # Importing it from another file would define the functions and stop there.
    main()
