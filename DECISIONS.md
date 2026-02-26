# Decisions after testing

## One ambiguous key blocks every candidate

A sheet containing DEMO-01,5 and a second record with one or three fields produced one ready row and one width error. The batch stayed blocked, yet the preview still suggested a score was ready. A blank second mark already produced two conflicts.

Keep only the recognized slot from a bad-width row until duplicate detection finishes. Mask both values. Keep a width error when the key occurs only once. Reversing the rows must never select a winner.
