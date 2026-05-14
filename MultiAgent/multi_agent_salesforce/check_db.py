import sqlite3

conn = sqlite3.connect('data/chat_history.db')
cursor = conn.cursor()

# Get table schema
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='messages'")
schema = cursor.fetchone()
print("Messages table schema:")
print(schema[0] if schema else "Table not found")

# Get recent messages
cursor.execute('SELECT * FROM messages LIMIT 10')
rows = cursor.fetchall()

print("\nRecent messages:")
for i, row in enumerate(rows, 1):
    print(f"{i}. {row}")

conn.close()
