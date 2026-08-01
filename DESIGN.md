# Open-PR Design Contract

## Direction

Open-PR uses a Vercel-style operational interface: near-white working canvas, near-black ink, Geist typography, fine neutral dividers, compact six-pixel controls, and deliberate density. It is an evidence instrument, not a marketing page or a simulated terminal.

## Operating scene

A developer uses the dashboard for long review sessions on a daylight desktop or laptop. Light mode is the default; dark mode is an explicit preference with equivalent contrast.

## Durable system

- Canvas `#fafafa`, surfaces `#ffffff`, inset surface `#f5f5f5`.
- Primary ink `#171717`, body ink `#3f3f46`, muted ink `#71717a`, hairline `#e4e4e7`.
- Primary controls use near-black fill and white text; focus uses a visible blue ring.
- Lane identity remains purple, blue, pink, orange, and green, used for orientation rather than decoration.
- Geist Sans is the UI face. Geist Mono is reserved for commands, hashes, paths, diffs, and logs.
- App controls use 6px radii. Content cards may use 8px. Pills are limited to compact statuses.
- Borders establish hierarchy. Floating overlays use a hard neutral ring and restrained shadow-as-border depth.
- Navigation, actions, jobs, and evidence remain recognizable platform affordances.

## Composition

The desktop shell uses a restrained left rail, a factual workspace bar, and a full-width evidence canvas. The overview begins with the repository state and available actions, followed by the five-lane runway and recent jobs. Small screens receive an accessible navigation control rather than losing the rail without replacement.

## States and motion

Every action exposes ready, prerequisite-blocked, running, terminal, empty, and error states. One restrained motion language communicates state transitions; reduced-motion preferences disable nonessential animation.

## Reusable primitives

- **Navigation rail:** desktop active, hover, and focus states; replaced by a complete mobile navigation row below 960px.
- **Workspace bar:** loading, clean, dirty, refreshing, and error states; branch and revision use Geist Mono.
- **Controls:** primary, secondary, and icon buttons share 6px geometry with visible focus, disabled, and busy behavior.
- **Capability and status labels:** ready, missing-prerequisite, unconfigured, queued, running, succeeded, blocked, and failed are text-plus-color states.
- **Evidence panels:** repository facts, pack cards, action rows, job rows, empty states, and errors use the same surface, divider, and spacing rules.
- **Overlays:** the quick-action dialog and jobs drawer retain clear headings, close controls, and bounded internal scroll regions.
- **Scroll ownership:** the evidence canvas owns page scrolling; the navigation rail and long overlay lists scroll only within their explicit regions.

## Responsive and accessible behavior

The shell reflows at 960px and compacts again at 720px and 420px. Keyboard focus is never removed, icon-only controls have accessible names, status is not conveyed by color alone, and reduced-motion preferences suppress nonessential transitions.

## Refusals

No fabricated CPU, memory, latency, session, SSH, or repository data. No gradient text, decorative glow, glass chrome, faux terminal language, or monospace-as-costume. Capability labels must be derived from backend truth.
