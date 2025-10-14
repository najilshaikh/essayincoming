
def magic_8_ball():
    print("Welcome to the Magic 8 Ball!")
    print("Ask a yes or no question and press Enter to receive your answer.")
    import random
    
    while True:
        input("Your question: ")
        num = random.randint(1, 9)
        if num == 1:
            print("Yes, definitely.")
        elif num == 2:
            print("Ask again later.")
        elif num == 3:
            print("Don't count on it.")
        elif num == 4:
            print("My sources say no.")
        elif num == 5:
            print("Outlook not so good.")
        elif num == 6:
            print("Yes, in due time.")
        elif num == 7:
            print("Very doubtful.")
        elif num == 8:
            print("Absolutely!")
        else:
            print("It is certain.")

        if input("Do you want to ask another question? (yes/no): ").lower() != 'yes':
            break
    
    print("Thank you for using the Magic 8 Ball. Goodbye!")
magic_8_ball()
