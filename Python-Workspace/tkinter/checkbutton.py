from tkinter import *

def display():
    if (x.get()==1):
        print("You finally agree!")
    else: print("You don't agree.")
window = Tk()
x = IntVar()
checkbutton = Checkbutton(window,
                          text = "I agree to something",
                          variable=x,   
                          onvalue=1,
                          offvalue=0,
                          command=display,
                          font=("Arial",20,"bold"))
checkbutton.pack()

window.mainloop()
