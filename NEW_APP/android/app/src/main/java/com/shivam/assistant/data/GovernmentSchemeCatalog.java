package com.shivam.assistant.data;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
/** Curated directory of official scheme discovery/application portals; no eligibility inference. */
public final class GovernmentSchemeCatalog {
 public static final class Scheme {
  public final String title,category,summary,url;
  Scheme(String t,String c,String s,String u){title=t;category=c;summary=s;url=u;}
 }
 private static final List<Scheme> ALL;
 static {
  List<Scheme> x=new ArrayList<>();
  x.add(new Scheme("myScheme • सरकारी योजना शोध","सर्वांसाठी","केंद्र व राज्य योजनांची माहिती आणि पात्रतेनुसार शोध.","https://www.myscheme.gov.in/"));
  x.add(new Scheme("National Portal of India","सर्वांसाठी","भारत सरकारच्या योजना व नागरिक सेवा शोधा.","https://www.india.gov.in/"));
  x.add(new Scheme("PM-KISAN","शेती","शेतकरी सन्मान निधीची अधिकृत माहिती व लाभार्थी सेवा.","https://pmkisan.gov.in/"));
  x.add(new Scheme("Ayushman Bharat • PM-JAY","आरोग्य","आरोग्य संरक्षण योजना आणि अधिकृत लाभार्थी माहिती.","https://pmjay.gov.in/"));
  x.add(new Scheme("PMAY-Gramin","घरकुल","ग्रामीण घरकुल योजनेची अधिकृत माहिती.","https://pmayg.nic.in/"));
  x.add(new Scheme("PMAY-Urban","घरकुल","शहरी घरकुल कार्यक्रमाची अधिकृत माहिती.","https://pmay-urban.gov.in/"));
  x.add(new Scheme("PM Ujjwala Yojana","महिला व कुटुंब","एलपीजी कनेक्शन योजनेची अधिकृत माहिती.","https://www.pmuy.gov.in/"));
  x.add(new Scheme("National Scholarship Portal","शिक्षण","केंद्र सरकारच्या शिष्यवृत्तींसाठी अधिकृत पोर्टल.","https://scholarships.gov.in/"));
  x.add(new Scheme("PM Jan-Dhan Yojana","बँकिंग","आर्थिक समावेशन आणि जनधन खात्याची माहिती.","https://pmjdy.gov.in/"));
  x.add(new Scheme("PM Fasal Bima Yojana","शेती","पीक विमा योजनेची माहिती व सेवा.","https://pmfby.gov.in/"));
  x.add(new Scheme("National Career Service","रोजगार","नोकरी शोध व रोजगार सेवांसाठी सरकारी पोर्टल.","https://www.ncs.gov.in/"));
  ALL=Collections.unmodifiableList(x);
 }
 private GovernmentSchemeCatalog(){}
 public static List<Scheme> all(){return ALL;}
 public static List<Scheme> search(String query){
  String q=query==null?"":query.trim().toLowerCase(Locale.ROOT);
  List<Scheme> out=new ArrayList<>();
  for(Scheme s:ALL)if(q.isEmpty()||s.title.toLowerCase(Locale.ROOT).contains(q)||s.category.toLowerCase(Locale.ROOT).contains(q)||s.summary.toLowerCase(Locale.ROOT).contains(q))out.add(s);
  return Collections.unmodifiableList(out);
 }
 public static boolean isOfficialHttps(String url){
  if(url==null||!url.startsWith("https://")||url.contains("@")||url.contains(".."))return false;
  String host=url.substring(8).split("[/:?#]",2)[0].toLowerCase(Locale.ROOT);
  return host.equals("myscheme.gov.in")||host.equals("www.myscheme.gov.in")||host.equals("india.gov.in")||host.equals("www.india.gov.in")||host.equals("pmkisan.gov.in")||host.equals("pmjay.gov.in")||host.equals("pmayg.nic.in")||host.equals("pmay-urban.gov.in")||host.equals("pmuy.gov.in")||host.equals("www.pmuy.gov.in")||host.equals("scholarships.gov.in")||host.equals("pmjdy.gov.in")||host.equals("pmfby.gov.in")||host.equals("ncs.gov.in")||host.equals("www.ncs.gov.in");
 }
}
