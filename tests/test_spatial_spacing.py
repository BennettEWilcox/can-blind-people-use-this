from dataclasses import replace
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cbput.correction_transaction import stage_and_accept
from cbput.source_edits import SourceEditError
from cbput.spatial_spacing import (
    SpacingDeclaration, SpacingObservation, SpacingPair, prepare_spacing_correction,
)


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd,
                     "Requires safe descriptor-relative transaction operations.")
class SpatialSpacingTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "baseline"
        self.root.mkdir()
        self.store = self.root.parent / "private"
        self.store.mkdir(mode=0o700)
        self.source = self.root / "Controls.tsx"
        self.set_source(b'const bar = <div className="flex gap-1"><button /></div>;\r\n')
        self.artifacts = {}
        for role in ("stylesheet", "dependencies", "baseline", "trial"):
            name = role + ".txt"
            raw = role.encode()
            (self.root / name).write_bytes(raw)
            self.artifacts[role] = name, sha256(raw).hexdigest()
        self.observation = SpacingObservation(
            "compact", 4, 6, True, (SpacingPair(18, 18, 18, 18, 22),),
        )
        self.utilities = {b"gap-1": 4, b"gap-1.5": 6, b"gap-2": 8}

    def set_source(self, content):
        self.source.write_bytes(content)
        start = content.index(b"className")
        end = content.index(b">", start)
        self.declaration = SpacingDeclaration(
            self.source.name, sha256(content).hexdigest(), start, end, 1, True,
        )

    def plan(self, declaration=None, observations=None):
        return prepare_spacing_correction(
            self.root, declaration or self.declaration,
            observations or (self.observation,), self.utilities, self.artifacts,
        )

    def test_minimum_scoped_patch_preserves_other_bytes(self):
        patch, transaction = self.plan()
        edit = next(f for f in transaction.files if f.path == self.source.name)
        self.assertEqual(edit.after, edit.before.replace(b"gap-1", b"gap-1.5"))
        self.assertIn(b"+const bar", patch)
        self.assertIn(b"gap-1.5", patch)
        self.assertEqual(self.source.read_bytes(), edit.before)

    def test_source_and_runtime_artifacts_must_be_fresh(self):
        (self.root / "baseline.txt").write_bytes(b"stale")
        with self.assertRaisesRegex(SourceEditError, "evidence fingerprint"):
            self.plan()
        self.source.write_bytes(self.source.read_bytes() + b" ")
        with self.assertRaisesRegex(SourceEditError, "source fingerprint"):
            self.plan()

    def test_ambiguous_owner_and_unverified_layout_abstain(self):
        for declaration in (replace(self.declaration, ownership_count=2),
                            replace(self.declaration, static_exclusive_layout=False)):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(SourceEditError, "ownership"):
                self.plan(declaration)
        with self.assertRaisesRegex(SourceEditError, "unverified layout"):
            self.plan(observations=(replace(self.observation, preserves_context=False),))

    def test_competing_gap_variants_and_dynamic_attribute_abstain(self):
        for attr in (b'className="gap-1 md:gap-2"', b'className={themeGap}',
                     b'className="gap-1 [gap:8px]"', b'className="gap-1 [--spacing:3px]"'):
            self.set_source(b'const bar = <div ' + attr + b'><button /></div>;')
            with self.subTest(attr=attr), self.assertRaises(SourceEditError):
                self.plan()

    def test_adequate_and_inconsistent_geometry_are_rejected(self):
        adequate = replace(self.observation, pairs=(SpacingPair(20, 20, 20, 20, 24),))
        with self.assertRaisesRegex(SourceEditError, "No demonstrated"):
            self.plan(observations=(adequate,))
        inconsistent = replace(self.observation, pairs=(SpacingPair(18, 18, 18, 18, 23),))
        with self.assertRaisesRegex(SourceEditError, "inconsistent"):
            self.plan(observations=(inconsistent,))

    def test_refuses_smaller_trial_and_duplicate_context(self):
        with self.assertRaisesRegex(SourceEditError, "lacks independent"):
            self.plan(observations=(replace(self.observation, independently_tested_gap=5),))
        with self.assertRaisesRegex(SourceEditError, "Unique"):
            self.plan(observations=(self.observation, self.observation))

    def test_failed_validation_rolls_back_and_stale_scope_fails_closed(self):
        _, transaction = self.plan()
        original = self.source.read_bytes()
        kwargs = {"approved_sha256": transaction.sha256,
                  "validators": {"independent-spatial-acceptance": lambda stage: False}}
        with self.assertRaisesRegex(SourceEditError, "Required transaction validation failed"):
            stage_and_accept(self.root, self.store, transaction, **kwargs)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(list(self.store.iterdir()), [])
        (self.root / "trial.txt").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(SourceEditError, "content or mode changed"):
            stage_and_accept(self.root, self.store, transaction, **kwargs)
        self.assertEqual(list(self.store.iterdir()), [])
