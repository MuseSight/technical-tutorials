---
title: "Incremental Data Collection with SQLite: How to Resume After an Interruption"
layout: tutorial
topic: Data collection
description: Save records and checkpoints in one SQLite transaction. Run a Python example, simulate a failure, and verify that the next batch resumes safely.
published_at: "2026-12-29T08:43:36Z"
---

# Incremental Data Collection with SQLite: How to Resume After an Interruption

A scheduled job stops after fetching page ten. Which page should it start with next time? A log line that says “Received page ten” tells you the response arrived, not that it reached the database. If the script marks the page as completed before storing its records, an interruption between those operations can make the next run skip the whole page.

A useful checkpoint marks what’s been **fully saved**, not merely what’s been read. For a single-process project that runs in batches, keeping records and checkpoints in the same SQLite database lets the two writes succeed or fail together.

## When can a record ID be used as a checkpoint?

**Use the highest processed ID as the cursor only if the source guarantees delivery in increasing ID order, never backfills older IDs, and doesn’t publish updates by editing old records.** A cursor tells the next run where to begin. This example uses three announcements from a simulated source that meets those conditions, starts at `0`, and reads up to two records per run. Gaps in the IDs are fine as long as the source will never send a record at or below the committed cursor later.

A numeric ID alone doesn’t make this approach reliable. If the source supplies an official incremental token, store it and resume according to the API’s contract. If the source only offers page numbers and the results can change, new records on the first page may shift what appears on later pages. Don’t treat the last page number as a reliable checkpoint. Where possible, rescan a range you can reliably read again and deduplicate by record ID.

## How do you save a batch and its checkpoint together?

**Store the records and the cursor in the same database, and commit both in one transaction.** Save the code below as `sync.py` and run `python sync.py`. It uses only the Python standard library, handles one batch per run, and makes no network requests.

```python
import sqlite3
from contextlib import closing

sample = [(101, "Hours are changing"), (103, "Registration opens"), (106, "Maintenance notice")]
with closing(sqlite3.connect("collector.db")) as db:
    db.execute("CREATE TABLE IF NOT EXISTS notices (id INTEGER PRIMARY KEY, title TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS progress (job TEXT PRIMARY KEY, last_id INTEGER)")
    row = db.execute("SELECT last_id FROM progress WHERE job = ?", ("notices",)).fetchone()
    last_id = row[0] if row else 0
    batch = [item for item in sample if item[0] > last_id][:2]
    if batch:
        with db:
            db.executemany(
                "INSERT INTO notices VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET title=excluded.title",
                batch,
            )
            db.execute(
                "INSERT INTO progress VALUES (?, ?) ON CONFLICT(job) DO UPDATE SET last_id=excluded.last_id",
                ("notices", batch[-1][0]),
            )
    count = db.execute("SELECT COUNT(*) FROM notices").fetchone()[0]
    print("Batch IDs:", [item[0] for item in batch], "Total records:", count)
```

Start with a new database and run the script three times. The first run saves `101` and `103`, for a total of two records. The second saves `106`, bringing the total to three. The third finds nothing new, and the total remains three. The primary key on `id` prevents duplicate rows for the same ID. The cursor keeps each run from rereading the source from the beginning. This example assumes a single process. Schedule runs so they don’t overlap; otherwise two processes can read the same old checkpoint.

## How can you verify recovery by making a batch fail?

**Raise an exception after writing the records but before updating the checkpoint, then see whether the whole batch can be replayed.** Start with an empty database in a fresh practice directory. Run the script once so the database contains `101` and `103`. Inside the transaction, between `db.executemany(...)` and the `db.execute(...)` call that updates `progress`, add `raise RuntimeError("simulate failure")` at the same indentation level as those calls. The next run should raise an exception.

Remove that line and run the script again. It should show `[106]` for the batch and three records in total. To check what was left immediately after the failure, use a SQLite client to inspect `progress` and `notices`: the cursor should still be `103`, and the database should contain only two records. The final count alone isn’t enough, because the primary key could prevent duplicates even if the record had already been written. Check that the failed batch is actually replayed from the original checkpoint.

When you switch to a real, authorized data source, fetch and validate the whole batch outside the transaction. Check that the records and their order match the API’s contract, then open the transaction to write them. If a batch contains a missing field or out-of-order record, the simplest approach is to fail the whole batch and keep the old checkpoint. Don’t skip a bad record and move the cursor past it.

## FAQ

**Q: Can I append new records to a CSV and save the checkpoint in a text file?**

**A:** That’s fine for a temporary export, but the two file writes don’t commit together. The script can exit after updating one file but not the other. Keep the records and checkpoint in SQLite as the source of truth, then export the committed data to CSV separately.

**Q: If an old announcement’s title changes, will the highest-ID cursor pick up the edit?**

**A:** No. `ON CONFLICT` only handles a record with the same ID if the script reads that record again. It doesn’t discover edits to old records. To capture edits, use the source’s change feed or rescan a range that covers updates under the source’s documented modification-time rules.

**Q: Will a larger batch always make collection faster?**

**A:** No. Larger batches can reduce the number of commits, but they also increase how much work has to be repeated after a failure. The two-record batch here just makes the checkpoint easy to follow. In a real task, start with one page the source allows and adjust based on batch duration, the cost of replaying it, and your scheduling interval.

**Q: Can I move the database to another machine and resume there?**

**A:** Yes, as long as you move a complete, consistent copy and keep the data source, job name, and cursor semantics unchanged. Stop the script before copying the example database, or use SQLite’s backup mechanism. Don’t assume the migration is complete just because you copied the main database file while writes were still in progress.
