"""Repository-owned Review Studio review policy."""

import fnmatch
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

from review_studio.handlers.models import FindingSeverity

CONFIG_PATH: Final[str] = ".review-studio/config.toml"
DEFAULT_TRIAGE_MODEL: Final[str] = "deterministic"
MAX_RULES: Final[int] = 100
VALID_SEVERITIES: Final[frozenset[str]] = frozenset(
    {"critical", "high", "medium", "low", "info"}
)


@dataclass(frozen=True, slots=True)
class ReviewRule:
    """One repository-owned review rule exposed to deterministic and AI review."""

    id: str
    description: str
    severity: FindingSeverity
    paths: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ReviewConfig:
    """Validated, bounded review policy loaded from the selected repository."""

    version: int = 1
    provider: str | None = None
    review_model: str | None = None
    triage_model: str = DEFAULT_TRIAGE_MODEL
    context: str = ""
    ignore: tuple[str, ...] = ()
    rules: tuple[ReviewRule, ...] = ()
    source: str | None = None

    def is_ignored(self, path: str) -> bool:
        """Return whether path matches one configured ignore glob."""
        normalized = path.replace("\\", "/")
        return any(
            fnmatch.fnmatch(normalized, pattern)
            or fnmatch.fnmatch(normalized, pattern.removeprefix("**/"))
            for pattern in self.ignore
        )

    def rules_for(self, path: str) -> tuple[ReviewRule, ...]:
        """Return rules whose path scope includes path."""
        return tuple(
            rule
            for rule in self.rules
            if not rule.paths
            or any(
                fnmatch.fnmatch(path, pattern)
                or fnmatch.fnmatch(path, pattern.removeprefix("**/"))
                for pattern in rule.paths
            )
        )


def _string(value: object, *, field: str, maximum: int = 4_000) -> str:
    if not isinstance(value, str) or len(value) > maximum:
        raise ValueError(  # noqa: TRY003
            f"Review Studio config field {field} must be a bounded string."  # noqa: EM102
        )
    return value.strip()


def _optional_string(value: object, *, field: str, maximum: int = 4_000) -> str | None:
    if value is None:
        return None
    return _string(value, field=field, maximum=maximum) or None


def _patterns(value: object, *, field: str, maximum: int = 100) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or len(cast("list[object]", value)) > maximum:
        raise ValueError(  # noqa: TRY003
            f"Review Studio config field {field} must be a bounded string list."  # noqa: EM102
        )
    items = cast("list[object]", value)
    values = tuple(_string(item, field=field, maximum=240) for item in items)
    if any(not item for item in values):
        raise ValueError(  # noqa: TRY003
            f"Review Studio config field {field} cannot contain empty patterns."  # noqa: EM102
        )
    return values


def _rule(value: object) -> ReviewRule:
    if not isinstance(value, dict):
        raise TypeError("Review Studio config rules must be tables.")  # noqa: EM101, TRY003
    table = cast("dict[str, object]", value)
    rule_id = _string(table.get("id"), field="rules.id", maximum=96)
    description = _string(table.get("description"), field="rules.description")
    severity = _string(
        table.get("severity", "warning"), field="rules.severity", maximum=16
    )
    if severity == "warning":
        severity = "medium"
    if severity not in VALID_SEVERITIES:
        raise ValueError(  # noqa: TRY003
            f"Unsupported Review Studio rule severity: {severity}"  # noqa: EM102
        )
    return ReviewRule(
        id=rule_id,
        description=description,
        severity=cast("FindingSeverity", severity),
        paths=_patterns(table.get("paths"), field="rules.paths"),
    )


def load_review_config(root: Path) -> ReviewConfig:
    """Load optional repository policy; invalid policy fails closed to defaults."""
    path = (root / CONFIG_PATH).resolve()
    try:
        _ = path.relative_to(root.resolve())
        raw = cast(
            "dict[str, object]",
            tomllib.loads(path.read_text(encoding="utf-8")),
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, ValueError):
        return ReviewConfig()
    try:
        version = raw.get("version", 1)
        if not isinstance(version, int) or version != 1:
            raise ValueError("Unsupported Review Studio config version")  # noqa: EM101, TRY003, TRY301
        raw_rules = raw.get("rules", [])
        if not isinstance(raw_rules, list) or len(cast("list[object]", raw_rules)) > MAX_RULES:
            raise ValueError("Review Studio config rules must be a bounded list")  # noqa: EM101, TRY003, TRY301
        rules = cast("list[object]", raw_rules)
        return ReviewConfig(
            version=version,
            provider=_optional_string(raw.get("provider"), field="provider", maximum=96),
            review_model=_optional_string(
                raw.get("review_model"), field="review_model", maximum=160
            ),
            triage_model=(
                _string(
                    raw.get("triage_model", DEFAULT_TRIAGE_MODEL),
                    field="triage_model",
                    maximum=160,
                )
                or DEFAULT_TRIAGE_MODEL
            ),
            context=_string(raw.get("context", ""), field="context"),
            ignore=_patterns(raw.get("ignore"), field="ignore"),
            rules=tuple(_rule(item) for item in rules),
            source=str(path),
        )
    except (TypeError, ValueError):
        return ReviewConfig()
