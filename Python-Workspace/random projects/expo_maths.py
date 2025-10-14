def raise_to_power():
    result = 1
    base_num = int(input("Enter your base number: "))
    pow_num = int(input("Enter your Power number: "))
    result = base_num ** pow_num
    return result

print(raise_to_power())