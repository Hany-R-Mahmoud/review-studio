---
name: Review Studio BaseDash
north_star: The Bounded Evidence Surface
colors:
  light:
    canvas: "#ffffff"
    surface: "#ffffff"
    inset: "#f3f2f8"
    ink: "#000000"
    body: "#26253b"
    muted: "#8e8da0"
    border: "#dedde7"
    accent: "#0000ee"
  dark:
    canvas: "#000000"
    surface: "#181824"
    inset: "#000000"
    ink: "#ffffff"
    body: "#ffffff"
    muted: "#8e8da0"
    border: "rgba(255,255,255,0.15)"
    accent: "#7f7fff"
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

The palette follows the supplied Superlist direction: `#ffffff` primary text, `#8e8da0` secondary text, `#000000` as the base canvas, `#181824` as the muted surface, `#26253b` as the raised surface, and `#0000ee` as the inverse electric-blue brand anchor. Light mode uses a white canvas with derived cool-paper insets; dark mode uses the black canvas with the supplied muted and raised surfaces. The dark accent is lifted to `#7f7fff` so links, focus, and compact controls remain readable against dark surfaces while preserving the same blue identity.

Review-lane colors identify domains, while success, warning, and danger colors communicate state. No status may depend on color alone.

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
- **PR review workspace:** the first lane uses a three-pane evidence surface—changed-file navigation, line-level diff/lenses, and local finding/authoring/provenance tabs. The panes collapse to a single-column reading order at tablet width and retain all states and controls.
- **PR review lenses:** dependency edges and coverage lines use bounded lists with counts, truncation notices, and source provenance; unavailable remote or missing evidence uses the same explicit state treatment as other analyzers. File, lens, and evidence-tab selection is reflected in the URL for returnable review context.

Motion uses 150ms for immediate control feedback and 200ms for surface state changes. A single 240ms enter transition may orient route changes. Reduced-motion preferences suppress all nonessential animation.

## Do’s and Don’ts

Do keep the dashboard factual, compact, keyboard-accessible, and readable for long review sessions. Do expose loading, empty, blocked, unknown, error, and terminal states. Do preserve clear focus rings and AA text contrast in both modes.

Do not invent repository, job, provider, or verification evidence. Do not use demo-only capability labels, faux terminal language, gradient text, decorative chrome, or monospace as costume. Do not make dark and light modes structurally different. Backend truth remains the source of capability and status labels.
