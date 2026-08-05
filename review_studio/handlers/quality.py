"""Live test and lint evidence handlers."""

import re
from pathlib import Path
from typing import Final

from defusedxml import ElementTree

from review_studio.handlers.common import complete_action, make_finding
from review_studio.handlers.context import (
    CheckDefinition,
    RepositoryEvidence,
    evidence_for,
)
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisDetails,
    FindingDetails,
    HandlerBlocked,
    HandlerFailed,
    HandlerOutcome,
)
from review_studio.handlers.runner import (
    CommandResult,
    CommandTimedOut,
    CommandUnavailable,
    redact_output,
    run_check,
)
from review_studio.schemas import CoverageLineResponse, CoverageOverlayResponse

FAILURE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?i)(assertionerror|error:|failed|failure|traceback)"
)
MAX_COVERAGE_LINES: Final[int] = 20_000
LCOV_MIN_FIELDS: Final[int] = 2


def _coverage_path(root: Path, raw_path: str) -> str:
    """Normalize report paths without allowing them to escape the workspace boundary."""
    candidate = Path(raw_path)
    if candidate.is_absolute():
        try:
            return candidate.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return candidate.name
    return candidate.as_posix().lstrip("./")


def _coverage_records(
    root: Path, report_path: str, content: str
) -> tuple[tuple[str, int, int], ...] | None:
    """Parse supported line records while preserving the source file for each line."""
    records: list[tuple[str, int, int]] = []
    if report_path.endswith("lcov.info"):
        current_file: str | None = None
        for raw in content.splitlines():
            if raw.startswith("SF:"):
                current_file = _coverage_path(root, raw[3:])
                continue
            if current_file is None or not raw.startswith("DA:"):
                continue
            fields = raw[3:].split(",")
            if (
                len(fields) < LCOV_MIN_FIELDS
                or not fields[0].isdigit()
                or not fields[1].lstrip("-").isdigit()
            ):
                continue
            records.append((current_file, int(fields[0]), int(fields[1])))
        return tuple(records)
    try:
        xml_root = ElementTree.fromstring(content)
    except ElementTree.ParseError:
        return None
    for class_node in xml_root.findall(".//class"):
        class_file = class_node.attrib.get("filename", "")
        for line_node in class_node.findall("./lines/line"):
            line_number = line_node.attrib.get("number")
            hits = line_node.attrib.get("hits")
            if (
                not class_file
                or line_number is None
                or hits is None
                or not line_number.isdigit()
                or not hits.lstrip("-").isdigit()
            ):
                continue
            records.append((_coverage_path(root, class_file), int(line_number), int(hits)))
    return tuple(records)


def _find_check(evidence: RepositoryEvidence, name: str) -> CheckDefinition | None:
    return next(
        (
            check
            for check in evidence.checks
            if check.id == f"package.{name}"
            or (name == "lint" and check.id == "python.ruff")
        ),
        None,
    )


def _command_action(
    request: ActionRequest,
    check_name: str,
    success_overview: str,
) -> HandlerOutcome:
    evidence = evidence_for(request)
    check = _find_check(evidence, check_name)
    if check is None:
        return HandlerBlocked(
            code="EXECUTABLE_NOT_FOUND",
            message=f"No repository-owned {check_name} script was discovered.",
            messages=("Repository scripts inspected",),
        )
    if request.input_data.get("confirmed") is not True:
        return HandlerBlocked(
            code="EXECUTION_CONFIRMATION_REQUIRED",
            message=(
                "Confirm the fixed command preview before execution: "
                f"{' '.join(check.argv)}. The repository may create normal tool caches."
            ),
            messages=("Approved command preview generated",),
        )
    outcome = run_check(evidence.root, check)
    match outcome:
        case CommandUnavailable(executable=executable):
            return HandlerBlocked(
                code="EXECUTABLE_NOT_FOUND",
                message=f"Required executable {executable} is unavailable.",
                messages=("Approved command resolved", "Executable capability failed"),
            )
        case CommandTimedOut(timeout_seconds=timeout_seconds):
            return HandlerBlocked(
                code="COMMAND_TIMED_OUT",
                message=f"Approved command exceeded {timeout_seconds} seconds.",
                messages=("Approved command started", "Command timeout reached"),
            )
        case CommandResult() as result:
            output = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
            details = AnalysisDetails(
                overview=success_overview
                if result.exit_code == 0
                else "The approved check failed.",
                metrics={
                    "exitCode": result.exit_code,
                    "outputCharacters": len(output),
                    "truncated": result.truncated,
                },
                outputs=(output or "Command produced no output.",),
                sources=(" ".join(result.argv), result.output_digest),
                completeness="partial" if result.truncated else "complete",
            )
            completed = complete_action(request, evidence, details)
            if result.exit_code == 0:
                return completed
            return HandlerFailed(
                code="CHECK_FAILED",
                message="The approved repository check returned a non-zero exit code.",
                messages=("Approved command executed", "Check reported failures"),
                exit_code=result.exit_code,
                summary=completed.summary,
            )


def select_affected_tests(request: ActionRequest) -> HandlerOutcome:
    """Map changed source names to repository test paths."""
    evidence = evidence_for(request)
    changed_stems = {Path(path).stem.lower() for path in evidence.diff.changed_files}
    selected = tuple(
        item.path
        for item in evidence.test_files
        if any(stem and stem in Path(item.path).stem.lower() for stem in changed_stems)
    )
    completeness = "complete" if selected else "unknown"
    outputs = selected or tuple(item.path for item in evidence.test_files)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Selected {len(selected)} directly related tests."
                if selected
                else (
                    "No direct name-based test mapping was found; "
                    "all known tests are listed as fallback."
                )
            ),
            metrics={
                "selectedTests": len(selected),
                "knownTests": len(evidence.test_files),
                "changedFiles": len(evidence.diff.changed_files),
            },
            outputs=outputs,
            sources=("changed path and test naming map",),
            completeness=completeness,
        ),
    )


def analyze_coverage(request: ActionRequest) -> HandlerOutcome:
    """Parse LCOV or Cobertura/coverage.py XML when a report exists."""
    evidence = evidence_for(request)
    reports = tuple(
        item
        for item in evidence.files
        if item.path.endswith("lcov.info")
        or Path(item.path).name.lower() in {"coverage.xml", "cobertura.xml"}
    )
    if not reports:
        return HandlerBlocked(
            code="REPORT_NOT_FOUND",
            message="No bounded LCOV, Cobertura, or coverage.py XML report was found.",
            messages=("Coverage artifacts inspected",),
        )
    report = reports[0]
    records = _coverage_records(evidence.root, report.path, report.content)
    if records is None:
        return HandlerBlocked(
            code="REPORT_INVALID",
            message=f"Coverage report {report.path} is not valid XML or LCOV.",
            messages=("Coverage artifact located", "Coverage report parsing failed"),
        )
    changed_lines = {path: set(lines) for path, lines in evidence.diff.changed_lines}
    bounded_records = records[:MAX_COVERAGE_LINES]
    coverage_lines = [
        CoverageLineResponse(
            path=path,
            line=line,
            hits=hits,
            changed=line in changed_lines.get(path, set()),
        )
        for path, line, hits in bounded_records
    ]
    found = len(bounded_records)
    hit = sum(1 for _, _, hits in bounded_records if hits > 0)
    changed_found = sum(1 for item in coverage_lines if item.changed)
    changed_hit = sum(1 for item in coverage_lines if item.changed and item.hits > 0)
    overlay = CoverageOverlayResponse(
        report_path=report.path,
        revision=evidence.git.revision,
        worktree_digest=evidence.worktree_digest,
        lines=coverage_lines,
        executable_lines=found,
        covered_lines=hit,
        changed_lines=changed_found,
        changed_lines_covered=changed_hit,
        truncated=len(records) > MAX_COVERAGE_LINES,
    )
    percentage = round(hit * 100 / found, 2) if found else 0
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Parsed {found} executable coverage lines from {report.path}.",
            metrics={
                "linesFound": found,
                "linesCovered": hit,
                "lineCoveragePercent": percentage,
                "changedLinesFound": changed_found,
                "changedLinesCovered": changed_hit,
            },
            coverage_overlay=overlay,
            sources=(reports[0].path,),
            completeness="unknown" if found == 0 else "complete",
        ),
    )


def generate_focused_tests(request: ActionRequest) -> HandlerOutcome:
    """Generate evidence-linked test proposals without writing source files."""
    evidence = evidence_for(request)
    changed = evidence.diff.changed_files
    proposals = tuple(
        " ".join(
            (
                f"For `{path}`: cover normal input, invalid input, boundary values,",
                "and observable failure behavior.",
            )
        )
        for path in changed[:20]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Generated {len(proposals)} non-mutating focused test proposals.",
            metrics={"proposals": len(proposals), "changedFiles": len(changed)},
            outputs=proposals or ("No changed files are available for focused proposals.",),
            sources=("current Git diff",),
            completeness="unknown" if not proposals else "complete",
        ),
    )


def diagnose_failure(request: ActionRequest) -> HandlerOutcome:
    """Extract deterministic failure signals from bounded local logs."""
    evidence = evidence_for(request)
    failures = tuple(
        (item.path, line_number, line.strip())
        for item in evidence.files
        if item.suffix in {".log", ".txt"}
        for line_number, line in enumerate(item.content.splitlines(), start=1)
        if FAILURE_PATTERN.search(line)
    )
    if not failures:
        return HandlerBlocked(
            code="REPORT_NOT_FOUND",
            message="No supported local failure log contains diagnosable evidence.",
            messages=("Runtime and test logs inspected",),
        )
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title="Failure signal",
                explanation=redact_output(text[:240]),
                category="test-failure",
                severity="medium",
                confidence="verified",
                recommendation=(
                    "Trace the earliest failure to its source and rerun the focused test."
                ),
                line=line_number,
            ),
        )
        for path, line_number, text in failures[:50]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Extracted {len(findings)} bounded failure signals.",
            metrics={"failureSignals": len(findings)},
            findings=findings,
            sources=tuple(sorted({path for path, _, _ in failures})),
        ),
    )


def run_lint(request: ActionRequest) -> HandlerOutcome:
    """Run the repository-owned lint script through the safe runner."""
    return _command_action(request, "lint", "The approved lint command passed.")


def evaluate_lint_gate(request: ActionRequest) -> HandlerOutcome:
    """Evaluate the visible zero-error lint gate using the approved script."""
    return _command_action(request, "lint", "Lint gate passed with exit code zero.")


QUALITY_HANDLERS: Final = {
    "test.select_affected": select_affected_tests,
    "test.analyze_coverage": analyze_coverage,
    "test.generate_focused": generate_focused_tests,
    "test.diagnose_failure": diagnose_failure,
    "lint.run": run_lint,
    "lint.evaluate_gate": evaluate_lint_gate,
}
