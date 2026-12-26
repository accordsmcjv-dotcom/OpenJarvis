# SHIVAM Android device actions — native integration plan

## Architecture decision

The checked-in frontend is a **Tauri 2** application, not a Capacitor application:
- `frontend/package.json` depends on `@tauri-apps/api` and `@tauri-apps/cli`.
- The desktop host is configured in `frontend/src-tauri/tauri.conf.json`.
- There is no checked-in Capacitor Android project or `@capacitor/android` dependency.

The standalone `frontend/android-native/ShivamDeviceActionsPlugin.java` imports `com.getcapacitor.*`. It is therefore not a valid Tauri plugin and must not be copied into a generated Android source directory or mutated at build time.

## Required implementation

This work must be implemented as a Tauri 2 Android plugin (Kotlin/Java Android implementation plus the matching Rust plugin crate and frontend bridge), not as a Capacitor plugin.

1. Create a dedicated Tauri plugin crate for SHIVAM device actions, with a Rust command surface and Android implementation.
2. Implement only the supported user-approved actions: launch app, adjust media volume, open dialer, open settings, compose SMS, torch, and screen actions only where Android permits them.
3. Register the plugin in the Tauri application builder and expose a typed frontend API. Keep desktop/web fallbacks explicit and safe.
4. Add Android manifest declarations only for permissions actually required. Do not request call/SMS permissions when using system intents.
5. Remove the build-time Java source mutation script and the orphaned Capacitor implementation once the Tauri implementation is wired.
6. Add Rust/TypeScript contract tests and Android-side tests for validation, permission denial, unavailable hardware, and intent construction.
7. Add a clean Android compile job that runs Tauri Android initialization/build with the Android SDK and JDK, then run the full existing CI.

## Safety and acceptance criteria

- Every device-changing action must request explicit user approval before invocation.
- Calling a phone number must open the system dialer; SHIVAM must not place a call silently.
- SMS must open the system composer; SHIVAM must not send messages silently.
- No APK/release artifact is to be produced as part of this PR.
- Keep this PR Draft until the Android project compiles from a clean checkout and all relevant checks pass.

## Current status

This commit records the architecture correction and acceptance criteria only. It does **not** claim that the native plugin, manifest, or Android compile has been implemented. Those are the remaining implementation tasks for this branch.
