# Why a missing zero should stop the batch

The clean sheet proposes 75.25 for DEMO-01, repeats the stored zero for DEMO-02, supplies 90 for DEMO-03 and sets DEMO-05 to zero. The last target starts blank. A writer that silently skips it would leave two correct edits and one blank. Counting attempts or comparing score totals would miss that failure.

```text
CSV records → normalized keys → duplicate check → roster and lock checks
                                                      ↓
versioned snapshot + proposed rows → confirmation → working copy
                                                      ↓
original cells + eligible rows → expected cells → compare all cells
                                                   /          \
                                            mismatch           match
                                           discard copy     revision + 1
```

A proposal captures the cells and revision. Confirmation checks both before translating eligible keys into two-row page coordinates. The writer checks the key again at the destination. Readback compares marks, keys, order, length and locks, including untouched cells. The desk replaces its current snapshot only after the comparison succeeds.

## ADR 1 · Compare the complete copy

**Proposed.** In-place edits need compensating writes after an interruption. A separate copy costs space proportional to the roster, but discarding it cannot fail halfway through a rollback. For six cells, prefer a full comparison to an edited-row check that could miss an unrelated permission change. Run the permission drift test and the last-write test. Revisit the choice if storage moves outside the process, where discarding a local copy cannot reverse remote writes.

## ADR 2 · Advance the revision on undo

**Proposed.** Restoring the original snapshot verbatim would make earlier approvals match again. Restore the cells at a fresh revision instead. This requires callers to refresh even when every visible mark is unchanged. The saved-proposal test in test_demo.py checks that distinction. Revisit if multiple outstanding writers or a persistent undo history become requirements.

## ADR 3 · Compute scenarios once

**Proposed.** A second transaction implementation in JavaScript would allow arbitrary edits but could disagree with the Python checks. Embed six computed outcomes and render with textContent. This keeps the walkthrough deterministic and limits it to fixed cases. Compare the embedded lost-write result to the Python simulation before adding another case. A request for editable scenarios would reopen this decision.
