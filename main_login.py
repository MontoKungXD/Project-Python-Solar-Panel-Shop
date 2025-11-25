import tkinter as tk
from tkinter import messagebox
import sqlite3
import subprocess # ใช้เปิดไฟล์อื่นเป็นหน้าต่างใหม่
import os # ใช้ตรวจสอบไฟล์หรือ path ต่างๆ

# ตั้งค่ารหัสผ่านเฉพาะผู้ดูแลระบบร้านค้า
ADMIN_PASSWORD = "admin1234"
DB_PATH = "store.db"  # ใช้ฐานเดียวกับระบบร้านค้า

conn = sqlite3.connect(DB_PATH) # เชื่อมต่อฐานข้อมูล
cursor = conn.cursor() # สร้างตัว cursor สำหรับรันคำสั่ง SQL
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    phone TEXT,
    is_admin INTEGER DEFAULT 0
)
""")
conn.commit() # บันทึกลงฐานข้อมูล
conn.close() # ปิดการเชื่อมต่อ
# ฟังก์ชันเปิดหน้าสมัครสมาชิก
def open_register():
    register_window = tk.Toplevel(root)  # เปิดหน้าต่างใหม่แยกจาก root
    register_window.title("สมัครสมาชิก") 
    register_window.state("zoomed") # ทำให้หน้าต่างเต็มจอ

    frame = tk.Frame(register_window, padx=20, pady=20)
    frame.pack(expand=True)

    tk.Label(frame, text="สมัครสมาชิก", font=("Arial", 24, "bold")).pack(pady=20)

    tk.Label(frame, text="ชื่อผู้ใช้งาน:", font=("Arial", 14)).pack()
    entry_username = tk.Entry(frame, font=("Arial", 14))
    entry_username.pack(pady=5)

    tk.Label(frame, text="รหัสผ่าน:", font=("Arial", 14)).pack()
    entry_password = tk.Entry(frame, show="*", font=("Arial", 14))
    entry_password.pack(pady=5)

    tk.Label(frame, text="ยืนยันรหัสผ่าน:", font=("Arial", 14)).pack()
    entry_confirm = tk.Entry(frame, show="*", font=("Arial", 14))
    entry_confirm.pack(pady=5)

    tk.Label(frame, text="เบอร์โทรศัพท์:", font=("Arial", 14)).pack()
    entry_phone = tk.Entry(frame, font=("Arial", 14))
    entry_phone.pack(pady=5)

    tk.Label(frame, text="(ถ้าเป็นผู้ดูแลระบบ กรุณากรอกรหัสผ่านเฉพาะผู้ดูแล)", font=("Arial", 12, "italic")).pack(pady=10)
    tk.Label(frame, text="รหัสผ่านผู้ดูแล (ถ้ามี):", font=("Arial", 14)).pack()
    entry_admin_code = tk.Entry(frame, show="*", font=("Arial", 14))
    entry_admin_code.pack(pady=5)
    # ฟังก์ชันใช้บันทึกข้อมูลผู้ใช้ใหม่
    def register_user():
        # เก็บค่าจากช่องกรอก
        username = entry_username.get().strip()
        password = entry_password.get().strip()
        confirm = entry_confirm.get().strip()
        phone = entry_phone.get().strip()
        admin_code = entry_admin_code.get().strip()
        # ตรวจสอบว่ากรอกครบไหม
        if not username or not password or not confirm:
            messagebox.showwarning("แจ้งเตือน", "กรุณากรอกข้อมูลให้ครบถ้วน")
            return
        # ตรวจสอบรหัสผ่านตรงกันหรือไม่
        if password != confirm:
            messagebox.showerror("ผิดพลาด", "รหัสผ่านไม่ตรงกัน")
            return

        is_admin = 1 if admin_code == ADMIN_PASSWORD else 0

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password, phone, is_admin) VALUES (?, ?, ?, ?)",
                (username, password, phone, is_admin)
            )
            conn.commit()
            if is_admin:
                messagebox.showinfo("สำเร็จ", "สมัครสมาชิกผู้ดูแลระบบเรียบร้อยแล้ว!")
            else:
                messagebox.showinfo("สำเร็จ", "สมัครสมาชิกเรียบร้อยแล้ว!")
            register_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("ผิดพลาด", "ชื่อผู้ใช้นี้มีอยู่แล้ว")
        finally:
            conn.close()

    tk.Button(frame, text="ยืนยันสมัครสมาชิก", command=register_user,
              bg="#4CAF50", fg="white", font=("Arial", 14), width=20).pack(pady=25)
# ฟังก์ชันตรวจสอบการเข้าสู่ระบบ
def login_user():
    import sys
    import subprocess
    import time

    username = entry_username.get().strip()
    password = entry_password.get().strip()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE TRIM(username)=? AND TRIM(password)=?", (username, password))
    result = cursor.fetchone() # ดึงผลลัพธ์ 1 แถว
    conn.close()

    if result:
        is_admin = result[5]
        role = "admin" if is_admin else "user"  # adminเปิดหน้าผู้ดูแล, userเปิดหน้าร้านค้า

        messagebox.showinfo("เข้าสู่ระบบสำเร็จ", f"ยินดีต้อนรับ {username}")

        #เรียก subprocess ด้วย interpreter ปัจจุบัน
        try:
            process = subprocess.Popen([sys.executable, "main_app.py", role, username])
            time.sleep(0.5)  # ให้เวลา GUI ตัวใหม่เริ่มรัน
        except Exception as e:
            messagebox.showerror("เกิดข้อผิดพลาด", f"ไม่สามารถเปิดไฟล์ main_app.py ได้:\n{e}")
            return

        #ปิดหน้าต่างหลักหลัง subprocess ทำงานแล้ว
        root.destroy()
    else:
        messagebox.showerror("ผิดพลาด", "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")
# ส่วน GUI หลัก
root = tk.Tk()
root.title("เข้าสู่ระบบร้านโซลาร์เซลล์")
root.state("zoomed")

frame = tk.Frame(root, padx=20, pady=20)
frame.pack(expand=True)

tk.Label(frame, text="ระบบเข้าสู่ร้านโซลาร์เซลล์", font=("Arial", 28, "bold")).pack(pady=30)

tk.Label(frame, text="ชื่อผู้ใช้งาน:", font=("Arial", 16)).pack()
entry_username = tk.Entry(frame, font=("Arial", 16))
entry_username.pack(pady=10)

tk.Label(frame, text="รหัสผ่าน:", font=("Arial", 16)).pack()
entry_password = tk.Entry(frame, show="*", font=("Arial", 16))
entry_password.pack(pady=10)

tk.Button(frame, text="เข้าสู่ระบบ", command=login_user,
          bg="#2196F3", fg="white", font=("Arial", 16), width=20).pack(pady=15)

tk.Button(frame, text="สมัครสมาชิก", command=open_register,
          bg="#4CAF50", fg="white", font=("Arial", 16), width=20).pack(pady=10)

root.mainloop() # เริ่มลูป GUI