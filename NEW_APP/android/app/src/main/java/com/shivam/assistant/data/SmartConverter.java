package com.shivam.assistant.data;

import java.util.Locale;

/** Offline unit conversion for common length, mass, time and temperature units. */
public final class SmartConverter {
    private SmartConverter() {}

    public static double convert(double value, String from, String to) {
        if (Double.isNaN(value) || Double.isInfinite(value))
            throw new IllegalArgumentException("कृपया मर्यादित संख्यात्मक मूल्य द्या.");

        String a = norm(from), b = norm(to);
        String ca = category(a), cb = category(b);
        if (ca == null || cb == null)
            throw new IllegalArgumentException("दिलेली एकक ओळखता आली नाही.");
        if (!ca.equals(cb))
            throw new IllegalArgumentException("दोन्ही एकक एकाच प्रकारातील असावीत.");

        if ("temperature".equals(ca)) {
            double result = temperature(value, a, b);
            double kelvin = toKelvin(value, a);
            if (kelvin < 0)
                throw new IllegalArgumentException("परिपूर्ण शून्यापेक्षा कमी तापमान शक्य नाही.");
            if (Double.isNaN(result) || Double.isInfinite(result))
                throw new IllegalArgumentException("रूपांतरित मूल्य मर्यादेबाहेर आहे.");
            return result;
        }
        if (a.equals(b)) return value;
        double result = value * factor(a) / factor(b);
        if (Double.isNaN(result) || Double.isInfinite(result))
            throw new IllegalArgumentException("रूपांतरित मूल्य मर्यादेबाहेर आहे.");
        return result;
    }

    private static String norm(String s) {
        return s == null ? "" : s.trim().toLowerCase(Locale.ROOT);
    }

    private static String category(String u) {
        if (u.matches("m|km|cm|mm|mi|ft|in")) return "length";
        if (u.matches("kg|g|mg|lb|oz")) return "mass";
        if (u.matches("s|sec|min|h|hr|day")) return "time";
        if (u.matches("c|°c|f|°f|k")) return "temperature";
        return null;
    }

    private static double factor(String u) {
        switch (u) {
            case "m": return 1;
            case "km": return 1000;
            case "cm": return .01;
            case "mm": return .001;
            case "mi": return 1609.344;
            case "ft": return .3048;
            case "in": return .0254;
            case "kg": return 1;
            case "g": return .001;
            case "mg": return .000001;
            case "lb": return .45359237;
            case "oz": return .028349523125;
            case "s": case "sec": return 1;
            case "min": return 60;
            case "h": case "hr": return 3600;
            case "day": return 86400;
            default: throw new IllegalArgumentException("एकक ओळखता आले नाही.");
        }
    }

    private static double toKelvin(double value, String unit) {
        if (unit.equals("c") || unit.equals("°c")) return value + 273.15;
        if (unit.equals("f") || unit.equals("°f")) return (value - 32) * 5 / 9 + 273.15;
        return value;
    }

    private static double temperature(double value, String from, String to) {
        double c;
        if (from.equals("c") || from.equals("°c")) c = value;
        else if (from.equals("f") || from.equals("°f")) c = (value - 32) * 5 / 9;
        else c = value - 273.15;

        if (to.equals("c") || to.equals("°c")) return c;
        if (to.equals("f") || to.equals("°f")) return c * 9 / 5 + 32;
        return c + 273.15;
    }
}
