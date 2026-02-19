import sqlite3

def check_db():
    conn = sqlite3.connect('instance/site.db')
    c = conn.cursor()
    tables = ['user', 'product', 'cart_item', 'feedback', 'order', 'order_item']
    for t in tables:
        print(f"\nTable: {t}")
        try:
            c.execute(f"PRAGMA table_info('{t}')")
            columns = c.fetchall()
            for col in columns:
                print(f"  Column: {col[1]} ({col[2]})")
        except Exception as e:
            print(f"  Error checking table {t}: {e}")
    conn.close()

if __name__ == "__main__":
    check_db()
