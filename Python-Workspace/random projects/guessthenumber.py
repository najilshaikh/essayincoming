import random
guesses = 5
start = input("Welcome to Guess The Number! Do you want to start? (Y/N)\n")
#try:
if start.lower() == "y":
    number = random.randint(1,100)
    guess = input("You only get 5 guesses on this, okay?\nGuess the number between 1 and 100.\n")
    while guesses > 1 and guess != number:
        if guess != number:
            guesses -= 1
            input(f"Try again, you have {guesses} guesses left.\n")
        else:
            print("That is correct!")
#except:
#    print("Value Error, try again.")