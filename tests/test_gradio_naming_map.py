"""Source ownership checks for an existing Gradio naming map."""

from dataclasses import replace
import os
from pathlib import Path
import unittest

from cbput.analyzers.gradio_naming_map import inspect_naming_ownership
from cbput.naming_ownership import NamingOwner
from cbput.project_analysis import analyze_snapshot
from cbput.project_snapshot import ProjectSnapshot, SourceSnapshot

SOURCE = """
import gradio as gr
labels = {'other': 'Open other'}
data = gr.JSON()
trigger = gr.Button('Trigger')
size = 2
def restore_value():
    return gr.update(value='')
for slot in range(2):
    button = gr.Button('↺', elem_id=f'item_{slot}')
    button.click(fn=restore_value)
ids = ['other']
def refresh():
    return [gr.update(value={item: labels[item] for item in ids})]
trigger.click(fn=refresh, outputs=[data])
script = '''
(data) => {
    for (const [id, label] of Object.entries(data)) {
        const button = document.getElementById(id);
        button.setAttribute('aria-label', label);
    }
}
'''
data.change(inputs=[data], js=script)
"""


class NamingMapTests(unittest.TestCase):
    def inspect(self, source, *, stale=False):
        snapshot = ProjectSnapshot(Path("/synthetic"), (SourceSnapshot("app.py", source.encode()),))
        selected, = analyze_snapshot(snapshot).findings
        if stale:
            selected = replace(selected, source_sha256="0" * 64)
        return inspect_naming_ownership(snapshot, selected)

    def test_source_proof_binds_repeated_ids_to_a_single_writer_and_update(self):
        result = self.inspect(SOURCE)
        self.assertEqual(result.owner, NamingOwner.EXISTING_MAP)
        self.assertEqual(result.element_ids, ("item_0", "item_1"))
        self.assertEqual(result.existing_keys, ("other",))
        self.assertEqual(result.locale_table, "labels")
        start, end = result.map_span
        self.assertEqual(SOURCE.encode()[start:end], b"{item: labels[item] for item in ids}")

    def test_preserves_existing_map_entries_and_refuses_stale_finding(self):
        for source, stale in ((SOURCE.replace("ids = ['other']", "ids = ['item_0']"), False), (SOURCE, True)):
            with self.subTest(stale=stale):
                self.assertEqual(self.inspect(source, stale=stale).owner, NamingOwner.UNRESOLVED)

    def test_missing_writer_ambiguous_callback_or_duplicate_slots_abstains(self):
        for source in (
            SOURCE.replace("data.change(inputs=[data], js=script)", ""),
            SOURCE.replace("    button.click(fn=restore_value)", "    button.click(fn=restore_value)\n    button.click(fn=refresh)"),
            SOURCE.replace("trigger = gr.Button('Trigger')", "trigger = gr.Button('Trigger', elem_id='item_0')"),
        ):
            with self.subTest(source=source):
                self.assertEqual(self.inspect(source).owner, NamingOwner.UNRESOLVED)

    def test_unbounded_naming_component_alias_abstains(self):
        result = self.inspect(SOURCE + "\nother_data = data\n")
        self.assertEqual(result.owner, NamingOwner.UNRESOLVED)

    def test_late_conflicting_map_producer_abstains(self):
        source = SOURCE + "\ndef other():\n    return [gr.update(value={item: labels[item] for item in ids})]\ntrigger.click(fn=other, outputs=[data])\n"
        self.assertEqual(self.inspect(source).owner, NamingOwner.UNRESOLVED)


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd,
                     "Disposable transaction staging requires descriptor-relative file access.")
class NamingMapTransactionTests(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory

        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.root.mkdir()
        self.store = Path(temp.name) / "store"
        self.store.mkdir(mode=0o700)
        self.files = {
            "app.py": SOURCE.replace("labels = {'other': 'Open other'}", "from messages import labels"),
            "messages/__init__.py": """import importlib
from contextvars import ContextVar
locales = ['en', 'fr']
tables = {lang: importlib.import_module(f'messages.words_{lang}').words for lang in locales}
selected = ContextVar('selected', default='en')
class Labels(dict):
    def __getitem__(self, key):
        values = tables.get(selected.get(), tables['en'])
        return values[key] if key in values else tables['en'].get(key, key)
labels = Labels(tables['en'])
""",
            "messages/words_en.py": "words = {\n    'other': 'Open other',\n}\n",
            "messages/words_fr.py": "words = {\n    'other': 'Ouvrir autre',\n}\n",
        }
        for file, content in self.files.items():
            path = self.root / file
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def candidate_inputs(self):
        from cbput.naming_map_correction import NamingMapApproval, NamingMapEvidence, NativeControlObservation
        from cbput.project_snapshot import capture_project

        snapshot = capture_project(self.root)
        selected, = analyze_snapshot(snapshot).findings
        owner = inspect_naming_ownership(snapshot, selected)
        observations = (
            NativeControlObservation("item_0", 0, "page-one", "record-a", "button", "↺", True),
            NativeControlObservation("item_1", 1, "page-one", "record-b", "button", "↺", True),
            NativeControlObservation("item_0", 0, "page-two", "record-c", "button", "↺", True),
        )
        evidence = NamingMapEvidence("a" * 40, tuple((s.file, s.fingerprint) for s in snapshot.sources),
                                     "a" * 64, "b" * 64, "c" * 64, "synthetic Chromium", "en",
                                     owner.writer_sha256, observations)
        approval = NamingMapApproval(evidence.revision, selected.source_sha256,
                                     "Restore item text", "restore_item", "en")
        return snapshot, selected, evidence, approval

    def test_coordinates_map_and_locale_and_rolls_back_failed_browser_check(self):
        from cbput.correction_transaction import stage_and_accept
        from cbput.naming_map_correction import prepare_naming_map_candidate, verify_naming_map_source
        from cbput.source_edits import SourceEditError

        snapshot, selected, evidence, approval = self.candidate_inputs()
        candidate = prepare_naming_map_candidate(snapshot, selected, evidence, approval)
        differential = verify_naming_map_source(snapshot, selected, candidate)
        self.assertTrue(differential.unrelated_findings_preserved)
        self.assertEqual(differential.target_status, "unresolved")
        tx = candidate.transaction
        changes = {f.path: f.after for f in tx.files if f.before != f.after}
        self.assertEqual(set(changes), {"app.py", "messages/words_en.py"})
        self.assertIn(b"labels['restore_item']", changes["app.py"])
        self.assertIn(b"'restore_item': 'Restore item text'", changes["messages/words_en.py"])
        with self.assertRaisesRegex(SourceEditError, "validation failed"):
            stage_and_accept(self.root, self.store, tx, approved_sha256=tx.sha256,
                             validators={"differential_source": lambda _: True,
                                         "independent_contained_browser": lambda _: False})
        self.assertEqual(list(self.store.iterdir()), [])
        self.assertEqual({p: (self.root / p).read_text(encoding="utf-8") for p in self.files}, self.files)

    def test_rejects_stale_scope_adequate_names_and_unapproved_fallback(self):
        from cbput.naming_map_correction import prepare_naming_map_candidate
        from cbput.source_edits import SourceEditError

        snapshot, selected, evidence, approval = self.candidate_inputs()
        valid = evidence.observations
        cases = (
            (replace(evidence, source_fingerprints=evidence.source_fingerprints[:-1]), approval),
            (replace(evidence, observations=(replace(valid[0], accessible_name="Restore"), *valid[1:])), approval),
            (replace(evidence, observations=valid[:-1]), approval),
            (evidence, replace(approval, fallback_locale="fr")),
            (evidence, None),
        )
        for observation, authorization in cases:
            with self.subTest(authorization=authorization), self.assertRaises(SourceEditError):
                prepare_naming_map_candidate(snapshot, selected, observation, authorization)

    def test_rejects_locale_key_collision_in_any_supported_locale(self):
        from cbput.naming_map_correction import prepare_naming_map_candidate
        from cbput.source_edits import SourceEditError

        (self.root / "messages/words_fr.py").write_text("words = {'restore_item': 'Autre'}\n", encoding="utf-8")
        with self.assertRaisesRegex(SourceEditError, "fallback could not be proved"):
            prepare_naming_map_candidate(*self.candidate_inputs())

    def test_rejects_fingerprinted_read_dependency_changed_after_proposal(self):
        from cbput.correction_transaction import stage_and_accept
        from cbput.naming_map_correction import prepare_naming_map_candidate
        from cbput.source_edits import SourceEditError

        candidate = prepare_naming_map_candidate(*self.candidate_inputs())
        (self.root / "messages/words_fr.py").write_text("words = {}\n", encoding="utf-8")
        tx = candidate.transaction
        with self.assertRaisesRegex(SourceEditError, "changed"):
            stage_and_accept(self.root, self.store, tx, approved_sha256=tx.sha256,
                             validators={"differential_source": lambda _: True,
                                         "independent_contained_browser": lambda _: True})
        self.assertEqual(list(self.store.iterdir()), [])

    def test_transaction_requires_both_validation_reports_before_acceptance(self):
        from cbput.correction_transaction import stage_and_accept
        from cbput.naming_map_correction import prepare_naming_map_candidate
        from cbput.source_edits import SourceEditError

        candidate = prepare_naming_map_candidate(*self.candidate_inputs())
        tx = candidate.transaction
        self.assertEqual(len(candidate.evidence_sha256), 64)
        with self.assertRaisesRegex(SourceEditError, "validators"):
            stage_and_accept(self.root, self.store, tx, approved_sha256=tx.sha256,
                             validators={"differential_source": lambda _: True})
        self.assertEqual(list(self.store.iterdir()), [])

        def fixture_browser_validator(stage):
            self.assertIn("labels['restore_item']", (stage / "app.py").read_text(encoding="utf-8"))
            self.assertEqual((stage / "messages/words_fr.py").read_text(encoding="utf-8"),
                             self.files["messages/words_fr.py"])
            return True

        accepted = stage_and_accept(
            self.root, self.store, tx, approved_sha256=tx.sha256,
            validators={"differential_source": lambda _: True,
                        "independent_contained_browser": fixture_browser_validator},
        )
        self.assertEqual(accepted.acceptance_record.read_bytes(), tx.manifest)
        self.assertEqual((self.root / "app.py").read_text(encoding="utf-8"), self.files["app.py"])

    def test_rejects_an_observation_bound_to_a_different_writer(self):
        from cbput.naming_map_correction import prepare_naming_map_candidate
        from cbput.source_edits import SourceEditError

        snapshot, selected, evidence, approval = self.candidate_inputs()
        with self.assertRaisesRegex(SourceEditError, "naming writer"):
            prepare_naming_map_candidate(snapshot, selected, replace(evidence, writer_sha256="0" * 64), approval)
