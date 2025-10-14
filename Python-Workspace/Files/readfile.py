print("Script started")
employee_file = open("Files/employee_file.txt", "r")
if employee_file.readable():
    print(employee_file.read()) 
else:
    print("file unreadable")
employee_file.close()

#"read()" reads the whole thing
#"readline()" reads one line, it reads the next one when you play it again
#"readlines()" reads every line, displays the lines as if they were in a list
