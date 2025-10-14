from QuestionsClass import Question

question_prompts = [
    "What colour are roses?\n (a) Green\n (b) Red\n (c) White\n\n",
    "Where is Paris?\n (a) France\n (b) Australia\n (c) India\n\n",
    "What coding language is this?\n (a) C++\n (b) JavaScript\n (c) Python\n\n"
]

questions = [
    Question(question_prompts[0], "b"),
    Question(question_prompts[1], "a"),
    Question(question_prompts[2], "c")
]

def run_test(questions):
    score = 0
    for question in questions:
        answer = input(question.prompt)
        if answer == question.answer:
            score += 1
    print("you got " + str(score) + "/" + str(len(questions)) + "correct")

run_test(questions)
