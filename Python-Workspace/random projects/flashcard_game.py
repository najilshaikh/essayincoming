def flashcard():
    cards = [
        {"Question": "What is the capital of Italy?", "Answer": "Rome"},
        {"Question": "When did JFK get assassinated?", "Answer": "1963"},
        {"Question": "Who was in Paris?", "Answer": "Kanye"},
        {"Question": "What is the most famous dish in Pakistan?", "Answer": "Biryani"},
        {"Question": "How many stars are there in the American flag?", "Answer": "50"},
        {"Question": "Who bombed pearl harbour?", "Answer": "Japan"},
        {"Question": "What country is Leeds from?", "Answer": "United Kingdom"},
        {"Question": "What dinousar is the most feared one?", "Answer": "T-Rex"},
    ]

    for card in cards:
        user_input = input(card["Question"] + "\n")
        if user_input == card["Answer"]:
            print("That's correct")
        elif user_input != card["Answer"]:
            print("You're so dumb... THATS INCORRECT!!!")
        else:
            print("Incorrect input")
flashcard()