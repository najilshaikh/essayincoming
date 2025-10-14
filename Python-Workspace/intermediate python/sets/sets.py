myset = set("Hello, my name is Najil")
print(myset)

#####

odds = {1,3,5,7,9}
evens = {0,2,4,6,8}#
primes= {2,3,5,7}

u = odds.union(primes)
print(u)

u = odds.intersection(primes)
print(u)

#####

setA = {1,2,3,4,5,6,7,8,9}
setB = {1,2,3,10,11,12}

diff = setA.difference(setB)
print("A result of set A being different", diff)

diff = setB.symmetric_difference(setA)
print("Result of symmetric difference", diff)

setA = {1,2,3,4,5,6,7,8,9}
setB = {1,2,3,10,11,12}

setA.update(setB) #updates set with contents of new set without duplicating
print(setA)

setA = {1,2,3,4,5,6,7,8,9}
setB = {1,2,3,10,11,12}

setA.intersection_update(setB)
print(setA)

setA = {1,2,3,4,5,6,7,8,9}
setB = {1,2,3,10,11,12}

setA.difference_update(setB)
print(setA)

setA = {1,2,3,4,5,6,7,8,9}
setB = {1,2,3,10,11,12}

setA.symmetric_difference_update(setB)
print(setA)

#####

setA = {1,2,3,4,5,6,7,8}
setB = {1,2,3}

print(setB.issubset(setA))
print(setA.issuperset(setB))
print(setA.isdisjoint(setB))

#####

setA = (1,2,3,4,5,6)

setB = set(setA)

setB.add(7)
print(setB)
print(setA)

#####

a = frozenset([1,2,3,4])
a.remove(1)
print(a)