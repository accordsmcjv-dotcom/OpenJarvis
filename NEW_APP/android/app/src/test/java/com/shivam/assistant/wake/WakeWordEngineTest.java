package com.shivam.assistant.wake;

import org.junit.Test;
import static org.junit.Assert.*;

public class WakeWordEngineTest {
    private static final class FakeModel implements KeywordModel {
        boolean ready;
        float confidence;
        boolean fail;
        boolean closed;
        int scoreCalls;
        FakeModel(boolean ready,float confidence){this.ready=ready;this.confidence=confidence;}
        @Override public float score(short[] pcm,int validSamples){
            scoreCalls++;
            if(closed)throw new IllegalStateException("model already closed");
            if(fail)throw new IllegalStateException("model failure");
            return confidence;
        }
        @Override public boolean isReady(){return ready && !closed;}
        @Override public void close(){closed=true;}
    }
    private static final class Events implements WakeWordEngine.Listener {
        int wakes,errors;
        WakeState state;
        @Override public void onWakeDetected(float confidence){wakes++;}
        @Override public void onStateChanged(WakeState value){state=value;}
        @Override public void onError(String detail){errors++;}
    }

    @Test public void refusesToStartWithoutTrainedModel(){
        FakeModel model=new FakeModel(false,0f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.7f,0);
        assertFalse(engine.start());
        assertEquals(WakeState.MODEL_REQUIRED,events.state);
        assertEquals(1,events.errors);
        assertFalse(engine.isRunning());
        engine.close();
    }

    @Test public void onlySignalsWhenConfidenceReachesCalibratedThreshold(){
        FakeModel model=new FakeModel(true,0.69f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.7f,0);
        assertTrue(engine.start());
        assertEquals(WakeState.LISTENING,events.state);
        engine.accept(new short[]{1,2,3},3);
        assertEquals(0,events.wakes);
        model.confidence=0.91f;
        engine.accept(new short[]{1,2,3},3);
        assertEquals(1,events.wakes);
        engine.close();
        assertEquals(WakeState.OFF,events.state);
    }

    @Test public void cooldownSuppressesRepeatedWakeEvents(){
        FakeModel model=new FakeModel(true,0.99f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,60_000);
        assertTrue(engine.start());
        engine.accept(new short[]{1,2},2);
        engine.accept(new short[]{1,2},2);
        assertEquals(1,events.wakes);
        engine.close();
    }

    @Test public void ignoresInvalidFramesAndNonFiniteModelScores(){
        FakeModel model=new FakeModel(true,Float.NaN);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,0);
        assertTrue(engine.start());
        engine.accept(null,1);
        engine.accept(new short[]{1},0);
        engine.accept(new short[]{1},2);
        engine.accept(new short[]{1},1);
        assertEquals(0,events.wakes);
        assertEquals(0,events.errors);
        engine.close();
    }

    @Test public void modelFailureStopsEngineAndReportsError(){
        FakeModel model=new FakeModel(true,0.9f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,0);
        assertTrue(engine.start());
        model.fail=true;
        engine.accept(new short[]{1},1);
        assertFalse(engine.isRunning());
        assertEquals(WakeState.ERROR,events.state);
        assertEquals(1,events.errors);
        engine.close();
    }

    @Test public void rejectsUncalibratedThresholdAndNegativeCooldown(){
        Events events=new Events();FakeModel model=new FakeModel(true,0f);
        try{new WakeWordEngine(model,events,0f,0);fail();}catch(IllegalArgumentException expected){}
        try{new WakeWordEngine(model,events,0.5f,-1);fail();}catch(IllegalArgumentException expected){}
        try{new WakeWordEngine(model,events,Float.NaN,0);fail();}catch(IllegalArgumentException expected){}
    }

    @Test public void canStartAfterModelBecomesReady(){
        FakeModel model=new FakeModel(false,0.9f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,0);
        assertFalse(engine.start());
        model.ready=true;
        assertTrue(engine.start());
        assertEquals(WakeState.LISTENING,events.state);
        engine.close();
    }

    @Test public void stoppedEngineIgnoresFurtherFrames(){
        FakeModel model=new FakeModel(true,0.99f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,0);
        assertTrue(engine.start());
        engine.stop();
        engine.accept(new short[]{1,2},2);
        assertEquals(0,events.wakes);
        assertEquals(WakeState.OFF,events.state);
        engine.close();
    }

    @Test public void closeIsIdempotentAndPreventsRestartOrInference(){
        FakeModel model=new FakeModel(true,0.99f);Events events=new Events();
        WakeWordEngine engine=new WakeWordEngine(model,events,0.5f,0);
        assertTrue(engine.start());
        engine.close();
        int callsAtClose=model.scoreCalls;
        engine.close();
        assertFalse(engine.start());
        engine.accept(new short[]{1,2},2);
        assertTrue(model.closed);
        assertEquals(callsAtClose,model.scoreCalls);
        assertEquals(0,events.wakes);
        assertEquals(1,events.errors);
        assertEquals(WakeState.ERROR,events.state);
    }
}
