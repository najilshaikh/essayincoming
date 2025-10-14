
import random

rock = 1
paper = 2
scissors = 3

options = {1: "Rock", 2: "Paper", 3: "Scissors"}
user_score = 0
computer_score = 0

try:
    play = input("Do you want to play rock paper scissors? Please reply with Y or N: ")
    if play.lower() == 'y':
        while play.lower() == 'y':
            for round_num in range (1,6):
                print(f"\nRound No. {round_num}")
                try:
                    round_1 = int(input("Choose: 1: Rock, 2: Paper, 3: Scissors\n"))
                    if round_1 not in [1,2,3]:
                        print("Invalid choice, you lose this round.")
                        computer_score += 1
                        continue
                except ValueError:
                    print("Invalid input, you lose this round")
                    computer_score += 1
                    continue
                computer_choice = random.randint(1,3)
                
                print(f"You chose: {options[round_1]}")
                print(f"Computer chose: {options[computer_choice]}")
                
                if round_1 == computer_choice:
                    print("It's a tie.")
                elif (round_1 == rock and computer_choice == scissors) or \
                     (round_1 == scissors and computer_choice == paper) or \
                     (round_1 == paper and computer_choice == rock):
                     print("You won this round!")
                     user_score += 1
                else:
                    print("I won this round!")
                    computer_score += 1
            print(f"\n---Game Over---")
            print(f"Your score is {user_score}.")
            print(f"My score is {computer_score}.")
            
            if user_score > computer_score:
                print("you win.")
            elif user_score < computer_score:
                print("I WON!!!!!")
            else: print ("It was a tie.")
        
    else: print("Game cancelled.")
    
except Exception as e:
    print("What kind of answer is this?", str(e)) 