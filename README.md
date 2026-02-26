# Avenue Bot · Offline rehearsal

Review a fictional score import in a terminal. Python 3.10 or newer is sufficient. The program has no browser, network, file import, authentication or gradebook integration. Use only the supplied scenarios. Keep real records out of the demo.

1. Run python3 preview.py to see five review rows. A repeated key blocks both rows, an existing zero is protected and a missing slot blocks the batch. One ready row remains unapplied.
2. Run python3 preview.py --clean and press Enter. The rehearsal closes with zero changes.
3. Repeat with APPLY DEMO. The simulation returns a new dictionary with two scores. The existing zero is unchanged. The copy disappears when the process exits.

~~~
{"applied": 2, "counts": {"ready": 2, "unchanged": 1}, "state": "applied"}
~~~

The first column counts CSV records including the header. Each slot is fictional. A dash hides the proposed mark for a blocked or unchanged row. Scores are decimal percentages with at most two decimal places.

## Why confirmation is separate

Parsing, matching and display are read-only. A review retains a snapshot. If the roster changes before confirmation the review expires. A new rehearsal is required. A closed review cannot run twice. These checks demonstrate single-process behavior. They provide no concurrency guarantees for a remote system.

Run python3 -m unittest -v test_demo to exercise format errors, zero preservation, duplicate keys, masking, stale state, cancellation and the terminal receipt.


## Correct the rehearsal

Run python3 correction.py. Compare the original conflicts with the replacement. The outcome comparison only describes eligibility. Examine the replacement preview for any changed marks. Press Enter to cancel or type APPLY DEMO to confirm a copy. The demo checks the changed slots against the new review and its aggregate count. A malformed replacement leaves the original review open. A successful replacement cancels it. See DECISIONS.md for the malformed duplicate and CSV failure cases.
