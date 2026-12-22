import sys
sys.path.insert(0, r'C:\Users\Roja\Documents\Default Project')
import campuskit.db as db

# Initialize database
db.init_db()
print("Database initialized")

# Test login with various users
test_users = [
    ("student01", "hashed_pw"),
    ("student02", "hashed_pw"),
    ("prof.prasad", "hashed_pw"),
    ("admin", "hashed_pw"),
    ("invalid_user", "password"),
]

for username, password in test_users:
    result = db.login(username, password)
    print(f"{username:20s} -> {result}")

# Also list all users to verify
print("\nAll users in database:")
conn = __import__('sqlite3').connect('campuskit.db')
cur = conn.cursor()
cur.execute("SELECT username, role, department_id FROM users")
for row in cur.fetchall():
    print(f"  {row[0]:20s} | {row[1]:10s} | {row[2]}")
conn.close()
