package com.shivam.assistant.data;

/** Safe, offline arithmetic parser. No scripting engine or code evaluation. */
public final class SmartCalculator {
    private SmartCalculator() {}
    public static double evaluate(String expression) {
        if (expression == null || expression.trim().isEmpty() || expression.length() > 200)
            throw new IllegalArgumentException("कृपया 1 ते 200 अक्षरांचे गणित लिहा.");
        Parser p = new Parser(expression);
        double value = p.expression();
        p.skip();
        if (!p.end()) throw new IllegalArgumentException("गणितातील चिन्ह किंवा संख्या तपासा.");
        if (!Double.isFinite(value)) throw new IllegalArgumentException("उत्तर मर्यादेबाहेर आहे.");
        return value;
    }
    private static final class Parser {
        final String s; int i;
        Parser(String s){this.s=s;}
        boolean end(){return i>=s.length();}
        void skip(){while(!end()&&Character.isWhitespace(s.charAt(i)))i++;}
        boolean take(char c){skip();if(!end()&&s.charAt(i)==c){i++;return true;}return false;}
        double expression(){double v=term();while(true){if(take('+'))v+=term();else if(take('-'))v-=term();else return v;}}
        double term(){double v=factor();while(true){if(take('*'))v*=factor();else if(take('/')){double d=factor();if(d==0)throw new IllegalArgumentException("शून्याने भागाकार करता येत नाही.");v/=d;}else return v;}}
        double factor(){
            if(take('+'))return factor();if(take('-'))return -factor();
            if(take('(')){double v=expression();if(!take(')'))throw new IllegalArgumentException("कंस पूर्ण करा.");return v;}
            skip();int start=i;boolean dot=false;
            while(!end()){char c=s.charAt(i);if(c>='0'&&c<='9'){i++;continue;}if(c=='.'&&!dot){dot=true;i++;continue;}break;}
            if(start==i||s.substring(start,i).equals("."))throw new IllegalArgumentException("संख्या किंवा कंस अपेक्षित आहे.");
            try{return Double.parseDouble(s.substring(start,i));}catch(NumberFormatException e){throw new IllegalArgumentException("संख्या योग्य नाही.");}
        }
    }
}
