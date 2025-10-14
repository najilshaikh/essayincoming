import tkinter as tk

class Calculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Calculator")
        self.root.configure(bg="black")
        
        self.current_input = ""
        self.first_number = None
        self.operation = None

        self.display = tk.Label(root, text="0", anchor="e", bg="lightgray", font=("Arial", 30), height=2, width=17)
        self.display.grid(row=0, column=0, columnspan=4, padx=10, pady=10)

        buttons = [
            ["C", "±", "%", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "-"],
            ["1", "2", "3", "+"],
            ["0", ".", "="]
        ]

        for row_idx, row in enumerate(buttons, start=1):
            for col_idx, char in enumerate(row):
                if char == "0":
                    btn = tk.Button(root, text=char, width=10, height=2, font=("Arial", 18),
                                    command=lambda ch=char: self.button_pressed(ch))
                    btn.grid(row=row_idx + 1, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)
                else:
                    btn = tk.Button(root, text=char, width=5, height=2, font=("Arial", 18),
                                    command=lambda ch=char: self.button_pressed(ch))
                    btn.grid(row=row_idx + 1, column=col_idx if char != "0" else 2, sticky="nsew", padx=5, pady=5)

    def button_pressed(self, char):
        if char.isdigit() or char == ".":
            self.handle_number(char)
        elif char in ["+", "-", "×", "÷"]:
            self.handle_operation(char)
        elif char == "=":
            self.calculate()
        elif char == "C":
            self.clear()
        elif char == "±":
            self.toggle_sign()
        elif char == "%":
            self.percentage()

    def handle_number(self, number):
        if self.current_input == "0" and number != ".":
            self.current_input = number
        else:
            self.current_input += number
        self.display.config(text=self.current_input)

    def handle_operation(self, op):
        if self.current_input:
            if self.first_number is not None and self.operation:
                self.calculate()
            self.first_number = float(self.current_input)
            self.current_input = ""
            self.operation = op

    def calculate(self):
        if self.first_number is not None and self.current_input and self.operation:
            second_number = float(self.current_input)
            try:
                if self.operation == "+":
                    result = self.first_number + second_number
                elif self.operation == "-":
                    result = self.first_number - second_number
                elif self.operation == "×":
                    result = self.first_number * second_number
                elif self.operation == "÷":
                    result = self.first_number / second_number
                self.current_input = str(result)
                self.display.config(text=self.current_input)
                self.first_number = result
                self.operation = None
            except ZeroDivisionError:
                self.display.config(text="Error")
                self.current_input = ""
                self.first_number = None
                self.operation = None

    def clear(self):
        self.current_input = ""
        self.first_number = None
        self.operation = None
        self.display.config(text="0")

    def toggle_sign(self):
        if self.current_input:
            if self.current_input.startswith("-"):
                self.current_input = self.current_input[1:]
            else:
                self.current_input = "-" + self.current_input
            self.display.config(text=self.current_input)

    def percentage(self):
        if self.current_input:
            result = float(self.current_input) / 100
            self.current_input = str(result)
            self.display.config(text=self.current_input)

# Run the app
if __name__ == "__main__":
    root = tk.Tk()
    Calculator(root)
    root.mainloop()
