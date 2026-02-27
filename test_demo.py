import unittest
import preview as a


class DemoTests(unittest.TestCase):
    def test_restrict_roster_keys_to_the_demo_namespace(self):
        self.assertEqual(a.slot(" demo-02 "), "DEMO-02")
        for bad in ("123", "DEMO-07", "DEMO-02x"):
            with self.assertRaises(ValueError):
                a.slot(bad)

    def test_validate_percentage_scores_to_two_decimal_places(self):
        self.assertEqual(a.score("0"), 0)
        self.assertEqual(a.score("100.00"), 100)
        for bad in ("", "1e2", "-1", "nan", "10.333", "100.01"):
            with self.assertRaises(ValueError):
                a.score(bad)

    def test_reject_ambiguous_score_sheet_headers(self):
        self.assertEqual(a.read_sheet('slot,score\n"DEMO-01",0'), [["DEMO-01","0"]])
        for text in ['"unclosed', 'slot,score\n"unclosed', "", "score,slot", "slot,score,note"]:
            with self.assertRaises(ValueError):
                a.read_sheet(text)

    def test_keep_malformed_rows_out_of_the_review_log(self):
        self.assertEqual(a.parse(["private","55"]), (None,None,"unknown"))
        self.assertEqual(a.parse(["extra"])[2], "width")
        self.assertEqual(a.parse(["DEMO-01"]), ("DEMO-01",None,"width"))
        self.assertEqual(a.parse([]), (None,None,"width"))
        self.assertEqual(a.parse(["demo-01",""])[2], "invalid")

    def test_mark_every_repeated_slot_as_ambiguous(self):
        rows = [["demo-01","2"],[" DEMO-01 ",""]]
        self.assertEqual([x[2] for x in a.candidates(rows)], ["duplicate"]*2)

    def test_reject_duplicate_roster_entries_before_joining_scores(self):
        with self.assertRaises(ValueError):
            a.roster([("demo-01",None),("DEMO-01","50")])
        self.assertEqual(a.roster([("DEMO-01","0")])["DEMO-01"], 0)

    def test_separate_missing_matches_from_unchanged_and_occupied_slots(self):
        book = {"a":None,"b":0}
        self.assertEqual([a.classify(book,k,v) for k,v in
            [("a",0),("b",0),("b",1),("c",0)]], ["ready","unchanged","occupied","missing"])

    def test_build_an_immutable_row_preview_without_touching_the_roster(self):
        book = {"DEMO-01":None}
        rows = a.preview(book, "slot,score\nDEMO-01,0\nDEMO-02,3")
        self.assertEqual(rows, ((2,"DEMO-01",0,"ready"),(3,"DEMO-02",None,"missing")))
        self.assertIsNone(book["DEMO-01"])

    def test_count_review_outcomes_without_exporting_individual_scores(self):
        self.assertEqual(a.summary(a.preview({"DEMO-01":None},
            "slot,score\nDEMO-01,89\nbad,2")), {"ready":1,"unknown":1})

    def test_block_empty_batches_and_unresolved_rows(self):
        self.assertFalse(a.allowed([]))
        r = (2,"DEMO-01",5,"ready")
        self.assertFalse(a.allowed([r,(3,None,None,"unknown")]))
        self.assertTrue(a.allowed([r,(3,None,None,"unchanged")]))

    def test_freeze_each_review_against_its_starting_roster(self):
        book = {"DEMO-01":None,"DEMO-02":0}
        r = a.Review(book, "slot,score\nDEMO-01,10")
        self.assertFalse(r.stale(dict(reversed(list(book.items())))))
        book["DEMO-02"] = 1
        self.assertTrue(r.stale(book))

    def test_close_a_review_permanently_on_cancellation(self):
        r = a.Review({}, "slot,score")
        r.cancel()
        self.assertEqual(r.state, "canceled")
        with self.assertRaises(RuntimeError):
            r.cancel()

    def test_confirm_an_entire_batch_on_a_fresh_in_memory_copy(self):
        book = {"DEMO-01":None}
        r = a.Review(book, "slot,score\nDEMO-01,0")
        with self.assertRaises(ValueError):
            r.confirm(book,"yes")
        self.assertEqual(r.confirm(book,"APPLY DEMO"), {"DEMO-01":0})
        self.assertIsNone(book["DEMO-01"])
        with self.assertRaises(RuntimeError):
            r.confirm(book,"APPLY DEMO")

    def test_prevent_stale_and_canceled_confirmations_from_replaying(self):
        for cancel in (True,False):
            book = {"DEMO-01":None}
            r = a.Review(book, "slot,score\nDEMO-01,20")
            if cancel:
                r.cancel()
            book["DEMO-01"] = 1
            with self.assertRaises(RuntimeError):
                r.confirm(book,"APPLY DEMO")
            book["DEMO-01"] = None
            with self.assertRaises(RuntimeError):
                r.confirm(book,"APPLY DEMO")

    def test_add_a_mixed_rehearsal_with_an_occupied_slot_and_duplicates(self):
        book, r = a.fixture()
        self.assertEqual(a.summary(r.rows), {"ready":1,"occupied":1,"duplicate":2,"missing":1})
        with self.assertRaises(ValueError):
            r.confirm(book, "APPLY DEMO")
        self.assertIsNone(book["DEMO-01"])

    def test_render_a_numbered_preview_with_masked_blocked_values(self):
        lines = list(a.display(a.fixture()[1]))
        self.assertIn("86.5",lines[0])
        self.assertNotIn("80",lines[1])

    def test_return_a_compact_receipt_for_each_terminal_state(self):
        book, r = a.fixture(True)
        self.assertEqual(a.receipt(r)["applied"], 0)
        updated = r.confirm(book, "APPLY DEMO")
        self.assertEqual(a.receipt(r)["applied"], 2)
        self.assertEqual(updated["DEMO-02"], 0)
        self.assertNotIn("DEMO", str(a.receipt(r)))

    def test_cancel_the_rehearsal_on_interrupted_or_unexpected_input(self):
        for exc in (KeyboardInterrupt, EOFError):
            def stop(_):
                raise exc()
            self.assertEqual(a.rehearse(True, stop, str)[0]["state"], "canceled")
        self.assertEqual(a.rehearse(True, lambda _: "yes", str)[0]["applied"], 0)
        self.assertEqual(a.rehearse(False, self.fail, str)[0]["applied"], 0)

    def test_expose_two_fixed_scenarios_through_the_command_line(self):
        import subprocess, sys, json
        output = subprocess.check_output([sys.executable, "preview.py", "--clean"],
            input="APPLY DEMO\n", text=True, timeout=3)
        self.assertEqual(json.loads(output.splitlines()[-1])["applied"], 2)

    def test_document_the_rehearsal_and_its_privacy_boundary(self):
        from pathlib import Path
        import json
        result, _ = a.rehearse(True, lambda _: "APPLY DEMO", str)
        self.assertIn(json.dumps(result, sort_keys=True), Path("README.md").read_text())

    def test_withhold_every_candidate_for_a_malformed_duplicate(self):
        for bad in ("DEMO-01","DEMO-01,20,extra","DEMO-01,"):
            for pair in (["DEMO-01,5",bad],[bad,"DEMO-01,5"]):
                r = a.Review({"DEMO-01":None},"slot,score\n"+"\n".join(pair))
                self.assertEqual(a.summary(r.rows), {"duplicate":2})
                self.assertFalse(a.allowed(r.rows))
                self.assertTrue(all(row[2] is None for row in r.rows))

    def test_normalize_broken_csv_into_a_single_safe_error(self):
        for raw in ('"hidden', 'slot,score\n"hidden', 'slot,score\n"x"bad,4'):
            with self.assertRaisesRegex(ValueError, "^malformed sheet$"):
                a.read_sheet(raw)

    def test_compare_the_review_outcomes_of_two_fictional_sheets(self):
        from correction import changes
        old = a.fixture()[1]
        new = a.fixture(True)[1]
        diff = changes(old,new)
        self.assertEqual(diff["DEMO-03"], (("duplicate","duplicate"),("ready",)))
        self.assertEqual(diff["DEMO-04"], (("missing",),()))
        self.assertNotIn("DEMO-01",diff)
        self.assertNotIn("86.5",str(diff))

    def test_invalidate_the_prior_review_when_a_replacement_parses(self):
        from correction import replace
        book, old = a.fixture()
        with self.assertRaises(ValueError):
            replace(old, book, 'slot,score\n"broken')
        self.assertEqual(old.state,"open")
        with self.assertRaises(RuntimeError):
            replace(old, {}, "slot,score")
        new = replace(old, book, "slot,score\nDEMO-01,6")
        self.assertEqual((old.state,new.state),("canceled","open"))
        with self.assertRaises(RuntimeError):
            replace(old, book, "slot,score")
        self.assertIsNone(book["DEMO-01"])

    def test_reconcile_applied_counts_against_the_resulting_roster(self):
        from correction import reconciled
        book, review = a.fixture(True)
        result = review.confirm(book,"APPLY DEMO")
        self.assertTrue(reconciled(book,review,result))
        for altered in ({},dict(result, **{"DEMO-01":77}),dict(result, **{"DEMO-02":4})):
            self.assertFalse(reconciled(book,review,altered))

    def test_rehearse_a_correction_through_a_second_confirmation(self):
        import json, subprocess, sys
        for answer, count in [("\n",0),("APPLY DEMO\n",2)]:
            out = subprocess.check_output([sys.executable,"correction.py"],text=True,input=answer,timeout=3)
            result = json.loads(out.splitlines()[-1])
            self.assertEqual(result["applied"],count)
            self.assertNotIn("DEMO-",str(result))

    def test_require_fresh_confirmation_when_only_the_proposed_mark_changes(self):
        from correction import replace, changes
        book = {"DEMO-01":None}
        first = a.Review(book,"slot,score\nDEMO-01,0")
        second = replace(first,book,"slot,score\nDEMO-01,95")
        self.assertEqual(changes(first,second),{})
        self.assertEqual(second.confirm(book,"APPLY DEMO")["DEMO-01"],95)
        with self.assertRaises(RuntimeError):
            first.confirm(book,"APPLY DEMO")

    def test_stale_replacement_never_overwrites(self):
        from correction import replace
        book, old = a.fixture(True)
        book["DEMO-01"] = 0
        with self.assertRaises(RuntimeError):
            replace(old,book,"slot,score")
        self.assertEqual(book["DEMO-01"],0)
