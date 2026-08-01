# RepoDeck Design System — MASTER.md

## Visual Thesis & Identity
RepoDeck Evidence Studio is an expert-grade developer control plane. It features:
- A crisp white evidence canvas for code, diffs, and findings.
- Near-black `#080808` typography and primary action elements.
- Editorial five-lane orientation bands (Purple, Blue, Pink, Orange, Green).
- Hairline structural dividers (`#d8d8d8`) and minimal card chrome.
- Near-black inset console for live streaming output.
- The signature Evidence Ribbon linking Source -> Observation -> Finding -> Confidence/Verification -> Decision/Draft/Artifact.

## Color Palette Tokens
- **Canvas:** Light `#ffffff`, Dark `#080808` / `#121212`
- **Ink Primary:** `#080808` (Light), `#f4f4f4` (Dark)
- **Ink Body:** `#363636` (Light), `#d0d0d0` (Dark)
- **Ink Muted:** `#898989`
- **Hairline Border:** `#d8d8d8` (Light), `#2a2a2a` (Dark)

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
- Display / Headings: Inter Variable / Playfair Display accent fallback (500–600 weight)
- Body: Inter Variable (400 weight, 16px base, 1.6 line height)
- Monospace: Inconsolata / Fira Code (code diffs, hashes, console output)

## Responsive Grid & Gutters
- Desktop (>=1440px): 32px gutters, full side rail, 3-pane PR workspace.
- Desktop (1200-1439px): 24px gutters, collapsible inspector.
- Tablet (768-1199px): 24px gutters, drawer navigation.
- Mobile (<768px): 16px gutters, single column, bottom sheet inspector.
