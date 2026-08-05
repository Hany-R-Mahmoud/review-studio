"""Live change-intelligence handlers."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, cast

from review_studio.artifacts import write_artifact
from review_studio.handlers.common import complete_action, make_finding
from review_studio.handlers.context import collect_repository_evidence, evidence_for
from review_studio.handlers.github import analyze_github
from review_studio.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    ArtifactEvidence,
    ChangeTopologyVisualization,
    FindingDetails,
    HandlerBlocked,
    HandlerOutcome,
    VisualizationEdge,
    VisualizationNode,
)
from review_studio.repository import inspect_git, run_git

SENSITIVE_PARTS: Final[frozenset[str]] = frozenset(
    {"auth", "credential", "migration", "payment", "security", "token"}
)
type LocalComparisonMode = Literal["base_branch", "staged", "unstaged", "commit_range"]


def _directory_for(path: str) -> str:
    """Return a stable display group for one repository-relative path."""
    parent = str(Path(path).parent)
    return parent if parent != "." else "(root)"


@dataclass(frozen=True, slots=True)
class ComparisonBase:
    """Validated local comparison branch and its merge-base revision."""

    branch: str
    revision: str
    mode: Literal["base_branch", "staged", "unstaged", "commit_range"] = "base_branch"


def _resolve_comparison_base(  # noqa: C901, PLR0911 - validates bounded comparison modes
    workspace_root: Path,
    request: ActionRequest,
) -> ComparisonBase | HandlerBlocked:
    """Resolve optional input into a safe Git merge-base revision."""
    mode = request.input_data.get("comparisonMode", "base_branch")
    if mode not in {"base_branch", "staged", "unstaged", "commit_range"}:
        return HandlerBlocked(
            code="INVALID_ACTION_INPUT",
            message="Comparison mode must be base_branch, staged, unstaged, or commit_range.",
            messages=("Comparison mode validation failed",),
        )
    mode = cast("LocalComparisonMode", mode)
    if mode in {"staged", "unstaged"}:
        return ComparisonBase(
            branch="index" if mode == "staged" else "worktree",
            revision="HEAD",
            mode=mode,
        )
    match request.input_data.get("baseBranch"):
        case None:
            branch = ""
        case str() as raw_branch:
            branch = raw_branch.strip()
        case _:
            return HandlerBlocked(
                code="INVALID_ACTION_INPUT",
                message="Base branch must be a branch name.",
                messages=("Base branch validation failed",),
            )
    if not branch:
        return ComparisonBase(branch="HEAD", revision="HEAD", mode=mode)
    if branch.startswith("-"):
        return HandlerBlocked(
            code="INVALID_ACTION_INPUT",
            message="Base branch must be a safe Git branch name.",
            messages=("Base branch validation failed",),
        )
    syntax = run_git(workspace_root, ["check-ref-format", "--branch", branch])
    if syntax is None or syntax.returncode != 0:
        return HandlerBlocked(
            code="INVALID_ACTION_INPUT",
            message="Base branch must be a valid Git branch name.",
            messages=("Base branch validation failed",),
        )
    merge_base = run_git(workspace_root, ["merge-base", branch, "HEAD"])
    if merge_base is None or merge_base.returncode != 0 or not merge_base.stdout.strip():
        return HandlerBlocked(
            code="BASE_BRANCH_NOT_FOUND",
            message=f"Git could not resolve base branch {branch} against HEAD.",
            messages=("Base branch syntax validated", "Merge base resolution failed"),
        )
    if mode == "commit_range":
        head = request.input_data.get("headRevision", "HEAD")
        if not isinstance(head, str) or not head.strip() or head.startswith("-"):
            return HandlerBlocked(
                code="INVALID_ACTION_INPUT",
                message="Commit-range head must be a safe Git revision.",
                messages=("Commit-range validation failed",),
            )
        verified = run_git(
            workspace_root,
            ["rev-parse", "--verify", f"{head.strip()}^{{commit}}"],
        )
        if verified is None or verified.returncode != 0 or not verified.stdout.strip():
            return HandlerBlocked(
                code="COMMIT_RANGE_NOT_FOUND",
                message="Git could not resolve the requested commit-range head.",
                messages=("Commit-range base validated", "Commit-range head resolution failed"),
            )
        return ComparisonBase(
            branch=f"{branch}..{head.strip()}",
            revision=f"{merge_base.stdout.strip()}..{head.strip()}",
            mode=mode,
        )
    return ComparisonBase(branch=branch, revision=merge_base.stdout.strip(), mode=mode)


def analyze_local(request: ActionRequest) -> HandlerOutcome:
    """Analyze the current Git diff with transparent risk factors."""
    snapshot = inspect_git(request.workspace_root)
    if not snapshot.is_git:
        return HandlerBlocked(
            code="NOT_A_GIT_REPOSITORY",
            message="Local PR analysis requires a Git repository.",
            messages=("Git repository prerequisite checked",),
        )
    comparison = _resolve_comparison_base(request.workspace_root, request)
    match comparison:
        case HandlerBlocked():
            return comparison
        case ComparisonBase():
            evidence = request.evidence or collect_repository_evidence(
                request.workspace_root,
                diff_base=comparison.revision,
                diff_mode=comparison.mode,
            )
    changed = evidence.diff.changed_files
    sensitive = tuple(
        path for path in changed if any(part in path.lower() for part in SENSITIVE_PARTS)
    )
    test_changes = tuple(path for path in changed if "test" in path.lower())
    change_lines = evidence.diff.additions + evidence.diff.deletions
    risk_score = min(100, len(changed) * 4 + change_lines // 10 + len(sensitive) * 15)
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title="Security-sensitive path changed",
                explanation=(
                    "The changed path matches a security- or operations-sensitive category."
                ),
                category="change-risk",
                severity="medium",
                recommendation="Review this path with its tests and deployment implications.",
            ),
        )
        for path in sensitive
    )
    if changed and not test_changes:
        findings += (
            make_finding(
                request.action_id,
                FindingDetails(
                    path="",
                    title="No changed test files detected",
                    explanation=(
                        "The current diff changes repository files without a matching "
                        "changed test path."
                    ),
                    category="test-impact",
                    severity="low",
                    recommendation="Confirm existing tests cover the changed behavior.",
                    rule_id="test-impact/no-changed-test-files",
                    validation_hint=(
                        "Run the repository's focused test command for the changed module "
                        "and add a regression test if coverage is absent."
                    ),
                ),
            ),
        )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Analyzed {len(changed)} changed files and {change_lines} changed lines "
                f"from {comparison.branch}."
            ),
            metrics={
                "changedFiles": len(changed),
                "additions": evidence.diff.additions,
                "deletions": evidence.diff.deletions,
                "riskScore": risk_score,
                "testFilesChanged": len(test_changes),
                "baseBranch": comparison.branch,
                "comparisonRevision": comparison.revision,
                "comparisonMode": comparison.mode,
                "aiFindings": 0,
                "aiEnhancementFailed": False,
            },
            findings=findings,
            outputs=changed,
            sources=(
                f"git diff --numstat {comparison.revision}",
                "git status --porcelain",
            ),
            completeness="partial" if evidence.truncated else "complete",
            # The optional provider pass is coordinated by JobService after
            # deterministic analysis; this handler itself never makes a request.
            network_used=False,
        ),
    )


def build_visuals(request: ActionRequest) -> HandlerOutcome:
    """Build a bounded, truthful file-to-directory change topology."""
    evidence = evidence_for(request)
    changed = evidence.diff.changed_files
    stats = {path: (added, removed) for path, added, removed in evidence.diff.file_stats}
    nodes: list[VisualizationNode] = []
    edges: list[VisualizationEdge] = []
    directories = sorted({_directory_for(path) for path in changed})
    for directory in directories:
        directory_id = f"directory:{directory}"
        nodes.append(
            VisualizationNode(
                id=directory_id,
                label=directory,
                kind="directory",
                path=None if directory == "(root)" else directory,
                weight=sum(
                    max(1, sum(stats.get(path, (0, 0))))
                    for path in changed
                    if _directory_for(path) == directory
                ),
            )
        )
    for path in changed:
        added, removed = stats.get(path, (0, 0))
        weight = max(1, added + removed)
        directory = _directory_for(path)
        nodes.append(
            VisualizationNode(
                id=f"file:{path}",
                label=Path(path).name or path,
                kind="file",
                path=path,
                weight=weight,
                additions=added,
                deletions=removed,
            )
        )
        edges.append(
            VisualizationEdge(
                source=f"file:{path}",
                target=f"directory:{directory}",
                kind="directory_membership",
                weight=weight,
            )
        )
    graph = ChangeTopologyVisualization(
        id="change-topology",
        title="Changed-file topology",
        description="Edges show directory membership; they do not represent code dependencies.",
        nodes=nodes,
        edges=edges,
        truncated=evidence.truncated,
    )
    outputs = tuple(
        f"{path}: weight={next((node.weight for node in nodes if node.path == path), 1)}"
        for path in changed
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Built visualization-ready evidence for {len(changed)} changed files.",
            metrics={
                "nodes": len(nodes),
                "edges": len(edges),
                "changedFiles": len(changed),
                "truncated": evidence.truncated,
            },
            outputs=outputs,
            visualizations=(graph,),
            sources=("bounded Git diff",),
            completeness="partial" if evidence.truncated else "complete",
        ),
    )


def generate_summary(request: ActionRequest) -> HandlerOutcome:
    """Generate a deterministic evidence-based Markdown summary."""
    evidence = evidence_for(request)
    changed = evidence.diff.changed_files
    changed_list = "\n".join(f"- `{path}`" for path in changed) or "- No changed files detected"
    markdown = (
        "## Change summary\n\n"
        f"{len(changed)} files changed with {evidence.diff.additions} additions and "
        f"{evidence.diff.deletions} deletions.\n\n"
        "## Reviewer focus\n\n"
        f"{changed_list}\n\n"
        "## Verification\n\nRun the approved repository checks before release."
    )
    artifacts: tuple[ArtifactEvidence, ...] = ()
    if request.artifact_root is not None and request.job_id is not None:
        stored = write_artifact(
            request.artifact_root,
            job_id=request.job_id,
            review_id=None,
            name=f"review-studio-summary-{evidence.git.revision[:7]}.md",
            media_type="text/markdown",
            content=markdown,
        )
        artifacts = (
            ArtifactEvidence(
                id=stored.id,
                name=stored.name,
                media_type=stored.media_type,
                size_bytes=stored.size_bytes,
                sha256=stored.sha256,
                storage_path=stored.storage_path,
                provenance=f"review-studio/{request.action_id}@2",
            ),
        )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview="Generated a deterministic Markdown summary from the current diff.",
            metrics={"changedFiles": len(changed), "summaryCharacters": len(markdown)},
            outputs=(markdown,),
            artifacts=artifacts,
            sources=("bounded Git diff",),
        ),
    )


def export_report(request: ActionRequest) -> HandlerOutcome:
    """Produce normalized JSON-envelope, Markdown, and HTML report content."""
    evidence = evidence_for(request)
    markdown = (
        f"# Review Studio review report\n\nRevision: `{evidence.git.revision}`\n\n"
        f"Changed files: {len(evidence.diff.changed_files)}\n"
    )
    html = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        "<title>Review Studio review report</title>"
        "<style>body{font:16px system-ui;max-width:720px;margin:48px auto;padding:0 24px}"
        "code{background:#f3f3f3;padding:2px 5px}</style>"
        f"<h1>Review Studio review report</h1><p>Revision: <code>{evidence.git.revision}</code></p>"
        f"<p>Changed files: {len(evidence.diff.changed_files)}</p></html>"
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview="Prepared a revision-bound report for JSON, Markdown, and HTML download.",
            metrics={"formats": 3, "changedFiles": len(evidence.diff.changed_files)},
            outputs=(markdown, html),
            sources=("current job evidence",),
        ),
    )


def create_review_file(request: ActionRequest) -> HandlerOutcome:
    """Create an editable Markdown review in contained application storage."""
    if request.artifact_root is None or request.job_id is None:
        return HandlerBlocked(
            code="ARTIFACT_STORE_UNAVAILABLE",
            message="The local artifact store is not available.",
            messages=("Artifact prerequisite checked",),
        )
    evidence = evidence_for(request)
    changed = evidence.diff.changed_files
    changed_lines = "\n".join(f"- `{path}`" for path in changed) or "- No changed files"
    markdown = (
        "# Review Studio code review\n\n"
        f"Revision: `{evidence.git.revision}`\n\n"
        "## Change summary\n\n"
        f"{len(changed)} files changed with {evidence.diff.additions} additions and "
        f"{evidence.diff.deletions} deletions.\n\n"
        f"## Changed files\n\n{changed_lines}\n\n"
        "## Findings\n\nRun **Analyze Current Diff** or **Run Full Review** and copy confirmed "
        "findings into this editable review.\n\n"
        "## Verification\n\nNo verification claim is made until approved checks complete.\n"
    )
    stored = write_artifact(
        request.artifact_root,
        job_id=request.job_id,
        review_id=None,
        name=f"review-studio-review-{evidence.git.revision[:7]}.md",
        media_type="text/markdown",
        content=markdown,
    )
    workspace_copy: str | None = None
    if request.input_data.get("saveToWorkspace") is True:
        directory = (request.workspace_root / ".review-studio" / "reviews").resolve()
        _ = directory.relative_to(request.workspace_root.resolve())
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / stored.name
        _ = target.write_text(markdown, encoding="utf-8")
        workspace_copy = str(target)
    artifact = ArtifactEvidence(
        id=stored.id,
        name=stored.name,
        media_type=stored.media_type,
        size_bytes=stored.size_bytes,
        sha256=stored.sha256,
        storage_path=stored.storage_path,
        provenance=f"review-studio/{request.action_id}@2",
    )
    outputs = (stored.storage_path,) + ((workspace_copy,) if workspace_copy else ())
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview="Created an editable, revision-bound Markdown review file.",
            metrics={"changedFiles": len(changed), "workspaceCopy": workspace_copy is not None},
            outputs=outputs,
            artifacts=(artifact,),
            sources=("current local diff",),
        ),
    )


CHANGE_HANDLERS: Final[Mapping[str, ActionHandler]] = {
    "pr.analyze_local": analyze_local,
    "pr.analyze_github": analyze_github,
    "pr.build_visuals": build_visuals,
    "pr.generate_summary": generate_summary,
    "pr.export_report": export_report,
    "pr.create_review_file": create_review_file,
}
