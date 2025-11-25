import sqlite3

conn = sqlite3.connect("store.db") # เชื่อมต่อฐานข้อมูลชื่อ store.db
c = conn.cursor() # สร้างตัว cursor สำหรับรันคำสั่ง SQL

# ปรับตารางสินค้าให้มีคอลัมน์ stock
c.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    image TEXT,
    stock INTEGER DEFAULT 0
)
""")

# ตรวจสอบว่ามีคอลัมน์ stock แล้วหรือไม่ 
c.execute("PRAGMA table_info(products)")  # ขอข้อมูลโครงสร้างตาราง
cols = [col[1] for col in c.fetchall()] # ดึงชื่อคอลัมน์ทั้งหมดออกมา
# ถ้ายังไม่พบคอลัมน์ 'stock' ให้เพิ่มเข้าไป
if "stock" not in cols:
    c.execute("ALTER TABLE products ADD COLUMN stock INTEGER DEFAULT 0")
# เติมข้อมูลจำลอง (ถ้ายังไม่มีสินค้าเลย)
c.execute("SELECT COUNT(*) FROM products")
count = c.fetchone()[0]
if count == 0:
    demo_products = [
        ("แผงโซลาร์เซลล์ 300W", 5200.0, "แผงโซลาร์เซลล์", "แผงคุณภาพสูงสำหรับใช้งานภายในบ้าน/ธุรกิจ", None, 10),
        ("แผงโซลาร์เซลล์ 450W", 7800.0, "แผงโซลาร์เซลล์", "กำลังวัตต์สูง เหมาะกับระบบที่ต้องการพลังงานมาก", None, 8),
        ("อินเวอร์เตอร์ 3kW", 8900.0, "อุปกรณ์อื่นๆ", "อินเวอร์เตอร์แปลงไฟเสถียร ประหยัดพลังงาน", None, 5),
        ("อินเวอร์เตอร์ 5kW", 13900.0, "อุปกรณ์อื่นๆ", "รองรับโหลดสูง เหมาะสำหรับบ้านและร้านค้า", None, 3),
        ("แบตเตอรี่ลิเธียม 100Ah", 11500.0, "อุปกรณ์อื่นๆ", "แบตเตอรี่สำรองไฟอายุการใช้งานยาวนาน", None, 6),
    ]
    c.executemany(
        "INSERT INTO products (name, price, category, description, image, stock) VALUES (?, ?, ?, ?, ?, ?)",
        demo_products,
    )
    print("Seeded demo products with stock data.")
else:
    print("Products already exist — skip seeding")

conn.commit() # บันทึกการเปลี่ยนแปลงทั้งหมดลงฐานข้อมูล
conn.close() # ปิดการเชื่อมต่อกับฐานข้อมูล