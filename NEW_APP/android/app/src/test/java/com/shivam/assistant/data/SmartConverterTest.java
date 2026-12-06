package com.shivam.assistant.data;

import org.junit.Test;
import static org.junit.Assert.*;

public class SmartConverterTest {
    @Test public void convertsLength() { assertEquals(1, SmartConverter.convert(1000, "m", "km"), 1e-9); }
    @Test public void convertsMass() { assertEquals(1000, SmartConverter.convert(1, "kg", "g"), 1e-9); }
    @Test public void convertsTime() { assertEquals(120, SmartConverter.convert(2, "min", "s"), 1e-9); }
    @Test public void convertsTemperature() { assertEquals(32, SmartConverter.convert(0, "C", "F"), 1e-9); }
    @Test public void acceptsEquivalentUnits() { assertEquals(2, SmartConverter.convert(2, "km", "km"), 0); }
    @Test(expected=IllegalArgumentException.class) public void rejectsMixedCategories() { SmartConverter.convert(1, "km", "kg"); }
    @Test(expected=IllegalArgumentException.class) public void rejectsUnknownUnit() { SmartConverter.convert(3, "parsecs", "m"); }
    @Test(expected=IllegalArgumentException.class) public void rejectsSameUnknownUnit() { SmartConverter.convert(3, "parsecs", "parsecs"); }
    @Test(expected=IllegalArgumentException.class) public void rejectsInfiniteInput() { SmartConverter.convert(Double.POSITIVE_INFINITY, "m", "km"); }
    @Test(expected=IllegalArgumentException.class) public void rejectsBelowAbsoluteZero() { SmartConverter.convert(-274, "C", "K"); }
    @Test public void convertsAbsoluteZero() { assertEquals(0, SmartConverter.convert(-273.15, "C", "K"), 1e-9); }
}
