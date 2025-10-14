numbergrid = [
    #0,1,2
    [1,2,3],#0
    [4,5,6],#1
    [7,8,9],#2
    [0]     #3
]

print(numbergrid[0][2])

#or

for row in numbergrid:
    for col in row:
        print(col)