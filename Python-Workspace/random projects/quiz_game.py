def run_quiz():
    quiz = {
        "What is the capital of Pakistan?":"c",
        "What is the colour of Roses?": "a",
        "Where is the Mount Everest located?": "b",
        "Who is the CEO of Tesla?": "b",
        "When was NASA formed?": "a"
    }

    options = {
        "What is the capital of Pakistan?" : ["a. Karachi", "b. Lahore", "c. Islamabad", "d. Peshawar"],
        "What is the colour of Roses?" : ["a. Red", "b. Blue", "c. Yellow", "d. White"],
        "Where is the Mount Everest located?" : ["a. Pakistan", "b. Nepal", "c. Japan", "d. Bengladesh"],
        "Who is the CEO of Tesla?" : ["a. Warren Buffet", "b. Elon Musk", "c. Lebron James", "d. Bill Gates"],
        "When was NASA formed?" : ["a. 1958", "b. 1971", "c. 1948", "d. 1889"]
    }

    score = 0
    
    for question in quiz:
        print("-" * 40)
        print("\n" + question)
        for option in options[question]:
            print(option)
        
        answer = input("Enter your answer (a/b/c/d): ").lower()
        while answer not in ['a', 'b', 'c', 'd']:
            answer = input("Invalid. Please enter a valid option (a/b/c/d): ").lower()

        if answer == quiz[question]:
            print("\n\nThat's correct!")
            score += 1
        else:
            print(f"\n\nThat's wrong! The correct answer is {quiz[question]}")
    
    wantresult = input("Wanna know your result? (Y/N)\n")
    if wantresult.upper() == "Y":
        match score:
            case 5:
                print("\nWOW YOU GOT A FULL SCORE!")
            case 4:
                print(f"\nYou're good! You got {score} out of {len(quiz)}")
            case 3:
                print(f"\nYou're just pass... {score} out of {len(quiz)}.")
            case 2:
                print(f"\nYOU FAILED. Bro only got {score} out of {len(quiz)} correct.")
            case 1:
                print(f"\nYOU ONLY GOT {score} OUT OF {len(quiz)} CORRECT!!! Do you want to talk to someone?!")
            case 0:
                print(f"\nFORGET YOUR RESULT YOU AIN'T GOT NOTHING")
    else:
        print("I'll take that as a no...")

play = input("Do you wanna play a quick game? (Y/N)\n\n")
if play.upper() == "Y":
    print("\nWelcome to the quiz!"+"\n")
    run_quiz()
else:
        print("I'll take that as a no...")
