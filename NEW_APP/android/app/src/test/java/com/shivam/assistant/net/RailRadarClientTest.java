package com.shivam.assistant.net;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.json.JSONObject;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
public class RailRadarClientTest {
    @Test public void acceptsTrainLiveQuery(){RailRadarClient.validate("railradar-test-key","live","12109",null,null);}
    @Test public void acceptsScheduleQuery(){RailRadarClient.validate("railradar-test-key","schedule","12109",null,null);}
    @Test public void acceptsStationBoardQuery(){RailRadarClient.validate("railradar-test-key","station","PUNE",null,null);}
    @Test public void acceptsBetweenStationsQuery(){RailRadarClient.validate("railradar-test-key","between",null,"PUNE","MMCT");}
    @Test public void rejectsMissingKey(){
        try{RailRadarClient.validate(" ","live","12109",null,null);fail("Expected missing key rejection");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("API Key"));}
    }
    @Test public void rejectsInvalidTrainNumber(){
        try{RailRadarClient.validate("railradar-test-key","live","",null,null);fail("Expected train validation");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("ट्रेन"));}
    }
    @Test public void rejectsInvalidStationCode(){
        try{RailRadarClient.validate("railradar-test-key","station","PUNE 1",null,null);fail("Expected station validation");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("स्थानक"));}
    }
    @Test public void rejectsSameOriginAndDestination(){
        try{RailRadarClient.validate("railradar-test-key","between",null,"PUNE","pune");fail("Expected distinct stations");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("वेगवेगळी"));}
    }
    @Test public void formatsScheduleStopsInMarathi() throws Exception {
        JSONObject data=new JSONObject("{\"train\":{\"number\":\"12919\",\"name\":\"Malwa SF Express\",\"source\":{\"name\":\"Indore\"},\"destination\":{\"name\":\"Katra\"},\"distance\":1639.3,\"duration\":1720,\"totalHalts\":49,\"runDays\":[\"Mon\",\"Tue\"]},\"route\":[{\"sequence\":1,\"station\":{\"name\":\"Indore Jn\"},\"departure\":\"11:50\",\"platform\":\"3\"}]}");
        String summary=RailRadarClient.toMarathiSummary("schedule",data);
        assertTrue(summary.contains("वेळापत्रकातील थांबे"));
        assertTrue(summary.contains("धावण्याचे दिवस: Mon, Tue"));
        assertTrue(summary.contains("Indore Jn"));
        assertTrue(summary.contains("प्रस्थान 11:50"));
        assertFalse(summary.contains("{\"train\""));
    }

    @Test public void formatsBetweenStationTrainsInMarathi() throws Exception {
        JSONObject data=new JSONObject("{\"from\":{\"name\":\"Ujjain Jn\"},\"to\":{\"name\":\"Indore Jn\"},\"count\":1,\"trains\":[{\"train\":{\"number\":\"19304\",\"name\":\"Bhopal - Indore Express\"},\"from\":{\"departure\":\"03:05\"},\"to\":{\"arrival\":\"04:45\"},\"distance\":79.4,\"duration\":100,\"totalHaltsBetween\":1}]}");
        String summary=RailRadarClient.toMarathiSummary("between",data);
        assertTrue(summary.contains("उपलब्ध गाड्या: 1"));
        assertTrue(summary.contains("19304"));
        assertTrue(summary.contains("प्रस्थान: 03:05"));
        assertTrue(summary.contains("आगमन: 04:45"));
        assertFalse(summary.contains("{\"from\""));
    }

    @Test public void rejectsUnknownQueryKind(){
        try{RailRadarClient.validate("railradar-test-key","pnr","1234567890",null,null);fail("Expected unknown query");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("अज्ञात"));}
    }
}
