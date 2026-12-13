"""Source evidence for the component that supplies an accessible name."""

from dataclasses import dataclass
from enum import Enum


class NamingOwner(str, Enum):
    DIRECT_LITERAL = "direct_literal"
    EXISTING_MAP = "existing_map"
    UNSUPPORTED = "unsupported"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class NamingOwnership:
    owner: NamingOwner
    reason: str
    source_file: str
    source_sha256: str
    element_ids: tuple[str, ...] = ()
    id_prefix: str | None = None
    range_expression: str | None = None
    map_span: tuple[int, int] | None = None
    existing_keys: tuple[str, ...] = ()
    locale_table: str | None = None
    callback_line: int | None = None
    writer_lines: tuple[int, ...] = ()
    writer_sha256: str | None = None
    read_files: tuple[str, ...] = ()
