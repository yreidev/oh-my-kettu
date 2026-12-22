# Repository Guidelines

## Theme Package Layout

- Keep each directory under `themes/<theme-id>/` limited to `theme.json`, optional `theme.css`, optional listing `README.md` / `README.<lang>.md` (≤ 128 KiB), and `assets/` so it passes Kettu Format 2 package checks.
- Do not put repository notes or tooling files inside `themes/<theme-id>/`.
- After editing a theme, validate `themes/<theme-id>` with Kettu's `marketplace_check` tool (and check contrast across option combinations when touching colors or backgrounds).

## Versioning Policy

Each theme tracks its own SemVer (`major.minor.patch`) independently in `themes/<theme-id>/theme.json` and the table in `README.md`.

- **Do NOT bump version** on routine debugging, incremental tweaks, intermediate commits, or docs-only edits. Wait until a coherent batch is finalized for import/release.
- **Patch (`0.1.x → 0.1.(x+1)`)**: Bug fixes, contrast adjustments, CSS fixes, or option conflict fixes at a release/re-import checkpoint.
- **Minor (`0.x.y → 0.(x+1).0`)**: New user-visible capabilities or bundled assets (new declarative option, font, sound set, icon pack, background media, or mode).
- **Major (`0.x.y → 1.0.0`, then `x+1`)**: Promote from `0.x` to `1.0.0` only when the theme is intentionally declared stable; increment major thereafter for breaking changes (removing/renaming option IDs or overhauling the visual design).
- Always keep `theme.json` and `README.md` versions in sync, and only tag the version in the commit subject when the version actually changes.
