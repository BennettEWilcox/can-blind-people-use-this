"""Plan coordinated naming-map changes against independently captured evidence."""

from collections import Counter
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import re

from cbput.analyzers.gradio_naming_map import inspect_naming_ownership
from cbput.correction_transaction import CorrectionTransaction, prepare_transaction
from cbput.naming_map_locale import prove_locale_fallback
from cbput.naming_ownership import NamingOwner
from cbput.project_analysis import analyze_snapshot
from cbput.project_snapshot import capture_project
from cbput.remediation import SourceEdit
from cbput.rules.gradio import has_readable_text
from cbput.source_edits import SourceEditError


@dataclass(frozen=True)
class NativeControlObservation:
    element_id: str
    slot: int
    state_id: str
    record_id: str
    role: str
    accessible_name: str
    effect_verified: bool


@dataclass(frozen=True)
class NamingMapEvidence:
    revision: str
    source_fingerprints: tuple[tuple[str, str], ...]
    assets_sha256: str
    dependencies_sha256: str
    browser_sha256: str
    browser_version: str
    locale: str
    writer_sha256: str
    observations: tuple[NativeControlObservation, ...]


@dataclass(frozen=True)
class NamingMapApproval:
    revision: str
    source_sha256: str
    name: str
    locale_key: str
    fallback_locale: str


@dataclass(frozen=True)
class NamingMapCandidate:
    revision: str
    locale_key: str
    name: str
    transaction: CorrectionTransaction
    evidence_sha256: str


@dataclass(frozen=True)
class NamingMapDifferential:
    unrelated_findings_preserved: bool
    target_status: str


_REQUIRED_CHECKS = ("differential_source", "independent_contained_browser")


def _verify_baseline_evidence(evidence, ownership):
    if not all(re.fullmatch(r"[0-9a-f]{64}", value) for value in (
        evidence.assets_sha256, evidence.dependencies_sha256, evidence.browser_sha256,
    )):
        raise SourceEditError("Runtime artifact fingerprints are incomplete.")
    if (not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", evidence.revision)
            or not evidence.browser_version.strip() or not evidence.locale.strip()
            or evidence.writer_sha256 != ownership.writer_sha256):
        raise SourceEditError("Runtime evidence does not match the naming writer or environment.")
    seen = {}
    records = {}
    for item in evidence.observations:
        if (type(item.slot) is not int or not 0 <= item.slot < len(ownership.element_ids)
                or item.element_id != ownership.element_ids[item.slot] or item.role != "button"
                or not item.state_id.strip() or not item.record_id.strip()
                or has_readable_text(item.accessible_name) or item.effect_verified is not True):
            raise SourceEditError("A runtime observation is ambiguous, already named, or unverified.")
        identity = item.state_id, item.slot
        if identity in seen or (item.state_id, item.record_id) in records:
            raise SourceEditError("Runtime evidence repeats a physical slot or logical record.")
        seen[identity] = item.record_id
        records[item.state_id, item.record_id] = item.slot
    ends = {0, len(ownership.element_ids) - 1}
    if not ends.issubset({slot for _, slot in seen}):
        raise SourceEditError("Runtime evidence does not cover the renderer boundaries.")
    if max((len({record for (_, i), record in seen.items() if i == slot})
            for slot in ends), default=0) < 2:
        raise SourceEditError("No reused slot was tied to distinct logical records.")


def prepare_naming_map_candidate(snapshot, selected, evidence, approval):
    """Generate exact approved edits. Independent validation still gates acceptance."""
    if not isinstance(approval, NamingMapApproval):
        raise SourceEditError("Explicit naming and fallback approval is required.")
    if (approval.revision != evidence.revision or approval.source_sha256 != selected.source_sha256
            or approval.name != approval.name.strip() or not approval.name.isprintable()
            or not has_readable_text(approval.name)
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", approval.locale_key) is None):
        raise SourceEditError("Exact naming approval does not match this candidate.")
    if capture_project(snapshot.root) != snapshot:
        raise SourceEditError("The source inventory or snapshot changed.")
    owner = inspect_naming_ownership(snapshot, selected)
    if owner.owner is not NamingOwner.EXISTING_MAP:
        raise SourceEditError(owner.reason)
    _verify_baseline_evidence(evidence, owner)
    if not set(owner.read_files).issubset(dict(evidence.source_fingerprints)):
        raise SourceEditError("The runtime source fingerprint scope is incomplete.")
    fallback = prove_locale_fallback(snapshot, owner, approval.locale_key)
    if (fallback is None or fallback.locale != approval.fallback_locale
            or evidence.locale not in fallback.supported_locales):
        raise SourceEditError("The explicitly approved locale fallback could not be proved.")
    source = next(item for item in snapshot.sources if item.file == owner.source_file)
    start, end = owner.map_span
    existing = source.content[start:end]
    slot = "_cbput_slot"
    if owner.locale_table == slot or re.search(rf"\b{slot}\b", owner.range_expression):
        raise SourceEditError("Generated map slot would shadow an existing binding.")
    extension = (
        f" | {{f'{owner.id_prefix}{{{slot}}}': {owner.locale_table}[{approval.locale_key!r}]"
        f" for {slot} in {owner.range_expression}}}"
    ).encode("utf-8")
    edits = (
        SourceEdit(source.file, start, end, existing, b"(" + existing + extension + b")", source.fingerprint),
        SourceEdit(fallback.target_file, fallback.insert_at, fallback.insert_at, b"",
                   f"\n    {approval.locale_key!r}: {approval.name!r},".encode("utf-8"),
                   fallback.target_sha256),
    )
    transaction = prepare_transaction(
        snapshot.root, tuple(path for path, _ in evidence.source_fingerprints), edits,
        validation_checks=_REQUIRED_CHECKS,
    )
    actual = tuple((file.path, sha256(file.before).hexdigest()) for file in transaction.files)
    if actual != tuple(sorted(evidence.source_fingerprints)) or capture_project(snapshot.root) != snapshot:
        raise SourceEditError("Runtime evidence is stale or refers to different source bytes.")
    evidence_bytes = json.dumps(asdict(evidence), sort_keys=True, separators=(",", ":")).encode("utf-8")
    return NamingMapCandidate(
        evidence.revision, approval.locale_key, approval.name, transaction, sha256(evidence_bytes).hexdigest(),
    )


def verify_naming_map_source(snapshot, selected, candidate):
    """Compare the approved transaction's exact Python bytes without accepting it."""
    files = {file.path: file for file in candidate.transaction.files}
    if any(item.file not in files or files[item.file].before != item.content for item in snapshot.sources):
        raise SourceEditError("The transaction does not preserve the audited source snapshot.")
    before = analyze_snapshot(snapshot).findings
    if selected not in before:
        raise SourceEditError("The selected finding could not be reproduced.")
    corrected = replace(snapshot, sources=tuple(
        replace(source, content=files[source.file].after) for source in snapshot.sources
    ))
    after = analyze_snapshot(corrected).findings
    original = selected.finding
    before_unrelated = Counter(item.finding for item in before if item != selected)
    after_unrelated = Counter()
    target_statuses = []
    for item in after:
        finding = item.finding
        if (finding.file, finding.line, finding.column, finding.rule_id) == (
            original.file, original.line, original.column, original.rule_id,
        ):
            target_statuses.append(finding.remediation_status)
        else:
            after_unrelated[finding] += 1
    if before_unrelated != after_unrelated or len(target_statuses) != 1:
        raise SourceEditError("The map edit changed unrelated findings or lost the source control.")
    return NamingMapDifferential(True, target_statuses[0])
