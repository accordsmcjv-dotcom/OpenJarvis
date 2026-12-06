package com.shivam.assistant.data;
import org.junit.Test;
import static org.junit.Assert.*;
public class SmartCalculatorTest {
 @Test public void followsOperatorPrecedence(){assertEquals(14,SmartCalculator.evaluate("2 + 3 * 4"),0.000001);}
 @Test public void supportsParenthesesAndUnary(){assertEquals(-9,SmartCalculator.evaluate("-(2+1)*3"),0.000001);}
 @Test public void supportsDecimalAndDivision(){assertEquals(2.5,SmartCalculator.evaluate("5 / 2"),0.000001);}
 @Test(expected=IllegalArgumentException.class) public void rejectsDivisionByZero(){SmartCalculator.evaluate("4/0");}
 @Test(expected=IllegalArgumentException.class) public void rejectsTrailingCode(){SmartCalculator.evaluate("2+2; alert(1)");}
 @Test(expected=IllegalArgumentException.class) public void rejectsUnclosedParenthesis(){SmartCalculator.evaluate("(2+3");}
 @Test(expected=IllegalArgumentException.class) public void rejectsOversizedInput(){SmartCalculator.evaluate(new String(new char[201]).replace("\\0","1"));}
}
