from tkinter import *

windows = Tk() #instantiate an instance of a window
#windows.geometry("1280x720")
windows.title("HELLO")

icon = PhotoImage(file="tkinter\\arrow.png")
windows.iconphoto(True,icon)
windows.config(background = "#1597e8")

photo = PhotoImage(file = "tkinter\\greenery1.png")
label = Label(windows,text = "Hello world",
              font=('Arial',40,'bold'),
              fg='Yellow',
              bg = "Black",
              relief = RAISED, #options are also sunken etc..
              bd=6, #border thickness
              padx = 20,
              pady = 10,
              image = photo,
              compound = "bottom" #could be bottom, top, right or left
              )
label.pack()
#label.place(x=0,y=0)

windows.mainloop() #place window on the screen, listen for event