try:
    Num1 = float(input("First Number: "))
    op = input("Operator: ")
    Num2 = float(input("Second Number: "))
    if str(op) == '+' :
        Result = Num1 + Num2
    elif str(op) == '-' :
        Result = Num1 - Num2
    elif str(op) == '*' :
        Result = Num1 * Num2
    elif str(op) == '/' :
        Result = Num1 / Num2
    elif str(op) == '%' :
        Result = Num1 % Num2
    print(Result)
except:
    print("Bro what operator did you choose:(")
