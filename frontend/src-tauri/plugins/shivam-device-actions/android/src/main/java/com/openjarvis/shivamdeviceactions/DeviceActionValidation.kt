package com.openjarvis.shivamdeviceactions

internal object DeviceActionValidation {
    private val packagePattern = Regex("^[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+$")
    private val phonePattern = Regex("^\\+?[0-9]{7,15}$")
    private val settingsSections = setOf("general", "wifi", "bluetooth", "display", "sound", "location")

    fun isValidPackageName(value: String): Boolean = packagePattern.matches(value)
    fun isValidPhoneNumber(value: String): Boolean = phonePattern.matches(value)
    fun isValidSettingsSection(value: String): Boolean = value in settingsSections
}
