package com.shivam.assistant.data;
import org.junit.Test;import static org.junit.Assert.*;
public class GovernmentSchemeCatalogTest {
 @Test public void catalogHasDiscoveryPortal(){assertTrue(GovernmentSchemeCatalog.search("myScheme").size()>0);}
 @Test public void categorySearchWorks(){assertTrue(GovernmentSchemeCatalog.search("शेती").size()>=2);}
 @Test public void blankSearchReturnsAll(){assertEquals(GovernmentSchemeCatalog.all().size(),GovernmentSchemeCatalog.search("").size());}
 @Test public void linksAreHttpsAndApprovedDomains(){for(GovernmentSchemeCatalog.Scheme s:GovernmentSchemeCatalog.all())assertTrue(s.title,GovernmentSchemeCatalog.isOfficialHttps(s.url));}
 @Test public void rejectsUntrustedLinks(){assertFalse(GovernmentSchemeCatalog.isOfficialHttps("http://pmkisan.gov.in/"));assertFalse(GovernmentSchemeCatalog.isOfficialHttps("https://pmkisan.gov.in.evil.example/"));assertFalse(GovernmentSchemeCatalog.isOfficialHttps("https://user@pmkisan.gov.in/"));}
}
