#the height requirement for the cyclone
height_requirement = 137
#the credits required to ride the cyclone
credits_required = 10
print("Welcome to the Cyclone ride!")
try:
    user_height = int(input("Please enter your height in cm: "))
    user_credits = int(input("Please enter the number of credits you have: "))
    if user_height >= height_requirement and user_credits >= credits_required:
        print("You are allowed to ride the Cyclone!")
    elif user_height < height_requirement and user_credits >= credits_required:
        print("You do not meet the height requirement, but you have enough credits to ride.")
    elif user_height >= height_requirement and user_credits < credits_required:
        print("You meet the height requirement, but you do not have enough credits to ride.")
    else:
        print("You do not meet the height requirement and you do not have enough credits to ride.")
except ValueError:
    print("Invalid input. Please enter numeric values for height and credits.")