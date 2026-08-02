"""Live security and runtime-failure handlers."""

import re
from collections import Counter
from hashlib import sha256
from typing import Final

from review_studio.handlers.common import complete_action, make_finding
from review_studio.handlers.context import RepositoryEvidence, evidence_for
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisDetails,
    FindingDetails,
    FindingEvidence,
    HandlerBlocked,
    HandlerOutcome,
)
from review_studio.handlers.runner import redact_output

SECRET_PATTERNS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("GitHub token", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("Generic API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    (
        "Private key",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ),
)
SECURITY_RULES: Final[tuple[tuple[str, re.Pattern[str], str], ...]] = (
    ("Dynamic code execution", re.compile(r"\b(?:eval|exec)\s*\("), "high"),
    ("Shell-enabled subprocess", re.compile(r"shell\s*=\s*True"), "high"),
    ("Unsafe HTML injection", re.compile(r"dangerouslySetInnerHTML"), "medium"),
    ("Weak TLS verification", re.compile(r"verify\s*=\s*False"), "high"),
)
FAILURE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?P<kind>[A-Za-z]+(?:Error|Exception)|FAILED|panic)(?::\s*)?(?P<message>.*)"
)


def _secret_findings(
    request: ActionRequest, evidence: RepositoryEvidence
) -> tuple[FindingEvidence, ...]:
    findings: list[FindingEvidence] = []
    for item in evidence.files:
        for line_number, line in enumerate(item.content.splitlines(), start=1):
            for label, pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if match is None:
                    continue
                fingerprint = sha256(match.group(0).encode()).hexdigest()[:12]
                findings.append(
                    make_finding(
                        request.action_id,
                        FindingDetails(
                            path=item.path,
                            title=label,
                            explanation=(
                                "Credential-shaped value detected and masked; "
                                f"fingerprint {fingerprint}."
                            ),
                            category="secret",
                            severity="high",
                            confidence="verified",
                            recommendation=(
                                "Revoke real credentials, remove them from history, "
                                "and use a credential store."
                            ),
                            line=line_number,
                        ),
                    )
                )
    return tuple(findings[:100])


def scan_secrets(request: ActionRequest) -> HandlerOutcome:
    """Scan bounded text content and persist only masked evidence."""
    evidence = evidence_for(request)
    findings = _secret_findings(request, evidence)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Scanned {len(evidence.files)} bounded text files with high-confidence detectors."
            ),
            metrics={"filesScanned": len(evidence.files), "findings": len(findings)},
            findings=findings,
            sources=("bounded repository text",),
            completeness="partial" if evidence.truncated else "complete",
        ),
    )


def _security_findings(
    request: ActionRequest, evidence: RepositoryEvidence
) -> tuple[FindingEvidence, ...]:
    findings: list[FindingEvidence] = []
    for item in evidence.source_files:
        for line_number, line in enumerate(item.content.splitlines(), start=1):
            for title, pattern, severity in SECURITY_RULES:
                if pattern.search(line):
                    findings.append(
                        make_finding(
                            request.action_id,
                            FindingDetails(
                                path=item.path,
                                title=title,
                                explanation="A conservative static rule matched this source line.",
                                category="security",
                                severity=severity,
                                confidence="inferred",
                                recommendation=(
                                    "Confirm reachability and replace the unsafe primitive "
                                    "with a bounded alternative."
                                ),
                                line=line_number,
                            ),
                        )
                    )
    return tuple(findings[:100])


def review_security(request: ActionRequest) -> HandlerOutcome:
    """Run conservative local security rules without contacting external targets."""
    evidence = evidence_for(request)
    findings = _security_findings(request, evidence)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Applied {len(SECURITY_RULES)} safe static rules to "
                f"{len(evidence.source_files)} source files."
            ),
            metrics={
                "rules": len(SECURITY_RULES),
                "sourceFiles": len(evidence.source_files),
                "findings": len(findings),
            },
            findings=findings,
            sources=("conservative internal security rules",),
            completeness="partial",
        ),
    )


def create_remediation_plan(request: ActionRequest) -> HandlerOutcome:
    """Create prioritized remediation steps from local security evidence."""
    evidence = evidence_for(request)
    findings = _security_findings(request, evidence)
    outputs = tuple(
        " ".join(
            (
                f"{index}. Review `{finding.path}` at line {finding.line};",
                f"{finding.recommendation} Add a harmless regression test.",
            )
        )
        for index, finding in enumerate(findings[:20], start=1)
    )
    if not outputs:
        outputs = (
            "No internal-rule findings were detected; retain secret scanning and approved checks.",
        )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Prepared {len(outputs)} non-mutating security remediation steps.",
            metrics={"findingsReviewed": len(findings), "planSteps": len(outputs)},
            outputs=outputs,
            sources=("current security review evidence",),
            completeness="partial",
        ),
    )


def _runtime_records(evidence: RepositoryEvidence) -> tuple[tuple[str, int, str, str], ...]:
    records: list[tuple[str, int, str, str]] = []
    for item in evidence.files:
        if item.suffix not in {".log", ".txt"}:
            continue
        for line_number, line in enumerate(item.content.splitlines(), start=1):
            match = FAILURE_PATTERN.search(line)
            if match is not None:
                records.append(
                    (
                        item.path,
                        line_number,
                        match.group("kind"),
                        redact_output(match.group("message")[:240]),
                    )
                )
    return tuple(records[:1_000])


def import_logs(request: ActionRequest) -> HandlerOutcome:
    """Normalize bounded failure records from local text logs."""
    evidence = evidence_for(request)
    records = _runtime_records(evidence)
    if not records:
        return HandlerBlocked(
            code="REPORT_NOT_FOUND",
            message="No supported local log file contains runtime failure records.",
            messages=("Bounded log sources inspected",),
        )
    kinds = Counter(kind for _, _, kind, _ in records)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Normalized {len(records)} runtime failure records.",
            metrics={"records": len(records), "clusters": len(kinds)},
            outputs=tuple(f"{kind}: {count}" for kind, count in kinds.most_common()),
            sources=tuple(sorted({path for path, _, _, _ in records})),
        ),
    )


def explain_cluster(request: ActionRequest) -> HandlerOutcome:
    """Explain the most frequent deterministic runtime cluster."""
    evidence = evidence_for(request)
    records = _runtime_records(evidence)
    if not records:
        return HandlerBlocked(
            code="REPORT_NOT_FOUND",
            message="Import supported runtime logs before explaining a cluster.",
            messages=("Runtime cluster evidence inspected",),
        )
    kinds = Counter(kind for _, _, kind, _ in records)
    kind, count = kinds.most_common(1)[0]
    samples = tuple(
        f"{path}:{line} {message}"
        for path, line, record_kind, message in records
        if record_kind == kind
    )[:10]
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"The most frequent cluster is {kind} with {count} bounded records.",
            metrics={"clusterRecords": count, "allRecords": len(records)},
            outputs=samples,
            sources=tuple(sorted({path for path, _, _, _ in records})),
            completeness="partial",
        ),
    )


PROTECTION_HANDLERS: Final = {
    "security.scan_secrets": scan_secrets,
    "security.review": review_security,
    "security.create_remediation_plan": create_remediation_plan,
    "runtime.import_logs": import_logs,
    "runtime.explain_cluster": explain_cluster,
}
