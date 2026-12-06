package com.shivam.assistant.net;

import org.junit.Test;
import static org.junit.Assert.*;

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
    @Test public void rejectsUnknownQueryKind(){
        try{RailRadarClient.validate("railradar-test-key","pnr","1234567890",null,null);fail("Expected unknown query");}
        catch(IllegalArgumentException expected){assertTrue(expected.getMessage().contains("अज्ञात"));}
    }
}
