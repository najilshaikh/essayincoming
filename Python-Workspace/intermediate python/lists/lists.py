mylist = ["Banana","Mango", "Apples", "Cherry", "Grapes"]
mylist.append("Lemon")
mylist.insert(0,"Pineapple") #inserts at a specific location 
print(mylist)

#pop(),remove(),clear(),reverse(),sort() etc are also a part of this
#sorted(mylist) created a new list that is now sorted without disturbing the previous one.

newlist = mylist[::1]
print(newlist)
#this means that the list is gonna run from the first position to the last position by every first step.

newlist = mylist[::2]
print(newlist)
#this means that the list is gonna run from the first position to the last position by every second step.

newlist = mylist[::-1]
print(newlist)

print("below are copied lists.")

list_org = ["banana","apple","orange","cherry","lemon"]
list_cpy = list_org[:] #or
list_cpy = list_org.copy() #or
list_cpy = list(list_org) #makes a copy of a list

list_cpy.append("pineapple")
print(list_org)
print(list_cpy)

print("below is a list made from a list (squared):")

mylist = [1,2,3,4,5,6,7,8,9,0]
x = [i*i for i in mylist]

print(mylist)
print(x)