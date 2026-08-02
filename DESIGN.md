---
name: Review Studio BaseDash
north_star: The Bounded Evidence Surface
colors:
  light:
    canvas: "#f5f6fa"
    surface: "#ffffff"
    inset: "#eef0f5"
    ink: "#111218"
    body: "#3e4250"
    muted: "#697085"
    border: "#dde0e8"
    accent: "#5361d8"
  dark:
    canvas: "#000000"
    surface: "#050607"
    inset: "#0c0e11"
    ink: "#f7f7fa"
    body: "#d3d6df"
    muted: "#969cad"
    border: "rgba(255,255,255,0.12)"
    accent: "#6373ff"
typography:
  interface: Inter Variable
  evidence: Geist Mono Variable
rounded:
  control: 11.25px
  panel: 15px
  overlay: 22.5px
  pill: 9999px
spacing: [2px, 4px, 6px, 8px, 12px, 14px, 16px, 20px]
components:
  - NavigationRail
  - WorkspaceBar
  - EvidencePanel
  - ActionRow
  - StatusBadge
  - QuickActionDialog
  - JobDrawer
---

# Review Studio Design Contract

## Overview

Review Studio is a dense local review workspace: calm enough for long sessions, exact enough to trust. Its visual north star is a bounded evidence surface—repository state, actions, findings, and provenance are visibly separated without turning the dashboard into a collection of floating cards.

The attached BaseDash system is the visual authority. Review Studio adapts it into two equivalent operating environments: an obsidian-first dark mode and a cool-paper light mode. The modes change contrast, not hierarchy or capability.

## Colors

Dark mode uses true black for the canvas, `#050607` for working surfaces, and `#0c0e11` for inset evidence. Light mode uses `#f5f6fa`, white surfaces, and `#eef0f5` insets. Borders remain visible but quiet: neutral gray in light mode and translucent white in dark mode.

Violet-blue is the only interaction accent. Light uses `#5361d8`; dark uses the brighter `#6373ff`. Review-lane colors identify domains, while success, warning, and danger colors communicate state. No status may depend on color alone.

## Typography

Inter Variable is the interface face. The base is 16px/24px, with a compact scale of 11, 12, 14, 15, 16, 18, 24, and 30px. Headings are semibold with restrained negative tracking.

Geist Mono is reserved for hashes, branches, paths, commands, diffs, logs, timestamps, and other evidence. It is never used as decorative terminal styling.

## Layout

The desktop shell has a 232px navigation rail, a 64px workspace bar, and a centered evidence canvas capped at 1240px. The first viewport should establish repository identity, branch state, primary actions, and the available review lanes.

Spacing follows the BaseDash scale: 2, 4, 6, 8, 12, 14, 16, and 20px. Larger separations are composed from these tokens. At 960px the navigation becomes a complete drawer; at 720px and 420px the evidence grid progressively collapses without hiding functionality.

## Elevation & Depth

Borders establish most hierarchy. Resting panels do not float. Small shadows support controls, while raised shadows are limited to dialogs, drawers, and hover feedback. There are no decorative glows, gradients, glass effects, or arbitrary blur layers.

## Shapes

Controls use 11.25px corners, panels use 15px, and overlays use 22.5px. Fully rounded pills are limited to compact status and capability badges. These three radii form the complete geometry vocabulary.

## Components

- **Navigation rail:** fixed desktop orientation with explicit active, hover, focus, and mobile-open states.
- **Workspace bar:** persistent repository identity, branch, revision, refresh, search, jobs, and theme control.
- **Evidence panels:** shared surface, border, spacing, and heading rules for repository facts, findings, action details, transcripts, and settings.
- **Action and job rows:** compact, selectable operational records with visible state and no fabricated metadata.
- **Status badges:** text-plus-color representations of queued, running, succeeded, blocked, failed, unknown, and unavailable states.
- **Overlays:** bounded quick-action and jobs surfaces with a clear title, close action, keyboard focus, and internal scroll ownership.

Motion uses 150ms for immediate control feedback and 200ms for surface state changes. A single 240ms enter transition may orient route changes. Reduced-motion preferences suppress all nonessential animation.

## Do’s and Don’ts

Do keep the dashboard factual, compact, keyboard-accessible, and readable for long review sessions. Do expose loading, empty, blocked, unknown, error, and terminal states. Do preserve clear focus rings and AA text contrast in both modes.

Do not invent repository, job, provider, or verification evidence. Do not use demo-only capability labels, faux terminal language, gradient text, decorative chrome, or monospace as costume. Do not make dark and light modes structurally different. Backend truth remains the source of capability and status labels.
