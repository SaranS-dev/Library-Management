import mysql.connector
import pandas as pd
import numpy as np
import os
import requests   # ✅ Added for Google Books API

# --- Connect to MySQL ---
def connect_db():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",  
        database="lib"
    )
    return conn

def view_books_list(conn):
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()

    if not books:
        print("No books found in the library.")
        return

    df = pd.DataFrame(books)
    df['category'] = np.array(df['category'])
    df = df.sort_values(by='category')

    file_path = "books_list_sorted.csv"
    df.to_csv(file_path, index=False)
    print(f"\n✅ Books list exported and opened from '{file_path}'.")

    try:
        os.startfile(file_path)
    except Exception:
        print("Please open the CSV file manually from the project folder.")

# --- Create tables if not exists ---
def create_table(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE,
            email VARCHAR(100) UNIQUE,
            password VARCHAR(100),
            role ENUM('admin', 'user')
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS borrowed_books (
            book_id INT,
            title VARCHAR(100),
            author VARCHAR(100),
            isbn VARCHAR(50),
            category VARCHAR(50),
            username VARCHAR(50),
            email VARCHAR(100),
            user_id INT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(100),
            author VARCHAR(100),
            isbn VARCHAR(50),
            category VARCHAR(50),
            quantity INT
        )
    """)
    conn.commit()

# --- Signup ---
def signup(conn):
    cursor = conn.cursor(buffered=True)
    while True:
        role = input("Signup as (admin/user): ").strip().lower()
        if role not in ['admin', 'user']:
            print("Invalid choice! Please enter 'admin' or 'user'.")
            continue
        break

    while True:
        username = input("Enter username: ").strip()
        email = input("Enter email: ").strip()
        cursor.execute("SELECT * FROM users WHERE username=%s OR email=%s", (username, email))
        if cursor.fetchone():
            print("⚠ Username or Email already exists. Try again.\n")
            continue
        break

    password = input("Enter password: ").strip()
    cursor.execute(
        "INSERT INTO users (username, email, password, role) VALUES (%s, %s, %s, %s)",
        (username, email, password, role)
    )
    conn.commit()
    print(f"✅ Signup successful! Welcome, {username} ({role}).")

# --- Login ---
def login(conn):
    cursor = conn.cursor(buffered=True)
    email = input("Enter your email: ").strip()
    password = input("Enter your password: ").strip()

    cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cursor.fetchone()

    if user:
        print(f"\n✅ Login successful! Welcome back, {user[1]} ({user[4]}).")
        if user[4] == 'admin':
            admin_menu(conn)
        else:
            user_menu(conn, user)
    else:
        print("❌ Invalid email or password.")

# --- Main Menu ---
def main():
    conn = connect_db()
    create_table(conn)

    while True:
        print("\n--- Library Management System ---")
        print("1. Signup")
        print("2. Login")
        print("3. Exit")

        choice = input("Enter your choice (1/2/3): ").strip()
        if choice == '1':
            signup(conn)
        elif choice == '2':
            login(conn)
        elif choice == '3':
            print("👋 Goodbye!")
            break
        else:
            print("⚠ Invalid choice!")

    conn.close()

# ---------------------------
# ADMIN MENU
# ---------------------------
def admin_menu(conn):
    while True:
        print("\n--- Admin Menu ---")
        print("1. Add New Book")
        print("2. Update Book Quantity")
        print("3. Delete Book")
        print("4. View All Users")
        print("5. Delete User")
        print("6. View Borrowed Books")
        print("7. Export Borrowed Books Report")
        print("8. View Library Statistics (NumPy)")
        print("9. View All Books (Sorted by Category)")
        print("10. View AI Book Summary")   # ✅ Added option
        print("11. Logout")

        choice = input("Enter your choice (1-11): ").strip()
        if choice == '1':
            add_book(conn)
        elif choice == '2':
            update_quantity(conn)
        elif choice == '3':
            delete_book(conn)
        elif choice == '4':
            view_users(conn)
        elif choice == '5':
            delete_user(conn)
        elif choice == '6':
            view_borrowed_books(conn)
        elif choice == '7':
            export_borrowed_books_report(conn)
        elif choice == '8':
            view_library_statistics(conn)
        elif choice == '9':
            export_sorted_books(conn)
        elif choice == '10':  # ✅ New AI summary
            book_title = input("Enter the book title: ").strip()
            ai_summary(book_title)
        elif choice == '11':
            print("Logging out...\n")
            break
        else:
            print("⚠ Invalid choice!")

# ---------------------------
# USER MENU
# ---------------------------
def user_menu(conn, user):
    while True:
        print("\n--- User Menu ---")
        print("1. Borrow a Book")
        print("2. Return a Book")
        print("3. View Books List")
        print("4. View AI Book Summary")   # ✅ Added option
        print("5. Logout")

        choice = input("Enter your choice (1-5): ").strip()
        if choice == '1':
            borrow_book(conn, user)
        elif choice == '2':
            return_book(conn, user)
        elif choice == '3':
            view_books_list(conn)
        elif choice == '4':  # ✅ New AI summary
            book_title = input("Enter the book title: ").strip()
            ai_summary(book_title)
        elif choice == '5':
            print("Logging out...\n")
            break
        else:
            print("⚠ Invalid choice!")

# ---------------------------
# BORROW / RETURN FUNCTIONS
# ---------------------------
def borrow_book(conn, user):
    cursor = conn.cursor(buffered=True)
    while True:
        book_name = input("Enter the book name to borrow: ").strip()
        cursor.execute("SELECT * FROM books WHERE title=%s", (book_name,))
        book = cursor.fetchone()

        if not book:
            print("⚠ Book not found. Try again.")
            continue
        if book[5] <= 0:
            print("⚠ Book unavailable.")
            return

        cursor.execute("UPDATE books SET quantity=%s WHERE id=%s", (book[5]-1, book[0]))
        cursor.execute("""
            INSERT INTO borrowed_books (book_id, title, author, isbn, category, username, email, user_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (book[0], book[1], book[2], book[3], book[4], user[1], user[2], user[0]))
        conn.commit()
        print(f"✅ Book '{book_name}' borrowed successfully!\n")
        break

def return_book(conn, user):
    cursor = conn.cursor(buffered=True)
    while True:
        book_name = input("Enter the book name to return: ").strip()
        cursor.execute("SELECT * FROM borrowed_books WHERE title=%s AND user_id=%s", (book_name, user[0]))
        borrowed = cursor.fetchone()

        if not borrowed:
            print("⚠ You haven't borrowed this book. Try again.\n")
            continue

        cursor.execute("UPDATE books SET quantity = quantity + 1 WHERE id = %s", (borrowed[0],))

        while True:
            days = input("Enter the number of days you had the book: ").strip()
            if not days.isdigit():
                print("⚠ Enter a valid number.")
                continue
            days = int(days)
            break

        if days <= 15:
            print("✅ Book returned successfully — no fine.")
        else:
            fine = (days - 15) * 7
            print(f"⚠ Book returned late! Fine = ₹{fine}")

        cursor.execute("DELETE FROM borrowed_books WHERE book_id=%s AND user_id=%s", (borrowed[0], user[0]))
        conn.commit()
        break

# ---------------------------
# BOOK MANAGEMENT
# ---------------------------
def add_book(conn):
    cursor = conn.cursor(buffered=True)
    while True:
        title = input("Enter title: ").strip()
        author = input("Enter author: ").strip()
        isbn = input("Enter ISBN: ").strip()
        category = input("Enter category: ").strip()
        quantity = input("Enter quantity: ").strip()

        if not quantity.isdigit():
            print("⚠ Quantity must be a number.")
            continue

        cursor.execute("SELECT * FROM books WHERE title=%s OR isbn=%s", (title, isbn))
        if cursor.fetchone():
            print("⚠ Book already exists.")
            continue

        cursor.execute(
            "INSERT INTO books (title, author, isbn, category, quantity) VALUES (%s,%s,%s,%s,%s)",
            (title, author, isbn, category, int(quantity))
        )
        conn.commit()
        print("✅ Book added successfully!")
        break

def update_quantity(conn):
    cursor = conn.cursor(buffered=True)
    while True:
        book_id = input("Enter Book ID: ").strip()
        if not book_id.isdigit():
            print("⚠ Invalid ID.")
            continue

        cursor.execute("SELECT * FROM books WHERE id=%s", (book_id,))
        if not cursor.fetchone():
            print("⚠ Book not found.")
            continue

        new_qty = input("Enter new quantity: ").strip()
        if not new_qty.isdigit():
            print("⚠ Must be a number.")
            continue

        cursor.execute("UPDATE books SET quantity=%s WHERE id=%s", (new_qty, book_id))
        conn.commit()
        print("✅ Quantity updated!")
        break

def delete_book(conn):
    cursor = conn.cursor(buffered=True)
    while True:
        book_id = input("Enter Book ID to delete: ").strip()
        if not book_id.isdigit():
            print("⚠ Invalid ID.")
            continue

        cursor.execute("SELECT * FROM books WHERE id=%s", (book_id,))
        if not cursor.fetchone():
            print("⚠ Book not found.")
            continue

        cursor.execute("DELETE FROM books WHERE id=%s", (book_id,))
        conn.commit()
        print("✅ Book deleted!")
        break

# ---------------------------
# USER MANAGEMENT
# ---------------------------
def view_users(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("SELECT id, username, email, role FROM users WHERE role='user'")
    rows = cursor.fetchall()
    if not rows:
        print("⚠ No users found.")
    else:
        print("\n--- Users ---")
        for u in rows:
            print(f"ID:{u[0]} | Name:{u[1]} | Email:{u[2]} | Role:{u[3]}")

def delete_user(conn):
    cursor = conn.cursor(buffered=True)
    while True:
        user_id = input("Enter User ID to delete: ").strip()
        if not user_id.isdigit():
            print("⚠ Invalid ID.")
            continue

        cursor.execute("SELECT * FROM users WHERE id=%s AND role='user'", (user_id,))
        if not cursor.fetchone():
            print("⚠ User not found.")
            continue

        cursor.execute("DELETE FROM borrowed_books WHERE user_id=%s", (user_id,))
        cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
        conn.commit()
        print("✅ User and all their borrowed records deleted successfully!")
        break

# ---------------------------
# VIEW / EXPORT FUNCTIONS
# ---------------------------
def view_borrowed_books(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("SELECT title, author, username, email, category FROM borrowed_books")
    data = cursor.fetchall()
    if not data:
        print("⚠ No borrowed books.")
    else:
        print("\n--- Borrowed Books ---")
        for row in data:
            print(f"Title:{row[0]} | Author:{row[1]} | User:{row[2]} | Email:{row[3]} | Category:{row[4]}")

def export_borrowed_books_report(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("SELECT title, author, username, email, category FROM borrowed_books")
    data = cursor.fetchall()
    if not data:
        print("⚠ No borrowed books to export.")
        return
    df = pd.DataFrame(data, columns=["Title","Author","Username","Email","Category"])
    path = "borrowed_books_report.csv"
    df.to_csv(path, index=False)
    print(f"✅ Borrowed books exported to '{path}'. Opening file...")
    os.startfile(path)

def view_library_statistics(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("SELECT title, quantity FROM books")
    books = cursor.fetchall()
    if not books:
        print("⚠ No books available.")
        return

    qty = np.array([b[1] for b in books])
    total, avg, maxq, minq = np.sum(qty), np.mean(qty), np.max(qty), np.min(qty)
    print("\n📊 --- Library Stats ---")
    print(f"Total Books: {total}")
    print(f"Average Stock: {avg:.2f}")
    print(f"Max Quantity: {maxq}")
    print(f"Min Quantity: {minq}")

    stats_df = pd.DataFrame({
        "Metric": ["Total Books","Average Stock","Maximum Quantity","Minimum Quantity"],
        "Value": [total, round(avg,2), maxq, minq]
    })
    path = "library_statistics.csv"
    stats_df.to_csv(path, index=False)
    print(f"✅ Statistics exported to '{path}'. Opening file...")
    os.startfile(path)

# ---------------------------
# EXPORT SORTED BOOKS
# ---------------------------
def export_sorted_books(conn):
    cursor = conn.cursor(buffered=True)
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()

    if not books:
        print("⚠ No books available in the library.")
        return

    books_list = list(books)
    n = len(books_list)
    for i in range(n):
        for j in range(0, n - i - 1):
            if books_list[j][4].lower() > books_list[j + 1][4].lower():
                books_list[j], books_list[j + 1] = books_list[j + 1], books_list[j]

    df = pd.DataFrame(books_list, columns=["ID", "Title", "Author", "ISBN", "Category", "Quantity"])
    path = "sorted_books.csv"
    df.to_csv(path, index=False)
    print(f"✅ Books sorted by category and exported to '{path}'. Opening file...")
    os.startfile(path)

# ---------------------------
# ✅ AI SUMMARY FEATURE (Google Books API)
# ---------------------------
def ai_summary(book_title):
    print(f"\n🔎 Searching for '{book_title}' on Google Books...")
    try:
        query = book_title.replace(" ", "+")
        url = f"https://www.googleapis.com/books/v1/volumes?q=intitle:{query}"
        response = requests.get(url, timeout=10)
        data = response.json()

        if "items" not in data or not data["items"]:
            print("❌ No results found for this book.")
            return

        info = data["items"][0]["volumeInfo"]
        title = info.get("title", "Unknown Title")
        authors = ", ".join(info.get("authors", ["Unknown Author"]))
        description = info.get("description", "No description available.")

        print(f"\n📘 {title} by {authors}")
        print("\n📖 Summary:\n" + description + "\n")

    except Exception as e:
        print(f"⚠ Error fetching summary: {e}")

# --- Run Program ---
if __name__ == "__main__":
    main()
#----Finish----
