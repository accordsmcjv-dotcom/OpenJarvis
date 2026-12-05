# SHIVAM — New Independent Android App

This workspace is isolated on branch `shivam-new-independent-app`. Existing SHIVAM application source and existing branches are not modified by this new-app work.

## Build approach
- New Android app identity and startup experience; no dependency on Termux.
- Build and release APK through GitHub Actions.
- Audit existing app feature-by-feature before porting; do not mark a feature complete until implemented and tested in this new app.
- Keep API credentials out of Git. Users enter secrets in-app; never copy secrets from old app or commit them.
- Wake-word requirement: local/offline SHIVAM detection, silent idle listening, reliable Android 14 foreground-microphone lifecycle, and resume listening after response. Do not turn Wake Word off as a workaround.
- Preserve old project and old app untouched.

## Completion gate
A feature checklist, build checks, install/startup checks, and a downloadable APK artifact are required before calling the new app complete.

See `FEATURE_INVENTORY.md` for the migration checklist.
## Current engineering checkpoint
- Added an Android Keystore AES-GCM vault and an app-private encrypted credential store.
- Added an asynchronous HTTPS JSON client for the legacy service's versioned API surface.
- These foundations are not yet connected to the settings UI or a live backend. No API keys are embedded in source.
- The offline Wake Word model/runtime and complete feature modules remain unfinished; do not install the shell APK as a release.


## Offline data foundations
- `data/NotesStore.java`: private SQLite CRUD/search for notes.
- `data/ReminderStore.java`: separate private SQLite storage for pending/done/cancelled reminders.
- Reminder notification scheduling is not yet connected; these classes persist data only.


## Latest implementation notes
- Reminder storage and inexact AlarmManager notification scheduling are now separate native Android components.
- A new microphone foreground-service lifecycle shell is declared and permission-gated. It deliberately stops with MODEL_REQUIRED until a separately trained and validated SHIVAM model adapter exists; it does not pretend to listen.
- A GitHub Actions build completed successfully for the earlier checkpoint containing the offline NotesStore. Reminder notifications and the latest wake-service changes were committed after that run and still need a fresh build verification.
