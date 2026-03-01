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
