package com.shivam.assistant.data;
import java.util.Locale;
/** Offline unit conversion for common length, mass, time and temperature units. */
public final class SmartConverter {
 private SmartConverter(){}
 public static double convert(double value,String from,String to){
  String a=norm(from),b=norm(to); if(a.equals(b))return value;
  String ca=category(a),cb=category(b);
  if(ca==null||!ca.equals(cb))throw new IllegalArgumentException("दोन्ही एकक एकाच प्रकारातील असावीत.");
  if("temperature".equals(ca))return temperature(value,a,b);
  return value*factor(a)/factor(b);
 }
 private static String norm(String s){return s==null?"":s.trim().toLowerCase(Locale.ROOT);}
 private static String category(String u){
  if("m km cm mm mi ft in".contains(" "+u+" ")||u.matches("m|km|cm|mm|mi|ft|in"))return "length";
  if(u.matches("kg|g|mg|lb|oz"))return "mass";
  if(u.matches("s|sec|min|h|hr|day"))return "time";
  if(u.matches("c|°c|f|°f|k"))return "temperature";
  return null;
 }
 private static double factor(String u){
  switch(u){case "m":return 1;case "km":return 1000;case "cm":return .01;case "mm":return .001;case "mi":return 1609.344;case "ft":return .3048;case "in":return .0254;
   case "kg":return 1;case "g":return .001;case "mg":return .000001;case "lb":return .45359237;case "oz":return .028349523125;
   case "s":case "sec":return 1;case "min":return 60;case "h":case "hr":return 3600;case "day":return 86400;default:throw new IllegalArgumentException("एकक ओळखता आले नाही.");}
 }
 private static double temperature(double v,String a,String b){
  double c;if(a.equals("c")||a.equals("°c"))c=v;else if(a.equals("f")||a.equals("°f"))c=(v-32)*5/9;else c=v-273.15;
  if(b.equals("c")||b.equals("°c"))return c;if(b.equals("f")||b.equals("°f"))return c*9/5+32;return c+273.15;
 }
}
