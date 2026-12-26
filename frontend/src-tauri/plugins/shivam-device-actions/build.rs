const COMMANDS: &[&str] = &[
    "launch_app",
    "adjust_volume",
    "set_torch",
    "open_dialer",
    "compose_sms",
    "open_settings",
    "lock_screen",
    "wake_screen",
];

fn main() {
    tauri_plugin::Builder::new(COMMANDS)
        .android_path("android")
        .build();

    let target_os = std::env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();
    let mobile = target_os == "android" || target_os == "ios";
    println!("cargo:rustc-check-cfg=cfg(mobile)");
    println!("cargo:rustc-check-cfg=cfg(desktop)");
    if mobile {
        println!("cargo:rustc-cfg=mobile");
    } else {
        println!("cargo:rustc-cfg=desktop");
    }
}
