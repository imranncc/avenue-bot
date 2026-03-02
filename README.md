# Avenue Bot

What happens if the last page of a score import fails after two edits? In this offline rehearsal the roster stays unchanged. Try the same sheet again, confirm three edits, then undo them without reactivating the old approval.

The demo transfers supplied marks. It never evaluates student work or calculates marks. Use the six fictional slots only. Everything runs in memory. There is no account, upload, live gradebook or persistent store.

## Try a failed batch

From this directory with Python 3.10 or newer, run the following commands. The core demo uses the standard library.

```sh
python3 -m examples.recovery
python3 -m unittest discover -v
```

The first command checks the roster after each transition and prints these aggregate results.

```text
interrupted  revision=0 changed=0 filled=1
retried      revision=1 changed=3 filled=4
undone       revision=2 changed=3 filled=1
```

Changed counts compare consecutive snapshots. The initial filled cell contains zero. Undo clears three newly filled cells and retains that zero.

## Start with a single review

Run `python3 preview.py` to see why one eligible row cannot override a duplicate, an occupied cell or a missing match. Run `python3 preview.py --clean` and enter `APPLY DEMO` to see the smaller three-slot example.

```json
{"applied": 2, "counts": {"ready": 2, "unchanged": 1}, "state": "applied"}
```

Press Enter to cancel. Try `python3 correction.py` to replace the conflicted sheet and review it again. Always compare the displayed scores. Two different scores can share the same eligibility label.

## Inspect the six scenarios

Run `python3 gradebook.py > practice.html` in a scratch copy and open the new file locally. Apply **Ready**, then undo. **Duplicate**, **Locked** and **Occupied** disable approval. **Interrupted** stops on page three. **Lost write** simulates a writer that silently drops every edit. Both failures should show zero changes. The page replays results computed by Python when it generated the file.

For an optional automated walkthrough, use a separate environment with Playwright for Python and desktop Chrome installed. Run `python3 check_browser.py` with assertions enabled. It checks narrow and wide layouts using a temporary file.

## Follow the data

`preview.py` parses decimal scores and classifies every row before confirmation. `correction.py` replaces an entire review. `gradebook.py` checks the target keys, writes to a copy and compares every resulting cell with the proposal before returning a new revision.

Read the [transaction design](docs/architecture.md), [API contracts](docs/contracts.md), [decision records](DECISIONS.md) and [recovery guide](runbooks/recovery.md). The tests exercise six-slot permutations and quarter points separately. They cannot establish durability, concurrent access safety or compatibility with any learning platform.
