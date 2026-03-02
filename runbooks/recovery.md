# Diagnose a rehearsal

1. Start in a clean copy with the bundled sheet. Stop if you see a real record, an account prompt or a request to connect to a service. Never attach the page or a roster to a report.
2. If Apply is disabled, read the outcome column. Switch to Ready to reset the simulated review. Changing a locked or occupied cell to make the demo pass defeats the check.
3. For Interrupted or Lost write, expect zero changes and no undo. Run `python3 -m examples.recovery` to try a fresh approval after the interrupted attempt. The first line must show revision zero. Stop on any partial update.
4. If the retry reports three edits, check the undo line for revision two and one filled cell. A second undo must fail. Run `python3 -m unittest -v test_recovery` to isolate replay and readback problems.
5. If the browser fails, regenerate the page in a new scratch directory and compare the Python trace. A missing Playwright package or Chrome installation blocks only the optional walkthrough. Record the browser and viewport separately.

Report the case, interpreter version, expected and actual counters and first failing assertion. Close the page and discard only your generated scratch copy. No database restore is involved.

After applying Ready with Enter, check that Undo receives focus. Press Enter to restore the original roster. Start again should have focus. Check the same destination after Cancel and both failure scenarios. Use a screen reader separately to confirm the status text is announced.
