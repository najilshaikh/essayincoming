print("A tuple is a type of variable or data that cannot be changed.")


tuple1 = ("Najil") #WRONG
print(f"For {tuple1}", type(tuple1)) 

tuple1 = ("Najil",) #CORRECT
print(f"For {tuple1}", type(tuple1)) 

tuple1 = ("Najil",19,"Pakistani")
print(f"For {tuple1}", type(tuple1))

'''
Could also use
mytuple = tuple(["Najil",19,"Pakistani])    
'''


print(f"As you can see \"Najil\" ia not recognised as a tuple, hence during assignment, it should have atleast a comma to be able to be a tuple.")

item = tuple1[0]
print(item)

if "Max" in tuple1:
    print("yes")

tuple2 = ('a','p','p','l','e')
print(tuple2.count('p'))

