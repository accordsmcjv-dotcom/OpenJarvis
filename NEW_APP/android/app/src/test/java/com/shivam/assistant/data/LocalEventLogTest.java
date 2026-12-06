package com.shivam.assistant.data;
import android.content.Context;
import org.junit.Test;import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
import static org.junit.Assert.*;
@RunWith(RobolectricTestRunner.class)
public class LocalEventLogTest {
 private Context context(){Context c=RuntimeEnvironment.getApplication();LocalEventLog.clear(c);return c;}
 @Test public void recordsAndReturnsNewestFirst(){Context c=context();LocalEventLog.record(c,"screen_opened");LocalEventLog.record(c,"feature_selected");assertEquals(2,LocalEventLog.recent(c).size());assertEquals("feature_selected",LocalEventLog.recent(c).get(0).label);}
 @Test public void capsHistoryAtOneHundred(){Context c=context();for(int i=0;i<125;i++)LocalEventLog.record(c,"event_"+i);assertEquals(100,LocalEventLog.recent(c).size());assertEquals("event_124",LocalEventLog.recent(c).get(0).label);}
 @Test public void rejectsSecretLikeLabels(){Context c=context();LocalEventLog.record(c,"api_key=do_not_store");LocalEventLog.record(c,"password entered");assertTrue(LocalEventLog.recent(c).isEmpty());}
 @Test public void rejectsControlAndOversizedLabels(){Context c=context();LocalEventLog.record(c,"bad\nlabel");LocalEventLog.record(c,new String(new char[81]).replace("\\0","x"));assertTrue(LocalEventLog.recent(c).isEmpty());}
 @Test public void clearRemovesHistory(){Context c=context();LocalEventLog.record(c,"opened_settings");LocalEventLog.clear(c);assertTrue(LocalEventLog.recent(c).isEmpty());}
}
