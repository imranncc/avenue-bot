import unittest

import gradebook as app


class BoundaryTests(unittest.TestCase):
    def test_page_numbers_are_integers(self):
        pages = app.pages(app.roster())
        for number in (True, 1.0):
            with self.subTest(number=number), self.assertRaises(ValueError):
                app.discover(((number, pages[0][1]), *pages[1:]))
        self.assertEqual(app.discover(pages), app.roster())

    def test_bad_coordinates_leave_the_copy_alone(self):
        for page, row in ((True, 1), (1, True), (1.0, 1), (1, 1.0)):
            cells = list(app.roster())
            with self.subTest(page=page, row=row), self.assertRaisesRegex(
                RuntimeError, "missing control"
            ):
                app.write(cells, (page, row, "DEMO-01", 25))
            self.assertEqual(tuple(cells), app.roster())

    def test_writer_cannot_start_a_nested_review(self):
        desk = app.ReversibleDesk()
        desk.begin(app.CLEAN)

        def nested(cells, target):
            app.write(cells, target)
            desk.begin(app.CLEAN)

        with self.assertRaisesRegex(RuntimeError, "write in progress"):
            desk.confirm("APPLY DEMO", nested)
        self.assertEqual(desk.current, app.initial())
        self.assertIsNone(desk.pending)
        desk.begin(app.CLEAN)
        self.assertEqual(desk.confirm("APPLY DEMO").revision, 1)

    def test_writer_cannot_undo_a_previous_batch(self):
        desk = app.ReversibleDesk()
        desk.begin(app.CLEAN)
        saved = desk.confirm("APPLY DEMO")
        desk.begin("slot,score\nDEMO-04,7")

        def nested(cells, target):
            desk.undo()
            app.write(cells, target)

        with self.assertRaisesRegex(RuntimeError, "write in progress"):
            desk.confirm("APPLY DEMO", nested)
        self.assertEqual(desk.current, saved)
        self.assertEqual(desk.undo().cells, app.roster())
