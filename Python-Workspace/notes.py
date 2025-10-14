from datetime import datetime

def view_notes():
    try:
        with open("notes.txt","r") as f:
            lines = f.readlines()
        if not lines:
            print("No notes yet.")
        for i,line in enumerate(lines, start=1):
            print(f"{i}:{line.strip()}")
        return lines
    except FileNotFoundError:
        print("No notes file found.")
        return[]

def write_note():
    if_write = "Y"
    with open("notes.txt", "a") as f:

        while if_write.upper()=="Y":
        
            content = input(f"{datetime.now()}:")
            f.write(content + "\n")
            if_write = input("Do you wish to continue? (Press Y)\n")
            if if_write.upper() != "Y":
                if_write = "N"

def edit_note():
    lines = view_notes()
    if not lines:
        return
    try:
        line_number = int(input("Which line do you want to edit?\n"))
        new_content = input("Enter new content: ")
        lines[line_number - 1] = new_content + "\n"
        with open("notes.txt","w") as f:
           f.writelines(lines)
        print("Note updated.")
    except (ValueError,IndexError):
        print("Invalid line number.")

def delete_note():
    lines = view_notes()
    if not lines:
        return
    try:
        line_number = int(input("Which line do you want to delete?\n"))
        removed = lines.pop(line_number-1)
        with open("notes.txt","w") as f:
            f.writelines(lines)
        print(f"Deleted note: {removed.strip()}")
    except (ValueError,IndexError):
        print("Invalid line number.")


while True:
    choice = input("Write, View, Edit, Delete, or Exit? (W/V/E/D/X): ").upper()
    if choice == "W":
        write_note()
    elif choice == "V":
        view_notes()
    elif choice == "E":
        edit_note()
    elif choice == "D":
        delete_note()
    elif choice == "X":
        print("Goodbye!")
        break
    else:
        print("Invalid choice. Try again.")