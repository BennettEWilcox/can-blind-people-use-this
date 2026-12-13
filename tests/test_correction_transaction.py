from hashlib import sha256
from pathlib import Path
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cbput.correction_transaction import prepare_transaction, stage_and_accept
from cbput.remediation import SourceEdit
from cbput.source_edits import SourceEditError


class UnsupportedTransactionPlatformTests(unittest.TestCase):
    def test_missing_descriptor_support_refuses_preparation_and_application(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            store = Path(directory) / "store"
            root.mkdir()
            store.mkdir()
            raw = b'text = "before"\r\n'
            (root / "ui.py").write_bytes(raw)
            start = raw.index(b"before")
            edit = SourceEdit("ui.py", start, start + 6, b"before", b"after", sha256(raw).hexdigest())
            with patch.object(os, "supports_dir_fd", set()):
                with self.assertRaisesRegex(SourceEditError, "safe descriptor-relative file access"):
                    prepare_transaction(root, ("ui.py",), (edit,), validation_checks=("source",))
                with self.assertRaisesRegex(SourceEditError, "safe disposable staging primitives"):
                    stage_and_accept(root, store, None, approved_sha256="", validators={})
            self.assertEqual((root / "ui.py").read_bytes(), raw)
            self.assertFalse(list(store.iterdir()))


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd,
                     "Disposable transaction staging requires descriptor-relative file access.")
class CorrectionTransactionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "baseline"
        self.store = Path(temporary.name) / "store"
        self.root.mkdir()
        self.store.mkdir(mode=0o700)
        self.content = {
            "ui.py": b'text = "before"\n',
            "assets/dialog.js": b'const state = "before";\n',
            "assets/dialog.css": b'.before { color: red; }\n',
            "reference.txt": b'unrelated\n',
        }
        for path, value in self.content.items():
            file = self.root / path
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(value)
        self.edits = tuple(self.edit(path, b"before", b"after")
                           for path in self.content if path != "reference.txt")

    def edit(self, path, old, new):
        source = self.content[path]
        location = source.index(old)
        return SourceEdit(path, location, location + len(old), old, new, sha256(source).hexdigest())

    def prepare(self, edits=None):
        return prepare_transaction(self.root, self.content, self.edits if edits is None else edits,
                                   validation_checks=("source", "runtime"))

    def accept(self, transaction, validators):
        return stage_and_accept(self.root, self.store, transaction,
                                approved_sha256=transaction.sha256, validators=validators)

    def test_all_edits_are_accepted_as_one_candidate_with_untouched_read_set(self):
        transaction = self.prepare()
        self.assertEqual(transaction.sha256, self.prepare(self.edits[::-1]).sha256)
        invoked = []

        def validate(checkout):
            invoked.append(checkout)
            self.assertFalse((checkout.parent / "accepted.json").exists())
            self.assertEqual((checkout / "assets/dialog.css").read_bytes(), b".after { color: red; }\n")
            return True

        result = self.accept(transaction, {"source": validate, "runtime": validate})
        self.assertEqual(invoked, [result.checkout, result.checkout])
        self.assertEqual(result.acceptance_record.read_bytes(), transaction.manifest)
        for path, expected in self.content.items():
            self.assertEqual((self.root / path).read_bytes(), expected)
        self.assertEqual((result.checkout / "reference.txt").read_bytes(), self.content["reference.txt"])

    def test_overlapping_edits_and_stale_read_dependency_are_rejected(self):
        with self.assertRaisesRegex(SourceEditError, "conflicting"):
            self.prepare(self.edits + (self.edits[0],))
        transaction = self.prepare()
        (self.root / "reference.txt").write_bytes(b"new context")
        with self.assertRaisesRegex(SourceEditError, "changed"):
            self.accept(transaction, {"source": lambda _: True, "runtime": lambda _: True})
        self.assertEqual(list(self.store.iterdir()), [])

    def test_missing_approval_or_required_validator_creates_no_checkout(self):
        transaction = self.prepare()
        with self.assertRaisesRegex(SourceEditError, "Approval"):
            stage_and_accept(self.root, self.store, transaction, approved_sha256="bad", validators={})
        with self.assertRaisesRegex(SourceEditError, "Required validators"):
            self.accept(transaction, {"source": lambda _: True})
        self.assertEqual(list(self.store.iterdir()), [])

    def test_validator_failure_and_unexpected_runtime_writes_roll_back_stage(self):
        def creates_extra(checkout):
            (checkout / "unexpected.txt").write_bytes(b"runtime output")
            return True

        transaction = self.prepare()
        for validator, message in ((lambda _: False, "validation failed"),
                                   (creates_extra, "unexpected paths")):
            with self.subTest(message=message), self.assertRaisesRegex(SourceEditError, message):
                self.accept(transaction, {"source": lambda _: True, "runtime": validator})
            self.assertEqual(list(self.store.iterdir()), [])
        self.assertEqual((self.root / "ui.py").read_bytes(), self.content["ui.py"])

    def test_failed_publication_has_no_accepted_record(self):
        transaction = self.prepare()
        with patch("cbput.correction_transaction.os.link", side_effect=OSError("injected failure")):
            with self.assertRaisesRegex(SourceEditError, "injected failure"):
                self.accept(transaction, {"source": lambda _: True, "runtime": lambda _: True})
        self.assertEqual(list(self.store.iterdir()), [])

    def test_paths_reject_links_and_case_collisions(self):
        os.link(self.root / "reference.txt", self.root / "hardlink.txt")
        for paths in (tuple(self.content), (*self.content, "Assets/other.css")):
            with self.subTest(paths=paths), self.assertRaises(SourceEditError):
                prepare_transaction(self.root, paths, self.edits, validation_checks=("source",))
        (self.root / "hardlink.txt").unlink()
        (self.root / "alias.txt").symlink_to("reference.txt")
        with self.assertRaises(SourceEditError):
            prepare_transaction(self.root, (*self.content, "alias.txt"), self.edits,
                                validation_checks=("source",))

    def test_interruption_after_publication_keeps_the_complete_candidate(self):
        real_link = os.link

        def interrupt_after_link(*args, **kwargs):
            real_link(*args, **kwargs)
            raise KeyboardInterrupt

        transaction = self.prepare()
        with patch("cbput.correction_transaction.os.link", side_effect=interrupt_after_link):
            with self.assertRaises(KeyboardInterrupt):
                self.accept(transaction, {"source": lambda _: True, "runtime": lambda _: True})
        container, = self.store.iterdir()
        self.assertEqual((container / "accepted.json").read_bytes(), transaction.manifest)
        self.assertEqual((container / "checkout/ui.py").read_bytes(), b'text = "after"\n')
