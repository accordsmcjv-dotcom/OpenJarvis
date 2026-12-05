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