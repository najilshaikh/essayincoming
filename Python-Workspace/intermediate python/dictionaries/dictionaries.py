mydict = {"Name": "Max", "Age": 28, "City": "New York"}
print(mydict)

#or
mydict2 = dict(name="Max", age=29, city="New York")
print(mydict2)

value = mydict["Name"]
print(value)

#to delete items
#del mydict["Age"]
#print(mydict)

#or
#mydict.pop("Age")
#print(mydict)

#or
#mydict.popitem()#pops the last item inserted
#print(mydict)

for key,value in mydict.items():
    print(key,value)