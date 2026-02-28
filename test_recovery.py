import contextlib
import io
import unittest

from examples import recovery
import gradebook as app


class RecoveryTests(unittest.TestCase):
    def test_recovery_trace(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            recovery.main()
        self.assertEqual(len(stream.getvalue().splitlines()), 3)
        self.assertEqual(stream.getvalue().splitlines(), [
            "interrupted  revision=0 changed=0 filled=1",
            "retried      revision=1 changed=3 filled=4",
            "undone       revision=2 changed=3 filled=1",
        ])

    def test_only_the_last_write_is_lost(self):
        attempts = []

        def drop_last(cells, target):
            attempts.append(target[2])
            if target[0] != 3:
                app.write(cells, target)

        desk = app.ReversibleDesk()
        desk.begin(app.CLEAN)
        with self.assertRaisesRegex(RuntimeError, "readback mismatch"):
            desk.confirm("APPLY DEMO", drop_last)
        self.assertEqual(attempts, ["DEMO-01", "DEMO-03", "DEMO-05"])
        self.assertEqual(desk.current, app.initial())
        with self.assertRaisesRegex(RuntimeError, "no review"):
            desk.confirm("APPLY DEMO")

    def test_undo_preserves_first_batch_and_retires_pending_review(self):
        desk = app.ReversibleDesk()
        desk.begin("slot,score\nDEMO-01,12")
        first = desk.confirm("APPLY DEMO")
        desk.begin("slot,score\nDEMO-03,18")
        desk.confirm("APPLY DEMO")
        desk.begin("slot,score\nDEMO-04,25")
        restored = desk.undo()
        self.assertEqual(restored.cells, first.cells)
        self.assertEqual(restored.revision, 3)
        self.assertIsNone(desk.pending)
        with self.assertRaisesRegex(RuntimeError, "no review"):
            desk.confirm("APPLY DEMO")
        with self.assertRaisesRegex(RuntimeError, "undo unavailable"):
            desk.undo()
