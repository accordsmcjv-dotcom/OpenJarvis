# SHIVAM New App — Feature Parity Checklist

**Rule:** nothing is considered carried over until its old implementation is located, the new implementation exists, and a test/check verifies it. Current status for all items: `AUDIT / NOT PORTED YET`.

## A. App shell and visual experience
- [ ] New app package/identity and independent data storage
- [ ] Cinematic Reactor HUD as the actual home screen
- [ ] Reactor states: idle, listening, thinking, speaking, executing
- [ ] Glass telemetry panel; retain its established internal layout
- [ ] Main navigation / app drawer / menu board
- [ ] Dashboard kept separate from Reactor home
- [ ] Responsive phone layout, safe areas, accessibility and reduced motion
- [ ] Device status telemetry: time, battery, network/Wi-Fi, storage, RAM, thermal and ringer/DND where Android permits
- [ ] Notifications, screen/lock and headphone status where permissions/APIs permit
- [ ] Weather location preference: Badnera default and Shrirampur option

## B. AI, chat and voice
- [ ] Marathi-first assistant instructions and respectful language
- [ ] Gemini provider/API configuration and streaming chat
- [ ] Conversation history, new chat, rename/archive/delete flows
- [ ] Chat attachments, image understanding and supported file handling
- [ ] Voice input and command capture
- [ ] Swapnil J ElevenLabs voice integration (configured voice ID; key entered privately in app)
- [ ] Local Android speech fallback when cloud voice is unavailable
- [ ] Speech queue, interrupt/stop, playback controls and language handling
- [ ] Safe local encrypted API-key storage; no secrets in source or logs

## C. Wake Word — critical acceptance area
- [ ] Offline SHIVAM keyword detection bundled in app
- [ ] Quiet waiting: no beep, mic tick or repeated audible alert
- [ ] Android 14 foreground microphone service permission/lifecycle correct
- [ ] Service start only from valid user-visible/eligible app state and persist legally
- [ ] Robust model initialization; no indefinite `creating_keyword_spotter`
- [ ] Audio focus and microphone ownership handled
- [ ] Wake -> capture command -> answer -> silently resume listening
- [ ] Battery/memory use measured and bounded
- [ ] Wake diagnostics visible inside app, with clear error and state
- [ ] Restart/reboot, screen-off, app-switched and permission-revoked behavior tested
- [ ] Never disable Wake Word as a temporary workaround

## D. Assistant memory and personal workspace
- [ ] User-approved memory and recall
- [ ] Smart recall / semantic search
- [ ] Notes and quick capture
- [ ] Reminders, alarms and snooze
- [ ] Tasks, calendar/planning and time optimizer
- [ ] Digital Twin / personal assistant profile
- [ ] Work Organizer and daily briefing
- [ ] Backup, restore and export/import

## E. Existing repository feature modules to audit and preserve
- [ ] Agents / agent builder and agent management
- [ ] Data Sources and connector integrations
- [ ] Settings and cloud-provider settings
- [ ] Self Health / diagnostics and logs
- [ ] Attention / notifications and focus-related tools
- [ ] Site Management
- [ ] Site Reminders
- [ ] Government Schemes
- [ ] Smart Calculator
- [ ] Smart Converter
- [ ] Photo Editor
- [ ] App Drawer / installed-app access features (within Android permission limits)
- [ ] Analytics / usage insights
- [ ] Invitation / sharing workflows
- [ ] Authentication and account/session handling
- [ ] Offline status and limited-offline features
- [ ] Server/API functions and tools engine parity

## F. Research, utilities and advanced capabilities previously requested
- [ ] Deep Research / web research flow
- [ ] Search and source citations
- [ ] Weather and local information
- [ ] Translation and writing assistance
- [ ] File/document summarization and extraction
- [ ] Image generation/editing entry points (preserve user-supplied face identity for edits)
- [ ] Smart calculations and unit/currency conversions
- [ ] Phone actions and app launching only where Android grants permission
- [ ] Automation/scheduling with explicit user control
- [ ] Privacy, permission and security controls

## G. Release and verification
- [ ] Feature-by-feature old code/API audit completed
- [ ] New app contains no runtime dependency on Termux
- [ ] Frontend tests, lint/type checks and production build pass
- [ ] Android Gradle build and manifest/permission audit pass
- [ ] Install/startup/crash smoke test
- [ ] Wake Word real-device acceptance test on Android 14 / POCO C55
- [ ] Verify all navigation routes and feature entry points
- [ ] APK artifact uploaded by GitHub Actions and exact file/size verified
- [ ] Release notes and known limitations recorded

**Do not claim feature parity or a final APK until all applicable boxes are checked.**