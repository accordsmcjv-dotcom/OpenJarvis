# SHIVAM Smart Watchman

Smart Watchman is an opt-in Android foreground service. It is started only after the user presses **निरीक्षण सुरू करा** in Settings and remains visible through an ongoing notification.

## Monitoring and alerts

- Battery: warns once when the battery reaches 20% or lower while not charging; clears the alert state after recovery.
- Battery temperature: warns at 45°C or above and clears after it cools to 42°C or below.
- Android thermal state: on Android 10+, warns at the severe thermal level and above.
- Storage: warns when free internal storage is at or below 5 GB or 10% of total capacity; clears after recovery above the hysteresis threshold.
- Memory: uses Android's system low-memory signal and warns when the OS reports low memory.
- Internet: uses Android's validated default-network callbacks to report loss of usable internet.
- Wi-Fi: checks RSSI and warns below -78 dBm; clears after signal improves to -72 dBm. Cellular signal strength is not inspected and no phone-state or location permission is requested.

A five-minute safety poll complements battery, network, Wi-Fi and thermal callbacks. Alerts are de-duplicated until the corresponding condition recovers.

## Persistence and privacy

- The service uses Android's specialUse foreground-service type and an ongoing notification.
- If the user enabled Watchman, a boot receiver attempts to restore it after device restart or app update. Android or the device manufacturer may still restrict background service startup; users can re-enable it from Settings if restoration is blocked.
- No telemetry is uploaded to a server. The Settings panel reads local Android telemetry on demand while the page is open.
- Android notification permission is required for visible alert notifications. The app requests notification permission during its normal permission flow.

## Validation

CI compiles the Android Java sources and runs frontend tests/TypeScript build. Device-specific behaviour, notification delivery, OEM battery-management restrictions and reboot restoration still require a real Android phone test. This change does not build an APK.
