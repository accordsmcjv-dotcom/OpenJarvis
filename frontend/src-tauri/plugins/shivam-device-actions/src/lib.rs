use tauri::{plugin::TauriPlugin, Runtime};

/// Registers SHIVAM's native device-action bridge.
///
/// Android implementation is supplied by the Kotlin plugin in `android/`.
/// No native action is silently executed by this Rust registration layer.
pub fn init<R: Runtime>() -> TauriPlugin<R> {
    tauri::plugin::Builder::new("shivam-device-actions")
        .setup(|_app, api| {
            #[cfg(target_os = "android")]
            api.register_android_plugin(
                "com.openjarvis.shivamdeviceactions",
                "ShivamDeviceActionsPlugin",
            )?;
            Ok(())
        })
        .build()
}
