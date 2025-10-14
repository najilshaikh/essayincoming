tasks = []
choice = input("Do you want to read, append or write a file?\nType r, a or w.\n")

if choice == "a":
    task = input("Write it down here!\n")
    tasks.append(task)
    with open("todolist/tasks.txt", "a") as f:
        for task in tasks:
            f.write(task + "\n")
elif choice == "w":
    alert = input("Proceeding will erase all data and override. Continue? (yes/no): ").lower()
    if alert == "yes":
        task = input("Write it down here!\n")
        tasks.append(task)
        with open("todolist/tasks.txt", "w") as f:
            for task in tasks:
                f.write(task + "\n")
elif choice == "r":
    with open("todolist/tasks.txt", "r") as f:
        if f.readable():
            print(f.read())
        else:
            print("File not readable")
else:
    print("Invalid choice. Please type r, a, or w.")