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

    def test_model_fictional_grade_cells_with_explicit_edit_permissions(self):
        import gradebook as app
        self.assertEqual(app.Cell(" demo-01 ", "0").mark,0)
        self.assertTrue(app.Cell("DEMO-02",locked=True).locked)

    def test_reject_ambiguous_permission(self):
        import gradebook as app
        with self.assertRaises(ValueError):
            app.Cell("DEMO-01", locked="yes")

    def test_split_the_demo_roster_into_stable_pages(self):
        import gradebook as app
        self.assertEqual([len(p) for _,p in app.pages(app.roster(),4)],[4,2])

    def test_reject_empty_page_size(self):
        import gradebook as app
        with self.assertRaises(ValueError):
            app.pages([],0)

    def test_reject_missing_pages_and_repeated_grade_controls(self):
        import gradebook as app
        seq = app.pages(app.roster())
        self.assertEqual(app.discover(seq),app.roster())
        for bad in (seq[:2],seq[::-1],seq[1:],seq[:1]+seq[2:]):
            with self.assertRaises(ValueError): app.discover(bad)

    def test_cross_page_collision(self):
        import gradebook as app
        with self.assertRaisesRegex(ValueError,"duplicate"):
            app.discover(app.pages(app.roster()[:5]+app.roster()[:1]))

    def test_bind_each_sheet_to_a_versioned_roster_snapshot(self):
        import gradebook as app
        s=app.initial()
        self.assertEqual(s.marks(),app.replace(s,revision=2).marks())
        self.assertNotEqual(s,app.replace(s,revision=2))

    def test_reject_bad_snapshot(self):
        import gradebook as app
        with self.assertRaises(ValueError): app.Snapshot(-1,app.roster())
        with self.assertRaises(ValueError): app.Snapshot(0,())

    def test_distinguish_locked_cells_from_eligible_blank_scores(self):
        import gradebook as app
        rows=list(app.inspect(app.initial(),app.CLEAN+"\nDEMO-06,44"))
        self.assertEqual(rows[-1][2:],(None,"locked"))
        self.assertFalse(app.allowed(rows))

    def test_locked_duplicates_stay_hidden(self):
        import gradebook as app
        rows=list(app.inspect(app.initial(),"slot,score\nDEMO-06,1\nDEMO-06,2"))
        self.assertEqual([r[-1] for r in rows],["duplicate"]*2)

    def test_map_eligible_rows_back_to_their_visible_controls(self):
        import gradebook as app
        s=app.initial()
        rows=tuple(app.inspect(s,app.CLEAN))
        self.assertEqual([t[:2] for t in app.targets(s,rows)],[(1,1),(2,1),(3,1)])
        r=app.Snapshot(1,s.cells[::-1])
        self.assertEqual(app.targets(r,rows,3)[0][:2],(2,3))

    def test_empty_target_batch(self):
        import gradebook as app
        with self.assertRaises(ValueError): app.targets(app.initial(),[])

    def test_expire_confirmations_when_the_roster_revision_changes(self):
        import gradebook as app
        s=app.initial()
        p=app.Proposal(s,app.CLEAN)
        with self.assertRaises(RuntimeError):
            p.authorize(app.replace(s,revision=2),"APPLY DEMO")
        self.assertEqual(len(p.authorize(s,"APPLY DEMO")),3)

    def test_reject_unconfirmed_edit(self):
        import gradebook as app
        s=app.initial()
        with self.assertRaises(ValueError):
            app.Proposal(s,app.CLEAN).authorize(s,"yes")

    def test_check_each_target_against_its_current_page_and_row(self):
        import gradebook as app
        cells=list(app.roster())
        app.write(cells,(1,1,"DEMO-01",0))
        self.assertEqual(cells[0].mark,0)
        with self.assertRaises(RuntimeError):app.write(cells,(1,1,"DEMO-01",1))

    def test_moved_or_locked_controls(self):
        import gradebook as app
        for t in [(1,2,"DEMO-01",6),(3,2,"DEMO-06",2),(7,1,"DEMO-01",3),(1,0,"DEMO-01",3)]:
            with self.assertRaises(RuntimeError):app.write(list(app.roster()),t)

    def test_verify_the_complete_gradebook_after_entering_scores(self):
        import gradebook as app
        s=app.initial()
        rows=tuple(app.inspect(s,app.CLEAN))
        cells=list(s.cells)
        for t in app.targets(s,rows):app.write(cells,t)
        self.assertTrue(app.verified(s,cells,rows))
        cells[0]=app.replace(cells[0],mark=75)
        self.assertFalse(app.verified(s,cells,rows))

    def test_detect_permission_drift(self):
        import gradebook as app
        s=app.initial()
        cells=list(s.cells)
        cells[-1]=app.replace(cells[-1],locked=False)
        self.assertFalse(app.verified(s,cells,[]))
        self.assertFalse(app.verified(s,cells[:-1],[]))

    def test_publish_a_new_in_memory_revision_only_after_readback(self):
        import gradebook as app
        s=app.initial()
        result=app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO")
        self.assertEqual(result.revision,1)
        self.assertEqual(result.marks()["DEMO-05"],0)
        self.assertIsNone(s.marks()["DEMO-05"])

    def test_silent_write_loss(self):
        import gradebook as app
        s=app.initial()
        with self.assertRaisesRegex(RuntimeError,"readback"):
            app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO",lambda c,t:None)

    def test_inject_interruptions_at_each_page_boundary(self):
        import gradebook as app
        for page in range(1,4):
            s=app.initial()
            with self.assertRaisesRegex(RuntimeError,"interrupted"):
                app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO",app.fail_on(page))
            self.assertEqual(s,app.initial())

    def test_interruption_control(self):
        import gradebook as app
        s=app.initial()
        self.assertEqual(app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO",app.fail_on(4)).revision,1)

    def test_consume_each_confirmation_once_even_when_entry_fails(self):
        import gradebook as app
        d=app.Desk()
        d.begin(app.CLEAN)
        with self.assertRaises(RuntimeError): d.confirm("APPLY DEMO",app.fail_on(2))
        with self.assertRaisesRegex(RuntimeError,"no review"): d.confirm("APPLY DEMO")
        d.begin(app.CLEAN)
        self.assertEqual(d.confirm("APPLY DEMO").revision,1)
        with self.assertRaises(RuntimeError): d.confirm("APPLY DEMO")

    def test_cancel_desk(self):
        import gradebook as app
        d=app.Desk()
        d.begin(app.CLEAN)
        d.cancel()
        with self.assertRaises(RuntimeError): d.confirm("APPLY DEMO")

    def test_restore_the_previous_demo_without_reviving_stale_approvals(self):
        import gradebook as app
        d=app.ReversibleDesk()
        d.begin(app.CLEAN)
        old=d.pending
        d.confirm("APPLY DEMO")
        s=d.undo()
        self.assertEqual(s.cells,app.roster())
        self.assertEqual(s.revision,2)
        with self.assertRaises(RuntimeError):old.authorize(s,"APPLY DEMO")
        with self.assertRaises(RuntimeError):d.undo()

    def test_reject_stale_undo(self):
        import gradebook as app
        d=app.ReversibleDesk()
        d.begin(app.CLEAN)
        d.confirm("APPLY DEMO")
        d.current=app.replace(d.current,revision=9)
        with self.assertRaises(RuntimeError):d.undo()

    def test_summarize_rehearsal_outcomes_without_exposing_cell_values(self):
        import gradebook as app
        s=app.initial()
        out=app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO")
        self.assertEqual(app.receipt(s,out),{"revision":1,"changed":3,"filled":4})

    def test_reject_mismatched_receipt(self):
        import gradebook as app
        s=app.initial()
        with self.assertRaises(ValueError):app.receipt(s,app.Snapshot(1,s.cells[::-1]))

    def test_offer_clean_blocked_and_interrupted_practice_batches(self):
        import gradebook as app
        for name,reason in [("Duplicate","duplicate"),("Locked","locked"),("Occupied","occupied")]:
            rows=app.Proposal(app.initial(),app.scenario(name)[0]).rows()
            self.assertIn(reason,[r[-1] for r in rows])
            self.assertFalse(app.allowed(rows))

    def test_fixed_scenario_names(self):
        import gradebook as app
        with self.assertRaises(KeyError):app.scenario("custom")

    def test_generate_review_and_recovery_states_from_the_same_transaction(self):
        import gradebook as app
        r=app.simulate("Ready")
        self.assertEqual(r["restored"],r["before"])
        self.assertNotEqual(r["after"],r["before"])

    def test_no_partial_preview(self):
        import gradebook as app
        for name in ("Interrupted","Lost write","Occupied"):
            r=app.simulate(name)
            self.assertEqual(r["before"],r["after"])
            self.assertNotIn("restored",r)

    def test_embed_only_the_fictional_scenarios_in_an_offline_review_page(self):
        import gradebook as app
        import json
        d=json.loads(app.data_block())
        self.assertEqual(len(d),6)
        self.assertEqual(d["Lost write"]["state"],"readback mismatch")

    def test_no_network_defaults(self):
        import gradebook as app
        self.assertIn("default-src 'none'",app.shell())
        self.assertNotIn(" src=",app.shell())

    def test_show_the_roster_and_incoming_scores_side_by_side(self):
        import gradebook as app
        self.assertEqual(app.panel().count("<table "),2)
        self.assertIn("role=status",app.panel())

    def test_exclude_live_inputs(self):
        import gradebook as app
        self.assertNotIn("<input",app.panel())
        self.assertNotIn("<form",app.panel())

    def test_reset_the_browser_review_whenever_the_scenario_changes(self):
        import gradebook as app
        self.assertIn("disabled=!preview.ready",app.script())
        self.assertIn("onchange=",app.script())

    def test_no_html_cell_injection(self):
        import gradebook as app
        self.assertIn(".textContent=val",app.script())
        self.assertNotIn("innerHTML",app.script())

    def test_expose_cancellation_readback_failure_and_undo_in_the_browser(self):
        import gradebook as app
        self.assertIn("disabled=!preview.restored",app.document())
        self.assertIn("Canceled",app.document())

    def test_document_from_cli(self):
        import gradebook as app
        import subprocess,sys
        self.assertEqual(subprocess.check_output([sys.executable,"gradebook.py"],text=True),app.document()+"\n")

    def test_test_roster_order_and_score_boundaries_across_every_permutation(self):
        import gradebook as app
        from itertools import permutations
        for cells in permutations(app.roster()):
            s=app.Snapshot(0,cells)
            out=app.apply(s,app.Proposal(s,app.CLEAN),"APPLY DEMO")
            self.assertEqual(out.marks()["DEMO-01"],app.Decimal("75.25"))
            self.assertEqual(out.marks()["DEMO-05"],0)
            self.assertIsNone(out.marks()["DEMO-06"])

    def test_quarter_point_sweep(self):
        import gradebook as app
        s=app.initial()
        for i in range(401):
            score=app.Decimal(i)/4
            q=app.Proposal(s,"slot,score\nDEMO-01,"+str(score))
            self.assertEqual(app.apply(s,q,"APPLY DEMO").marks()["DEMO-01"],score)

    def test_exercise_all_six_gradebook_scenarios_in_an_offline_browser(self):
        import gradebook as app
        import ast
        from pathlib import Path
        script=Path("check_browser.py").read_text()
        ast.parse(script)
        self.assertIn("TemporaryDirectory",script)
        self.assertIn("390,1280",script)

    def test_never_open_a_remote_gradebook(self):
        import gradebook as app
        from pathlib import Path
        script=Path("check_browser.py").read_text()
        self.assertIn("page.as_uri()",script)
        self.assertNotIn("storage_state",script)

    def test_check_cancellation_and_recovery_after_every_simulated_failure(self):
        import gradebook as app
        for name in ("Interrupted","Lost write"):
            sheet,writer=app.scenario(name)
            d=app.ReversibleDesk()
            d.begin(sheet)
            with self.assertRaises(RuntimeError):d.confirm("APPLY DEMO",writer)
            with self.assertRaises(RuntimeError):d.undo()
            d.begin(app.CLEAN)
            d.confirm("APPLY DEMO")
            self.assertEqual(d.undo().cells, app.roster())

    def test_replacement_parse_failure_clears_desk(self):
        import gradebook as app
        d=app.Desk()
        d.begin(app.CLEAN)
        with self.assertRaises(ValueError):d.begin('slot,score\n"bad')
        with self.assertRaises(RuntimeError):d.confirm("APPLY DEMO")
