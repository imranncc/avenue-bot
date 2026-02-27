# Decisions after testing

## One ambiguous key blocks every candidate

A sheet containing DEMO-01,5 and a second record with one or three fields produced one ready row and one width error. The batch stayed blocked, yet the preview still suggested a score was ready. A blank second mark already produced two conflicts.

Keep only the recognized slot from a bad-width row until duplicate detection finishes. Mask both values. Keep a width error when the key occurs only once. Reversing the rows must never select a winner.


## Give callers one parse failure

An unterminated quoted record escaped as a CSV exception. Convert a broken header or body to the same fixed message. Reject the entire sheet before rendering rows. Salvaging a partial file would leave the reviewer uncertain about the omitted records.


## The outcome diff cannot authorize a change

Two different scores for the same empty slot both appear ready. An empty eligibility diff therefore says nothing about whether the value changed. Always display the replacement, retire its predecessor and require fresh confirmation. Keep the value out of the shareable receipt.
