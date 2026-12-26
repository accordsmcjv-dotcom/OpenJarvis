package com.openjarvis.app;

import java.util.regex.Pattern;

final class DeviceActionValidation {
    private static final Pattern PACKAGE_NAME =
        Pattern.compile("^[A-Za-z][A-Za-z0-9_]*(\\\\.[A-Za-z][A-Za-z0-9_]*)+$");
    private static final Pattern PHONE_NUMBER = Pattern.compile("^\\\\+?[0-9]{7,15}$");

    private DeviceActionValidation() {}

    static boolean isValidPackageName(String value) {
        return value != null && PACKAGE_NAME.matcher(value).matches();
    }

    static boolean isValidPhoneNumber(String value) {
        return value != null && PHONE_NUMBER.matcher(value).matches();
    }

    static boolean isValidSettingsSection(String value) {
        return "general".equals(value)
            || "wifi".equals(value)
            || "bluetooth".equals(value)
            || "display".equals(value)
            || "sound".equals(value)
            || "location".equals(value);
    }
}
