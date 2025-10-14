import tkinter as tk
from tkinter import messagebox, simpledialog
from datetime import datetime

file = "random projects\\expense_tracker.txt"

def viewexpenses():
    try:
        with open(file,"r") as f:
            lines = f.readlines()
            if not lines:
                print("No expenses- found")
                return []
            for i,line in enumerate(lines,start=1):
                print(f"{i}: {line.strip()}")
        return lines
    except FileNotFoundError:
        print("File not found.")
        return []

def writexpenses():
    if_write = "Y"
    with open(file,"a") as f:

        while if_write.upper() == "Y":
            name = input(" ")
            amount = input("Amount: ")
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            line = f"{now} | {name} | {amount}\n"
            f.write(line)
            print("Expense recorded.")
            if_write = input("Do you wish to add another expense? (Y/N)\n")

def editexpenses():
    lines = viewexpenses()
    if not lines:
        return[]
    try:
        linenumber = int(input("Which line do you want to edit?"))
        if 1<= linenumber <= len(lines):
            name = input(" ")
            amount = input("Amount: ")
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            lines[linenumber-1] = f"{now} | {name} | {amount}\n"
            with open(file,"w") as f:
                f.writelines(lines)
            print("Expense updated.")
    except:
        print("invalid line number")
        return[]

def deleteexpenses():
    lines = viewexpenses()
    if not lines:
        return[]
    try:
        linenumber = int(input("Which line do you want to delete? "))
        if 1 <= linenumber <= len(lines):
            del lines[linenumber -1]
            with open(file,"w") as f:
                f.writelines(lines)
            print("Expense deleted.")
        else:
            print("Invalid line number.")
    except ValueError:
        print("Invalid input.")

while True:
    begin=input("Enter space to begin")
    if begin == " ":
        begin=input("Would you like to Read(R), Write(W), Edit(E) or Delete(D) an entry?\n")
        if begin.upper()=="W":
            writexpenses()
        elif begin.upper()=="R":
            viewexpenses()
        elif begin.upper()=="E":
            editexpenses()
        elif begin.upper()=="D":
            deleteexpenses()
        else:
            print("Invalid option")