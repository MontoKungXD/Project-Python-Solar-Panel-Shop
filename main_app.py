import sys # ใช้สำหรับอ่าน arguments ที่ถูกส่งมาจาก main_login.py
import subprocess # ใช้สำหรับเปิดไฟล์ .py อื่นแบบแยกหน้าต่างใหม่

if __name__ == "__main__": # ตรวจสอบว่าไฟล์นี้ถูกเรียกโดยตรง
    role = None # สร้างตัวแปรเก็บบทบาทผู้ใช้ 
    username = "Guest" # ตั้งชื่อเริ่มต้นเป็น Guest เผื่อไม่มีการส่งค่ามา

    # รับค่า argument จาก main_login.py
    if len(sys.argv) >= 2:  # ถ้ามีค่า argument อย่างน้อย 2 ตัว → index 1 = role
        role = sys.argv[1]
    if len(sys.argv) >= 3: # ถ้ามี argument 3 ตัว → index 2 = username
        username = sys.argv[2]

    # ตรวจสอบ role แล้วเปิดหน้าที่ตรงกัน
    if role == "admin":  # ถ้า role เป็น admin → เปิดหน้าจัดการร้านค้า
        subprocess.Popen([sys.executable, "shop_admin.py", username])
    else: # ถ้า role ไม่ใช่ admin เป็น user ทั่วไป → เปิดหน้าร้านค้า
        subprocess.Popen([sys.executable, "shop_user.py", username])