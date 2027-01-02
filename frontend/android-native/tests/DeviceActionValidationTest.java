package com.openjarvis.app;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class DeviceActionValidationTest {
    @Test
    public void validatesAndroidPackageNames() {
        assertTrue(DeviceActionValidation.isValidPackageName("com.example.app"));
        assertFalse(DeviceActionValidation.isValidPackageName("com"));
        assertFalse(DeviceActionValidation.isValidPackageName("com..app"));
        assertFalse(DeviceActionValidation.isValidPackageName("com.example;#"));
    }

    @Test
    public void validatesPhoneNumbers() {
        assertTrue(DeviceActionValidation.isValidPhoneNumber("+919876543210"));
        assertTrue(DeviceActionValidation.isValidPhoneNumber("9876543210"));
        assertFalse(DeviceActionValidation.isValidPhoneNumber("123"));
        assertFalse(DeviceActionValidation.isValidPhoneNumber("+91 9876543210"));
    }

    @Test
    public void validatesSettingsSections() {
        assertTrue(DeviceActionValidation.isValidSettingsSection("wifi"));
        assertTrue(DeviceActionValidation.isValidSettingsSection("general"));
        assertFalse(DeviceActionValidation.isValidSettingsSection("admin"));
    }
}
