from app.models.database import Database

db = Database()

# 1. Simple query
print(db.fetch_one("SELECT 1 AS ok"))

# 2. Parameterized query: the value is passed separately
print(db.fetch_one("SELECT %s AS name", ("Ali",)))

# 3. Our tables exist and hold data
for table in ("users", "business_listing", "valuation", "user_sessions"):
    print(table, db.fetch_one(f"SELECT COUNT(*) AS total FROM {table}"))

# 4. Private connection: outside code cannot reach it
try:
    print(db.__connection)
except AttributeError:
    print("Cannot access __connection - it is private!")

db.close()
