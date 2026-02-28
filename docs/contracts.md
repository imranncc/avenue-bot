# Local Python contracts

Use fictional fixtures in a single process. The entry points accept no files or network locations.

| Call | Result | Boundary |
| --- | --- | --- |
| preview.read_sheet(text) | CSV records after the exact slot,score header | Broken quoting raises ValueError before review |
| preview.Review(book, text).rows | Tuples of record number, key, proposed Decimal or None, outcome | Header counts as record one. Only ready rows show values |
| correction.replace(review, book, text) | A fresh open review | A parse error preserves the old review. Success cancels it |
| gradebook.ReversibleDesk.begin(text) | Rows against the current snapshot | Clears any pending approval before parsing |
| desk.confirm("APPLY DEMO") | Next Snapshot | Consumes the pending request even on failure |
| desk.undo() | Previous cells with a new revision | One level only. A stale revision rejects the operation |
| gradebook.receipt(before, after) | revision, changed, filled | Requires the same ordered keys. Zero counts as filled |

Keys normalize to DEMO-01 through DEMO-06. Use one to three ASCII digits with an optional one or two decimal places, from 0 through 100. Signs, exponents and missing digits fail. A repeated recognizable key masks every occurrence even if one row has extra columns.

At least one ready row is required. Only unchanged rows can accompany it without further edits. Width errors, unknown keys, invalid values, duplicates, missing matches, occupied cells and locked targets block the batch. A lock suppresses an otherwise ready proposal.

The smaller preview.Review.confirm returns a dictionary copy. A wrong phrase there raises ValueError and leaves the review open. The terminal cancels unexpected input. The desk consumes the request before attempting a write. Callers should use the desk for single-use attempts. Custom page sizes support location previews only. The write path assumes two cells per page.

Page and row numbers must be integers. A writer callback cannot begin, cancel, confirm or undo another operation on the same desk during a write. The guard applies to synchronous callbacks only. It does not coordinate threads or processes.
