from tkinter import *

clickcount = 0

def click():
    global clickcount
    clickcount += 1
    print(f"Your input has been registered. Clicks: {clickcount}")

windows = Tk()
photo = PhotoImage(file = "tkinter\\redbutton.png")
button = Button(windows,
                text = "Click here",
                command = click,
                font = ("Arial", 12, "bold"),
                fg = "#00FF00",
                activeforeground = "#00FF00",
                bg = "black",
                activebackground = "black",
                state = ACTIVE, #could DEACTIVE also
                image = photo,
                compound = "top"
                )
button.pack() 
windows.mainloop()