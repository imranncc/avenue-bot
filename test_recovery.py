import unittest

import gradebook as app


class RecoveryTests(unittest.TestCase):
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
