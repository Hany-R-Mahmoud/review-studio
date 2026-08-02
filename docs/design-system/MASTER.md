# Review Studio Design System

`DESIGN.md` is the canonical design contract. This file records the earlier Vercel/Geist implementation baseline for historical comparison; the BaseDash contract now controls active styling.

## Visual thesis

- Vercel-style operational canvas: near-white, compact, direct, and factual.
- Near-black primary actions and hairline neutral structure.
- Editorial five-lane orientation bands remain the signature navigation device.
- Inter for interface copy; Geist Mono only for code and repository data.
- Evidence Ribbon: Source -> Observation -> Finding -> Confidence -> Decision or Artifact.

## Color Palette Tokens
- **Canvas:** `#fafafa`; dark `#0a0a0a`
- **Surface:** `#ffffff`; dark `#111111`
- **Inset:** `#f5f5f5`; dark `#1a1a1a`
- **Ink Primary:** `#171717`; dark `#ededed`
- **Ink Body:** `#3f3f46`; dark `#d4d4d8`
- **Ink Muted:** `#71717a`; dark `#a1a1aa`
- **Hairline:** `#e4e4e7`; dark `#27272a`

### Review Lane Colors
- **Change Intelligence (PR, Complexity):** Purple `#7a3dff`
- **Quality Evidence (Tests, Lint):** Blue `#3b89ff`
- **Maintainability (Deadcode/Deps, Types/Docs):** Pink `#ed52cb`
- **Protection & Operations (Security, Runtime):** Orange `#ff6b00`
- **Readiness (Verification, Release):** Green `#00d722`

### Semantic Status Tokens
- **Success:** `#00d722`
- **Warning:** `#ffae13`
- **Error/Danger:** `#ee1d36`
- **Info:** `#146ef5`

## Typography
- Interface and headings: Inter Variable, 400–700.
- Body: Inter Variable, 16px application base with 1.5 line height.
- Data: Geist Mono for commands, hashes, paths, diffs, and logs only.

## Components

- App controls use 6px radii; content containers use at most 8px.
- Use borders for in-flow hierarchy and shadows only for overlays.
- Capability badges reflect backend state; blocked and unconfigured states cannot look ready.
- Focus rings are always visible and reduced-motion preferences are honored.

## Responsive Grid & Gutters
- Desktop (>=1440px): 32px gutters, full side rail, 3-pane PR workspace.
- Desktop (1200-1439px): 24px gutters, collapsible inspector.
- Tablet (768-1199px): 24px gutters, drawer navigation.
- Mobile (<768px): 16px gutters, single column, bottom sheet inspector.
