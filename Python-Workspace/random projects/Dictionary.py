#the keys in a dictionary don't have to be a string, could be a number too.
monthconversions = {
    "Jan": "January",
    "Feb": "February",
    "Mar": "March",
    "Apr": "April",
    "May": "May",
    "Jun": "June",
    "Jul": "July",
    "Aug": "August",
    "Sep": "September",
    "Oct": "October",
    "Nov": "November",
    "Dec": "December",
}

#both below are same and correct
print(monthconversions["Jan"])
print(monthconversions.get("Dec"))

#what happens when an invalid key is input and what output message you can set
print(monthconversions.get("lol","Invalid key"))