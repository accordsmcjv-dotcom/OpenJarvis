# Temporary Tauri zbus 6 migration

The Linux desktop dependency graph currently pulls vulnerable zbus 5.x and pre-fixed zbus 6.x through the Tauri notification and single-instance plugins. RustSec's current fix requires zbus 6.9.0 or newer; there is no patched zbus 5.x line.

This branch temporarily pins the two plugins to exact upstream migration commits while the official Tauri plugin workspace releases are pending:

- `tauri-plugin-notification`: `owenpkent/plugins-workspace@b5658b33da66493972e5430d80817897aaaa5079` (upstream PR #3792).
- `tauri-plugin-single-instance`: `owenpkent/plugins-workspace@f88a7fdae2e6467803a5ac7fd5cc58f066b4eb58` (upstream PR #3759).

Both source changes migrate Linux D-Bus operations from zbus 5 to zbus 6. The dependency constraints permit Cargo to resolve zbus 6.9.0 or newer when refreshing the lockfile.

## Important limitations

- These upstream changes are not yet released as official crates.io versions. The pins are exact immutable commits, not floating branches, but remain provisional third-party source dependencies.
- The single-instance callback has new Linux D-Bus threading constraints documented upstream; do not perform blocking zbus calls or destroy the instance from inside that callback.
- This branch is a validation proposal only. Do not merge until Cargo resolves zbus 6.9.0+, Linux/Windows/macOS desktop builds pass, and the upstream changes receive suitable review or official releases supersede these pins.
- Replace the git pins with official crates.io versions as soon as the Tauri workspace publishes the zbus 6 migration.
