import unittest
import preview as a


class DemoTests(unittest.TestCase):
    def test_restrict_roster_keys_to_the_demo_namespace(self):
        self.assertEqual(a.slot(" demo-02 "), "DEMO-02")
        for bad in ("123", "DEMO-07", "DEMO-02x"):
            with self.assertRaises(ValueError):
                a.slot(bad)
