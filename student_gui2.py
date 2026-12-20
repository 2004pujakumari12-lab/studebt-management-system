import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv

# Optional libraries
try:
    import matplotlib.pyplot as plt
    CHART_AVAILABLE = True
except ImportError:
    CHART_AVAILABLE = False

try:
    from reportlab.pdfgen import canvas
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


# Database connection
conn = sqlite3.connect("students.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    roll INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    age INTEGER,
    course TEXT,
    marks REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS admin (
    username TEXT PRIMARY KEY,
    password TEXT NOT NULL
)
""")

# Default login
cursor.execute(
    "INSERT OR IGNORE INTO admin VALUES (?, ?)",
    ("admin", "admin123")
)
conn.commit()


root = tk.Tk()
root.title("Student Management System")
root.geometry("950x650")
root.configure(bg="#eef2f3")


def calculate_grade(marks):
    if marks >= 90:
        return "A+"
    elif marks >= 80:
        return "A"
    elif marks >= 70:
        return "B"
    elif marks >= 60:
        return "C"
    elif marks >= 40:
        return "D"
    return "Fail"


# ---------------- LOGIN ----------------

login_frame = tk.Frame(root, bg="#eef2f3")
login_frame.pack(pady=100)

tk.Label(
    login_frame,
    text="STUDENT MANAGEMENT SYSTEM",
    font=("Arial", 22, "bold"),
    bg="#eef2f3"
).pack(pady=15)

tk.Label(login_frame, text="Username", bg="#eef2f3").pack()
username_entry = tk.Entry(login_frame, width=30)
username_entry.pack(pady=5)

tk.Label(login_frame, text="Password", bg="#eef2f3").pack()
password_entry = tk.Entry(login_frame, width=30, show="*")
password_entry.pack(pady=5)


def register():
    username = username_entry.get().strip()
    password = password_entry.get().strip()

    if not username or not password:
        messagebox.showerror("Error", "Enter username and password")
        return

    try:
        cursor.execute(
            "INSERT INTO admin VALUES (?, ?)",
            (username, password)
        )
        conn.commit()
        messagebox.showinfo("Success", "Registration successful")
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "Username already exists")


def login():
    username = username_entry.get().strip()
    password = password_entry.get().strip()

    cursor.execute(
        "SELECT * FROM admin WHERE username=? AND password=?",
        (username, password)
    )

    if cursor.fetchone():
        login_frame.pack_forget()
        show_dashboard()
    else:
        messagebox.showerror("Error", "Invalid username or password")


tk.Button(
    login_frame, text="Login", width=20,
    command=login, bg="#2196F3", fg="white"
).pack(pady=8)

tk.Button(
    login_frame, text="Register", width=20,
    command=register, bg="#4CAF50", fg="white"
).pack()


# ---------------- DASHBOARD ----------------

def show_dashboard():

    dashboard = tk.Frame(root, bg="#eef2f3")
    dashboard.pack(fill="both", expand=True)

    tk.Label(
        dashboard,
        text="STUDENT MANAGEMENT DASHBOARD",
        font=("Arial", 20, "bold"),
        bg="#eef2f3"
    ).pack(pady=10)

    # Input fields
    form = tk.Frame(dashboard, bg="#eef2f3")
    form.pack(pady=5)

    labels = ["Roll No", "Name", "Age", "Course", "Marks"]
    entries = []

    for i, label in enumerate(labels):
        tk.Label(
            form, text=label, bg="#eef2f3"
        ).grid(row=i, column=0, padx=10, pady=5, sticky="w")

        entry = tk.Entry(form, width=25)
        entry.grid(row=i, column=1, padx=10, pady=5)
        entries.append(entry)

    roll_entry, name_entry, age_entry, course_entry, marks_entry = entries

    # Statistics
    stats_label = tk.Label(
        dashboard,
        text="Total: 0 | Average: 0 | Highest: 0",
        font=("Arial", 11, "bold"),
        bg="#eef2f3"
    )
    stats_label.pack(pady=5)

    # Table
    table_frame = tk.Frame(dashboard)
    table_frame.pack(fill="both", expand=True, padx=15, pady=10)

    columns = ("Roll", "Name", "Age", "Course", "Marks", "Grade")

    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=10
    )

    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=120, anchor="center")

    table.pack(side="left", fill="both", expand=True)

    scrollbar = ttk.Scrollbar(
        table_frame, orient="vertical", command=table.yview
    )
    scrollbar.pack(side="right", fill="y")
    table.configure(yscrollcommand=scrollbar.set)

    def clear_fields():
        for entry in entries:
            entry.delete(0, tk.END)

    def refresh_table():
        for item in table.get_children():
            table.delete(item)

        cursor.execute("SELECT * FROM students ORDER BY roll")
        records = cursor.fetchall()

        for row in records:
            grade = calculate_grade(row[4])
            table.insert("", tk.END, values=(*row, grade))

        total = len(records)

        if total:
            average = sum(row[4] for row in records) / total
            highest = max(row[4] for row in records)
        else:
            average = 0
            highest = 0

        stats_label.config(
            text=f"Total: {total} | Average: {average:.2f} | Highest: {highest}"
        )

    def get_input():
        try:
            roll = int(roll_entry.get())
            name = name_entry.get().strip()
            age = int(age_entry.get())
            course = course_entry.get().strip()
            marks = float(marks_entry.get())

            if not name or not course:
                raise ValueError

            if age <= 0 or not 0 <= marks <= 100:
                raise ValueError

            return roll, name, age, course, marks

        except ValueError:
            messagebox.showerror(
                "Error",
                "Enter valid details. Marks must be between 0 and 100."
            )
            return None

    def add_student():
        data = get_input()
        if data is None:
            return

        try:
            cursor.execute(
                "INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                data
            )
            conn.commit()
            refresh_table()
            clear_fields()
            messagebox.showinfo("Success", "Student added successfully")

        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Roll number already exists")

    def search_student():
        roll = roll_entry.get().strip()

        if not roll.isdigit():
            messagebox.showerror("Error", "Enter a valid Roll Number")
            return

        cursor.execute(
            "SELECT * FROM students WHERE roll=?",
            (int(roll),)
        )
        row = cursor.fetchone()

        if row:
            clear_fields()
            for entry, value in zip(entries, row):
                entry.insert(0, str(value))
            messagebox.showinfo("Found", "Student found")
        else:
            messagebox.showinfo("Not Found", "Student not found")

    def update_student():
        data = get_input()
        if data is None:
            return

        try:
            cursor.execute("""
                UPDATE students
                SET name=?, age=?, course=?, marks=?
                WHERE roll=?
            """, (data[1], data[2], data[3], data[4], data[0]))

            if cursor.rowcount == 0:
                messagebox.showerror("Error", "Student not found")
                return

            conn.commit()
            refresh_table()
            clear_fields()
            messagebox.showinfo("Success", "Student updated")

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", str(error))

    def delete_student():
        roll = roll_entry.get().strip()

        if not roll.isdigit():
            messagebox.showerror("Error", "Enter valid Roll Number")
            return

        if not messagebox.askyesno("Confirm", "Delete this student?"):
            return

        cursor.execute(
            "DELETE FROM students WHERE roll=?",
            (int(roll),)
        )
        conn.commit()

        if cursor.rowcount:
            messagebox.showinfo("Success", "Student deleted")
        else:
            messagebox.showinfo("Not Found", "Student not found")

        refresh_table()
        clear_fields()

    def select_student(event):
        selected = table.selection()

        if selected:
            values = table.item(selected[0], "values")
            clear_fields()

            for entry, value in zip(entries, values[:5]):
                entry.insert(0, str(value))

    table.bind("<<TreeviewSelect>>", select_student)

    def export_csv():
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )

        if not path:
            return

        cursor.execute("SELECT * FROM students ORDER BY roll")
        records = cursor.fetchall()

        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                ["Roll", "Name", "Age", "Course", "Marks", "Grade"]
            )

            for row in records:
                writer.writerow((*row, calculate_grade(row[4])))

        messagebox.showinfo("Success", "CSV exported successfully")

    def export_pdf():
        if not PDF_AVAILABLE:
            messagebox.showerror(
                "Error", "Install reportlab: python -m pip install reportlab"
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )

        if not path:
            return

        pdf = canvas.Canvas(path)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 800, "Student Management Report")

        pdf.setFont("Helvetica", 10)
        y = 760

        cursor.execute("SELECT * FROM students ORDER BY roll")

        for row in cursor.fetchall():
            line = (
                f"Roll: {row[0]} | Name: {row[1]} | Age: {row[2]} | "
                f"Course: {row[3]} | Marks: {row[4]} | "
                f"Grade: {calculate_grade(row[4])}"
            )

            pdf.drawString(40, y, line)
            y -= 25

            if y < 50:
                pdf.showPage()
                pdf.setFont("Helvetica", 10)
                y = 800

        pdf.save()
        messagebox.showinfo("Success", "PDF exported successfully")

    def show_chart():
        if not CHART_AVAILABLE:
            messagebox.showerror(
                "Error", "Install matplotlib: python -m pip install matplotlib"
            )
            return

        cursor.execute("SELECT name, marks FROM students")
        records = cursor.fetchall()

        if not records:
            messagebox.showinfo("Info", "No student records available")
            return

        names = [row[0] for row in records]
        marks = [row[1] for row in records]

        plt.figure(figsize=(8, 5))
        plt.bar(names, marks)
        plt.xlabel("Student Name")
        plt.ylabel("Marks")
        plt.title("Student Marks Chart")
        plt.ylim(0, 100)
        plt.tight_layout()
        plt.show()

    def logout():
        dashboard.destroy()
        login_frame.pack(pady=100)

    # Buttons
    button_frame = tk.Frame(dashboard, bg="#eef2f3")
    button_frame.pack(pady=10)

    buttons = [
        ("Add Student", add_student),
        ("Search", search_student),
        ("Update", update_student),
        ("Delete", delete_student),
        ("Clear", clear_fields),
        ("Show All", refresh_table),
        ("Export CSV", export_csv),
        ("Export PDF", export_pdf),
        ("Chart", show_chart),
        ("Logout", logout)
    ]

    for i, (label, command) in enumerate(buttons):
        tk.Button(
            button_frame,
            text=label,
            command=command,
            width=13,
            bg="#2196F3",
            fg="white"
        ).grid(row=i // 5, column=i % 5, padx=4, pady=5)

    refresh_table()


# Close application safely
def close_app():
    conn.close()
    root.destroy()


root.protocol("WM_DELETE_WINDOW", close_app)
root.mainloop()