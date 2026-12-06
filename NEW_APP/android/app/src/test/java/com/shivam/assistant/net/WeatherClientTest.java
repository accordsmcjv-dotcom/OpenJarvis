package com.shivam.assistant.net;

import static org.junit.Assert.*;
import org.junit.Test;

public class WeatherClientTest {
    @Test public void mapsWeatherCodesToMarathi(){
        assertEquals("निरभ्र आकाश",WeatherClient.description(0));
        assertEquals("पाऊस",WeatherClient.description(63));
        assertEquals("मेघगर्जनेसह वादळ",WeatherClient.description(95));
        assertTrue(WeatherClient.description(-1).contains("उपलब्ध नाही"));
    }
}
