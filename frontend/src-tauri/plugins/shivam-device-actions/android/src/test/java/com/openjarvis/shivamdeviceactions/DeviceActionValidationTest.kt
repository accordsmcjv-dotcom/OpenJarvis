package com.openjarvis.shivamdeviceactions

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DeviceActionValidationTest {
    @Test
    fun acceptsValidAndroidPackageNamesOnly() {
        assertTrue(DeviceActionValidation.isValidPackageName("com.example.app"))
        assertFalse(DeviceActionValidation.isValidPackageName("com"))
        assertFalse(DeviceActionValidation.isValidPackageName("com.example;rm"))
        assertFalse(DeviceActionValidation.isValidPackageName("com..app"))
    }

    @Test
    fun acceptsInternationalPhoneNumbersOnly() {
        assertTrue(DeviceActionValidation.isValidPhoneNumber("+919876543210"))
        assertTrue(DeviceActionValidation.isValidPhoneNumber("9876543210"))
        assertFalse(DeviceActionValidation.isValidPhoneNumber("123"))
        assertFalse(DeviceActionValidation.isValidPhoneNumber("+91 9876543210"))
        assertFalse(DeviceActionValidation.isValidPhoneNumber("9876543210;#"))
    }

    @Test
    fun acceptsOnlySupportedSettingsSections() {
        assertTrue(DeviceActionValidation.isValidSettingsSection("wifi"))
        assertTrue(DeviceActionValidation.isValidSettingsSection("general"))
        assertFalse(DeviceActionValidation.isValidSettingsSection("admin"))
    }
}
