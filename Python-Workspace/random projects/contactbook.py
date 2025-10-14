import os
file="contactbook.json"

def viewcontacts():
    try:
        with open(file,"r") as f:
            lines= f.readlines()
            if not lines:
                print("Nothing here")
            for i,line in enumerate(lines, start=1):
                print(f"{i},{line.strip()}")
            return lines
    except FileNotFoundError:
        print("No file found")

def newcontact():
    if_write = "Y"
    with open(file, "a") as f:
        
        while if_write.upper() == "Y":
            newnumber= input("Enter the number of your new contact:\n")
            newname= input("Enter the name of your contact:\n")
            f.write(f"{newname} | {newnumber}\n")
            if_write = input("Do you wish to continue? (Y/N)\n")
            if if_write.upper() != "Y":
                if_write = "N"
                
def editcontacts():
    if_view = input("Do you want to view the contacts first? (Y/N)\n")
    if if_view.upper()=="Y":
        lines = viewcontacts()
        if not lines:
            return
        try:
            linenumber = int(input("Which line do you wish to edit?\n"))
            newnumber= input("Enter the number of your new contact:\n")
            newname= input("Enter the number of your contact:\n")
            lines[linenumber -1] = f"{newname} | {newnumber}\n"
            with open("random projects\\contactbook.json", "w") as f:
                f.writelines(lines)
                print("Contact updated")
        except (ValueError,IndexError):
            print("Invalid line number")

def deletecontact():
    lines=viewcontacts()
    if not lines:
        return
    try:
        linenumber= int(input("Which line do you wish to delete?\n"))
        removed = lines.pop(linenumber-1)
        with open(file, "w") as f:
            f.writelines(lines)
            print(f"Deleted contact: {removed.strip()}")
    except (ValueError,IndexError):
        print("Invalid line number")

while True:
    choice = input("Write, View, Edit, Delete, or Exit? (W/V/E/D/X): ").upper()
    if choice == "W":
        newcontact()
    elif choice == "V":
        viewcontacts()
    elif choice == "E":
        editcontacts()
    elif choice == "D":
        deletecontact()
    elif choice == "X":
        print("Goodbye!")
        break
    else:
        print("Invalid choice. Try again.")