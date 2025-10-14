word = "hello"
guess = ""
guesscount = 0
outofguesses = False
while guess != word and not(outofguesses):
    guess = input ("Enter the guess: ")
    guesscount += 1
    if guesscount >= 10:
        outofguesses = True
        print("ENOUGH! Try harder next time!")

if outofguesses == False:
    print("You got it!")
