package com.shivam.assistant.net;

import static org.junit.Assert.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;

@RunWith(RobolectricTestRunner.class)
public class ShivamApiClientValidationTest {
    @Test public void acceptsHttpsHostAndNormalizesTrailingSlash() {
        assertEquals("https://api.example.com/v1",ShivamApiClient.validateBaseUrl("https://api.example.com/v1/"));
    }
    @Test public void rejectsHttpMissingHostAndCredentialUrls() {
        for(String url:new String[]{"http://api.example.com","https://","https://user:pass@example.com","https://example.com/path?token=x","https://example.com/#fragment"," "}) {
            try { ShivamApiClient.validateBaseUrl(url); fail("unsafe URL accepted: "+url); }
            catch(IllegalArgumentException expected) {}
        }
    }
    @Test public void acceptsOnlyVersionedSafeApiPaths() {
        ShivamApiClient.validatePath("/v1/deep-research");
        for(String path:new String[]{null,"/v2/test","/v1/../admin","/v1/a\\\\b","/v1/test?secret=x","/v1/test#part"}) {
            try { ShivamApiClient.validatePath(path); fail("unsafe path accepted"); }
            catch(IllegalArgumentException expected) {}
        }
    }
}
