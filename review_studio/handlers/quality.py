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

FAILURE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?i)(assertionerror|error:|failed|failure|traceback)"
)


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


def analyze_coverage(request: ActionRequest) -> HandlerOutcome:  # noqa: C901 - format branches are explicit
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
    found = 0
    hit = 0
    report = reports[0]
    if report.path.endswith("lcov.info"):
        for line in report.content.splitlines():
            if not line.startswith("DA:"):
                continue
            _, count = line.removeprefix("DA:").split(",", maxsplit=1)
            if count.isdigit():
                found += 1
                if int(count) > 0:
                    hit += 1
    else:
        try:
            root = ElementTree.fromstring(report.content)
        except ElementTree.ParseError:
            return HandlerBlocked(
                code="REPORT_INVALID",
                message=f"Coverage report {report.path} is not valid XML.",
                messages=("Coverage artifact located", "Coverage report parsing failed"),
            )
        for line in root.findall(".//line"):
            hits = line.attrib.get("hits")
            if hits is None or not hits.isdigit():
                continue
            found += 1
            if int(hits) > 0:
                hit += 1
    percentage = round(hit * 100 / found, 2) if found else 0
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Parsed {found} executable coverage lines from {report.path}.",
            metrics={"linesFound": found, "linesCovered": hit, "lineCoveragePercent": percentage},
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
