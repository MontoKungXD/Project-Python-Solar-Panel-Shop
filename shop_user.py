import tkinter as tk # ใช้สร้าง GUI หลักด้วย tkinter
from tkinter import ttk, messagebox # นำเข้า widget พิเศษ และกล่องแจ้งเตือน
import sqlite3 # ใช้เชื่อมต่อและสั่งงานฐานข้อมูล SQLite
import sys, os, subprocess # ใช้จัดการไฟล์, path, และรันโปรแกรมอื่น
from datetime import datetime # ใช้สร้าง timestamp เช่น วันที่-เวลาใบเสร็จ
from PIL import Image, ImageTk # ใช้เปิด, แปลง, แสดงรูปภาพสินค้า
import math # ใช้สำหรับคำนวณต่าง ๆ 
from fpdf import FPDF # ใช้สร้างไฟล์ PDF ของใบเสร็จ

DB_PATH = "store.db" # ชื่อไฟล์ฐานข้อมูล SQLite
STORE_NAME = "SolarTech Store" # ชื่อร้านที่จะแสดงบนหน้า UI และใบเสร็จ
CATEGORIES = ["ทั้งหมด", "แผงโซลาร์เซลล์", "อุปกรณ์อื่นๆ"] # รายการหมวดหมู่สินค้า

class ShopUserApp:
    def __init__(self, username: str):
        self.username = username or "Guest" # ถ้าไม่มี username ส่งมา จะใช้ "Guest"
        self.root = tk.Tk() # สร้างหน้าต่างหลักของโปรแกรม
        self.root.title("หน้าร้านค้า - ผู้ใช้งาน")
        self.root.state("zoomed")
        # ตั้งค่า grid layout หลักของหน้าจอ
        self.root.rowconfigure(1, weight=1) # แถวที่ 1 (content) ขยายตามพื้นที่
        self.root.columnconfigure(1, weight=1) # คอลัมน์ที่ 1 (content) ขยายตามพื้นที่
        self.topbar = tk.Frame(self.root, padx=12, pady=8)
        self.topbar.grid(row=0, column=0, columnspan=2, sticky="nsew") # วางบนสุดเต็มแถว
        self._build_topbar() # เรียกฟังก์ชันสร้าง UI ส่วนบน
        self.sidebar = tk.Frame(self.root, padx=12, pady=8)
        self.sidebar.grid(row=1, column=0, sticky="nsew") # วางในคอลัมน์ซ้าย
        self._build_sidebar() # สร้างปุ่มหมวดหมู่ทั้งหมด
        self.content = tk.Frame(self.root, padx=12, pady=8)
        self.content.grid(row=1, column=1, sticky="nsew") # วางทางขวา ขยายเต็มพื้นที่
        self._build_product_list_ui() # สร้าง UI สำหรับรายการสินค้า
        self.current_category = "ทั้งหมด" # ค่าเริ่มต้นแสดงสินค้าทุกหมวด
        self.cart = {} # ตะกร้าสินค้าเก็บเป็น dict
        self.refresh_products() # โหลดและแสดงรายการสินค้าแรกสุด
        self.root.mainloop() # เริ่มลูป GUI

    def _build_topbar(self):
        left = tk.Frame(self.topbar) # สร้างกรอบด้านซ้ายของ topbar
        left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(left, text=STORE_NAME, font=("Arial", 20, "bold")).pack(anchor="w")
        right = tk.Frame(self.topbar)
        right.pack(side=tk.RIGHT)
        tk.Label(right, text=f"ผู้ใช้: {self.username}", font=("Arial", 12)).pack(anchor="e")
        tk.Button(right, text="ออกจากระบบ", command=self.logout, bg="#f44336", fg="white").pack(anchor="e", pady=(4,0)) # ปุ่มออกจากระบบ สีแดง เรียกฟังก์ชัน logout

    def _build_sidebar(self):
        tk.Label(self.sidebar, text="หมวดหมู่สินค้า", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0,8))  # ข้อความหัวข้อ "หมวดหมู่สินค้า"
        for cat in CATEGORIES: # วนตามรายการหมวดหมู่ เช่น "ทั้งหมด", "แผงโซลาร์เซลล์"
            tk.Button(self.sidebar, text=cat, command=lambda c=cat: self.set_category(c), width=18).pack(anchor="w", pady=4) # ส่งค่าหมวดหมู่ไปเปลี่ยนหน้าแสดงสินค้า
        ttk.Separator(self.sidebar, orient="horizontal").pack(fill="x", pady=8) # เพิ่มเส้นคั่นแนวนอน
        tk.Button(self.sidebar, text="ตะกร้าสินค้า 🛒", command=self.open_cart, width=18, bg="#2196F3", fg="white").pack(anchor="w", pady=4) # ปุ่มเปิดหน้าต่างตะกร้า

    def _build_product_list_ui(self):
        self.canvas = tk.Canvas(self.content, highlightthickness=0) # Canvas ใช้สร้างพื้นที่เลื่อนขึ้น-ลงสำหรับรายการสินค้า
        self.scroll_y = ttk.Scrollbar(self.content, orient="vertical", command=self.canvas.yview)  # สร้าง Scrollbar แนวตั้ง
        self.canvas.configure(yscrollcommand=self.scroll_y.set) # ให้ canvas อัปเดตตำแหน่ง scroll เมื่อมีการเลื่อน
        self.products_frame = tk.Frame(self.canvas)  # Frame จริงที่ใช้วางสินค้า (อยู่ภายใน canvas)
        self.products_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))  # เมื่อขนาด frame เปลี่ยน ให้ canvas ปรับ scroll region ใหม่
        self.canvas.create_window((0,0), window=self.products_frame, anchor="nw")  # เอา Frame ไปวางในตำแหน่ง 0,0 ของ canvas
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

    # ฟังชันการเปลี่ยนหมวดสินค้า
    def set_category(self, cat: str):
        self.current_category = cat # บันทึกหมวดที่เลือก
        self.refresh_products() # โหลดสินค้าใหม่ตามหมวด

    # ฟังชันโหลดและแสดงสินค้าตามหมวด
    def refresh_products(self):
        for w in self.products_frame.winfo_children(): # ล้างสินค้าเก่าทั้งหมดก่อนแสดงใหม่
            w.destroy()
        conn = sqlite3.connect(DB_PATH) # เชื่อมต่อฐานข้อมูล SQLite
        cur = conn.cursor()

        if self.current_category == "ทั้งหมด":  # เลือกเฉพาะหมวดที่กด
            cur.execute("SELECT id, name, price, category, description, stock, image FROM products ORDER BY id DESC")
        else:
            cur.execute("SELECT id, name, price, category, description, stock, image FROM products WHERE category=? ORDER BY id DESC", (self.current_category,))
        rows = cur.fetchall()  # ดึงผลลัพธ์ทั้งหมดมาเป็น list
        conn.close() # ปิดฐานข้อมูล

        for i, (pid, name, price, category, desc, stock, image_path) in enumerate(rows):
            card = tk.Frame(self.products_frame, bd=1, relief=tk.GROOVE, padx=10, pady=10)  # กรอบแต่ละสินค้า มีขอบแบบ Groove
            card.grid(row=i, column=0, sticky="ew", padx=6, pady=6)  # วางสินค้าทีละแถว
            card.columnconfigure(0, weight=1)
            # โหลดและแสดงรูปภาพสินค้า 
            img_label = tk.Label(card)
            img_label.grid(row=0, column=0, rowspan=3, padx=8)
            if image_path and os.path.exists(image_path):
                try:
                    img = Image.open(image_path)
                    img.thumbnail((100, 100)) # ลดขนาดให้พอดี UI
                    photo = ImageTk.PhotoImage(img) # แปลงเป็นรูปแสดงบน tkinter
                    img_label.configure(image=photo)
                    img_label.image = photo  # กันรูปถูกลบจาก memory 
                except Exception as e:
                    img_label.configure(text="ไม่สามารถโหลดรูปได้", fg="red")
            else:
                img_label.configure(text="ไม่มีรูป", fg="gray")

            # ข้อมูลสินค้า
            info_frame = tk.Frame(card)
            info_frame.grid(row=0, column=1, sticky="w", padx=10)
            tk.Label(info_frame, text=name, font=("Arial", 18, "bold")).grid(row=0, column=0, sticky="w")
            tk.Label(info_frame, text=f"ราคา: {price:,.2f} บาท", font=("Arial", 16)).grid(row=1, column=0, sticky="w")
            tk.Label(info_frame, text=f"คงเหลือ: {stock}", font=("Arial", 16),
                    fg="green" if stock > 0 else "red").grid(row=2, column=0, sticky="w")
            btns = tk.Frame(card)
            btns.grid(row=0, column=2, rowspan=3, sticky="e", padx=10)
            tk.Button(btns, text="รายละเอียด", font=("Arial", 14, "bold"), width=12, height=2,
            command=lambda n=name, d=desc, p=price: self.show_detail(n, d, p)).pack(side=tk.TOP, padx=4, pady=5)
            tk.Button(btns, text="เพิ่มเข้าตะกร้า", font=("Arial", 14, "bold"), width=12, height=2,
            command=lambda id=pid, n=name, p=price: self.add_to_cart(id, n, p),
            bg="#4CAF50", fg="white", activebackground="#388E3C").pack(side=tk.TOP, padx=4, pady=5)


    def show_detail(self, name, desc, price):
        msg = f"ชื่อสินค้า: {name}\nราคา: {price:,.2f} บาท\n\nรายละเอียด:\n{desc or '-'}"
        messagebox.showinfo("รายละเอียดสินค้า", msg)

    def add_to_cart(self, pid, name, price):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT stock FROM products WHERE id=?", (pid,))
        stock_row = cur.fetchone()
        conn.close()
        stock = stock_row[0] if stock_row else 0
        current_qty = self.cart[pid]["qty"] if pid in self.cart else 0
        if stock <= current_qty:
            messagebox.showwarning("สต็อกไม่พอ", f"สินค้า {name} มีในสต็อกเพียง {stock} ชิ้น")
            return

        if pid not in self.cart:
            self.cart[pid] = {"name": name, "price": price, "qty": 1}
        else:
            self.cart[pid]["qty"] += 1
        messagebox.showinfo("ตะกร้า", f"เพิ่ม {name} ลงตะกร้าแล้ว")

    def open_cart(self):
        CartWindow(self)

    def logout(self):
        try:
            subprocess.Popen([sys.executable, "main_login.py"])
        except Exception:
            pass
        self.root.destroy()


class CartWindow:
    def __init__(self, app: ShopUserApp):
        self.app = app # เก็บอ้างอิงกลับไปยัง ShopUserApp เพื่อใช้ cart และข้อมูลอื่น
        self.top = tk.Toplevel(app.root) # สร้างหน้าต่างใหม่แยกจาก main window
        self.top.title("ตะกร้าสินค้า")
        self.top.state("zoomed")
        container = tk.Frame(self.top, padx=12, pady=12)
        container.pack(fill=tk.BOTH, expand=True)
        tk.Label(container, text="ตะกร้าสินค้า", font=("Arial", 18, "bold")).pack(anchor="w")
        self.tree = ttk.Treeview(container, columns=("name","price","qty","subtotal"), show="headings")
        style = ttk.Style()
        style.configure("Treeview",font=("Arial", 16),rowheight=40)
        style.configure("Treeview.Heading",font=("Arial", 18, "bold"))
        self.tree.heading("name", text="สินค้า")
        self.tree.heading("price", text="ราคา/ชิ้น")
        self.tree.heading("qty", text="จำนวน")
        self.tree.heading("subtotal", text="ราคารวม")
        self.tree.pack(fill=tk.BOTH, expand=True, pady=8)
        btns = tk.Frame(container)
        btns.pack(anchor="w", pady=8)
        tk.Button(btns, text="เพิ่มจำนวน +", font=("Arial", 14, "bold"), width=14, height=1,
        command=self.increase_qty, bg="#4CAF50", fg="white", activebackground="#388E3C").pack(side=tk.LEFT, padx=8)
        tk.Button(btns, text="ลดจำนวน -", font=("Arial", 14, "bold"), width=14, height=1,
        command=self.decrease_qty, bg="#FFC107", fg="black", activebackground="#FFB300").pack(side=tk.LEFT, padx=8)
        tk.Button(btns, text="ลบสินค้า", font=("Arial", 14, "bold"), width=14, height=1,
        command=self.remove_item, bg="#f44336", fg="white", activebackground="#E53935").pack(side=tk.LEFT, padx=8)
        ttk.Separator(container, orient="horizontal").pack(fill="x", pady=10)
        total_frame = tk.Frame(container)
        total_frame.pack(fill=tk.X)
        tk.Label(total_frame, text="รวมทั้งหมด:", font=("Arial", 14, "bold")).pack(side=tk.LEFT)
        self.total_var = tk.StringVar(value="0.00 บาท")
        tk.Label(total_frame, textvariable=self.total_var, font=("Arial", 14, "bold"), fg="#4CAF50").pack(side=tk.LEFT, padx=8)
        payment = tk.Frame(container)
        payment.pack(fill=tk.X, pady=5)
        tk.Label(payment, text="วิธีชำระเงิน:", font=("Arial", 12, "bold")).pack(anchor="w")
        self.method = tk.StringVar(value="เงินสด")
        tk.Radiobutton(payment, text="เงินสด", variable=self.method, value="เงินสด").pack(anchor="w")
        tk.Radiobutton(payment, text="QR Code", variable=self.method, value="QR").pack(anchor="w")
        self.cash_entry = tk.Entry(payment, font=("Arial", 12))
        self.cash_entry.pack(anchor="w", pady=4)
        self.cash_entry.insert(0, "จำนวนเงินที่ลูกค้าให้มา")
        tk.Button(payment, text="ชำระเงิน", command=self.checkout,
        bg="#4CAF50", fg="white", activebackground="#388E3C",
        font=("Arial", 18, "bold"), width=18, height=2).pack(pady=15)
        # แสดง QR Code ที่มุมขวาล่าง
        qr_frame = tk.Frame(container)
        qr_frame.pack(side=tk.BOTTOM, anchor="e", pady=10)

        try:
            qr_image_path = os.path.join(os.path.dirname(__file__), "567641090_1146982694292980_8001318763490715358_n.jpg") # path ไฟล์ QR code
            if os.path.exists(qr_image_path):
                qr_img = Image.open(qr_image_path)
                qr_img.thumbnail((150, 150))
                qr_photo = ImageTk.PhotoImage(qr_img)
                qr_label = tk.Label(qr_frame, image=qr_photo)
                qr_label.image = qr_photo
                qr_label.pack(side=tk.RIGHT)
                tk.Label(qr_frame, text="สแกนเพื่อชำระเงิน", font=("Arial", 12)).pack(side=tk.RIGHT, padx=10)
        except Exception as e:
            tk.Label(qr_frame, text="ไม่สามารถโหลด QR Code ได้", fg="red").pack(side=tk.RIGHT, padx=10)
        self.refresh_cart() # โหลดข้อมูลตะกร้าใส่ tabeview
    
    def refresh_cart(self):
    # ล้างตารางเก่าก่อน
        for i in self.tree.get_children():
            self.tree.delete(i)

        subtotal = 0
        for pid, item in self.app.cart.items(): # วนสินค้าตาม pid
            item_total = item["price"] * item["qty"]
            subtotal += item_total
            self.tree.insert("", tk.END, iid=str(pid), values=(item["name"], f"{item['price']:,.2f}", item["qty"], f"{item_total:,.2f}")) # เพิ่มรายการลงในตาราง
        # คำนวณ VAT 7%
        vat = subtotal * 0.07
        total_with_vat = subtotal + vat
        # แสดงยอดรวมและ VAT
        self.total_var.set(f"{subtotal:,.2f} บาท  (+ VAT 7% = {vat:,.2f})  รวมทั้งสิ้น: {total_with_vat:,.2f} บาท")

    def increase_qty(self):
        sel = self.tree.selection() # ดูว่าสินค้าไหนถูกเลือก
        if not sel: return # ถ้าไม่เลือก ให้หยุด
        pid = int(sel[0]) # ดึง pid จากตาราง
        self.app.cart[pid]["qty"] += 1 # เพิ่มจำนวนในตะกร้า
        self.refresh_cart() # อัปเดตตาราง

    def decrease_qty(self):
        sel = self.tree.selection()
        if not sel: return
        pid = int(sel[0])

        if self.app.cart[pid]["qty"] > 1:
            self.app.cart[pid]["qty"] -= 1 # ลดจำนวนลง 1
        else:
            del self.app.cart[pid] # ถ้าเหลือ 1 แล้วลด → ลบออกจากตะกร้าเลย
        self.refresh_cart() # อัปเดตตาราง

    def remove_item(self):
        sel = self.tree.selection()
        if not sel: return
        pid = int(sel[0]) # pid สินค้าที่เลือก
        del self.app.cart[pid] # ลบออกจากตะกร้าจริง
        self.refresh_cart()

    def checkout(self):
        if not self.app.cart:
            messagebox.showwarning("ตะกร้าว่าง", "กรุณาเพิ่มสินค้าก่อนทำการชำระเงิน")
            return

        # สร้างรายการสรุปยอดจากตะกร้า (ไม่ใช้อ้างอิง dict ตรงๆ เพื่อป้องกันข้อมูลหาย)
        items_list = []
        subtotal = 0.0
        for pid, item in self.app.cart.items():
            item_subtotal = item["price"] * item["qty"]
            items_list.append({
                "id": pid,
                "name": item["name"],
                "price": item["price"],
                "qty": item["qty"],
                "subtotal": item_subtotal
            })
            subtotal += item_subtotal
        vat = subtotal * 0.07
        total = subtotal + vat
        # บันทึกการขายลง DB
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("INSERT INTO sales (username, total, method, datetime) VALUES (?, ?, ?, ?)",
                    (self.app.username, total, self.method.get(), now))
        sale_id = cur.lastrowid

        # บันทึกรายการสินค้าและอัปเดตสต็อก (ใช้ข้อมูลจาก items_list)
        for it in items_list:
            cur.execute(
                "INSERT INTO sale_items (sale_id, product_name, qty, price, subtotal) VALUES (?, ?, ?, ?, ?)",
                (sale_id, it["name"], it["qty"], it["price"], it["subtotal"])
            )
            cur.execute("UPDATE products SET stock = stock - ? WHERE name=?", (it["qty"], it["name"]))
        conn.commit()
        conn.close()

        # อ่านจำนวนเงินที่ลูกค้าจ่าย (เฉพาะกรณีเงินสด)
        paid_amount = 0.0
        if self.method.get() == "เงินสด":
            try:
                paid_amount = float(self.cash_entry.get())
            except Exception:
                messagebox.showwarning("ข้อมูลไม่ถูกต้อง", "กรุณากรอกจำนวนเงินที่ลูกค้าชำระเป็นตัวเลข")
                return
        # แสดงใบเสร็จโดยส่ง items_list (สำเนาที่ปลอดภัย) รวมทั้ง subtotal, vat, total
        ReceiptWindow(self.app.root, self.app.username, items_list, subtotal, vat, total, self.method.get(), now, paid_amount)
        # ล้างตะกร้าจริงหลังแสดงใบเสร็จ
        self.app.cart.clear()
        self.refresh_cart()
        messagebox.showinfo("สำเร็จ", "การชำระเงินเสร็จสิ้นและสต็อกสินค้าได้รับการอัปเดตแล้ว!")


class ReceiptWindow:
    def __init__(self, master, username, items_list, subtotal, vat, total, method, datetime_str, paid_amount=0.0):
        self.top = tk.Toplevel(master)  # สร้างหน้าต่างใบเสร็จใหม่
        self.top.title("ใบเสร็จรับเงิน")
        self.top.geometry("600x700")
        frame = tk.Frame(self.top, padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)
        # หัวใบเสร็จ
        tk.Label(frame, text="ใบเสร็จรับเงิน (RECEIPT)", font=("Arial", 20, "bold")).pack()
        tk.Label(frame, text=f"ร้าน: {STORE_NAME}", font=("Arial", 14)).pack()
        tk.Label(frame, text=f"ลูกค้า: {username}", font=("Arial", 14)).pack()
        tk.Label(frame, text=f"วันที่: {datetime_str}", font=("Arial", 14)).pack(pady=(0, 10))
        tk.Label(frame, text=f"วิธีชำระเงิน: {method}", font=("Arial", 14)).pack(pady=(0, 10))
        # ตารางสินค้า (ใช้ items_list)
        table_frame = tk.Frame(frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        tree = ttk.Treeview(table_frame, columns=("สินค้า", "จำนวน", "ราคา", "รวม"), show="headings", height=10)
        tree.heading("สินค้า", text="สินค้า")
        tree.heading("จำนวน", text="จำนวน")
        tree.heading("ราคา", text="ราคา")
        tree.heading("รวม", text="รวม")
        tree.column("สินค้า", width=250, anchor="w")
        tree.column("จำนวน", width=80, anchor="center")
        tree.column("ราคา", width=100, anchor="e")
        tree.column("รวม", width=120, anchor="e")
        # ปรับฟอนต์ตาราง (ถ้าต้องการ)
        style = ttk.Style()
        style.configure("Treeview", font=("Arial", 14), rowheight=36)
        style.configure("Treeview.Heading", font=("Arial", 16, "bold"))
        tree.pack(fill=tk.BOTH, expand=True)

        # เติมข้อมูลจาก items_list
        for it in items_list:
            tree.insert("", tk.END, values=(it["name"], it["qty"], f"{it['price']:,.2f}", f"{it['subtotal']:,.2f}"))
        # ส่วนสรุปยอด
        summary_frame = tk.Frame(frame)
        summary_frame.pack(fill=tk.X, pady=10)
        tk.Label(summary_frame, text=f"ราคารวมสินค้าก่อน VAT: {subtotal:,.2f} บาท", font=("Arial", 14)).pack(anchor="e")
        tk.Label(summary_frame, text=f"VAT 7%: {vat:,.2f} บาท", font=("Arial", 14)).pack(anchor="e")
        tk.Label(summary_frame, text=f"ยอดรวมสุทธิ: {total:,.2f} บาท", font=("Arial", 16, "bold"), fg="#4CAF50").pack(anchor="e")

        if method == "เงินสด":
            change = paid_amount - total  # คำนวณเงินทอน
            if change >= 0:
                change_text = f"เงินทอน: {change:,.2f} บาท"
                change_color = "#009688"
            else:
                change_text = f"ยอดชำระไม่เพียงพอ (ขาด {-change:,.2f} บาท)"
                change_color = "red"
            tk.Label(summary_frame, text=f"จำนวนเงินที่ลูกค้าชำระ: {paid_amount:,.2f} บาท", font=("Arial", 14)).pack(anchor="e") # เงินที่ลูกค้าจ่าย
            tk.Label(summary_frame, text=change_text, font=("Arial", 14, "bold"), fg=change_color).pack(anchor="e") # เงินทอนหรือเงิน
        # ปุ่มบันทึกเป็น PDF และปิดหน้าต่าง
        button_frame = tk.Frame(frame)
        button_frame.pack(fill=tk.X, pady=15)
        tk.Button(button_frame, text="บันทึกใบเสร็จเป็น PDF",
                  command=lambda: self.save_pdf(username, items_list, subtotal, vat, total, method, datetime_str, paid_amount),
                  bg="#2196F3", fg="white", font=("Arial", 14, "bold"), width=20, height=2).pack(side=tk.LEFT, padx=20)  # ส่งข้อมูลทั้งหมดไปสร้าง PDF
        tk.Button(button_frame, text="ปิดหน้าต่าง", command=self.top.destroy,
                  bg="#f44336", fg="white", font=("Arial", 14, "bold"), width=14, height=2).pack(side=tk.RIGHT, padx=20) # ปิดใบเสร็จ

    def save_pdf(self, username, items_list, subtotal, vat, total, method, datetime_str, paid_amount):
        from fpdf import FPDF  # นำเข้า class สร้าง PDF
        import os  # ใช้จัดการ path ไฟล์
        pdf = FPDF("P", "mm", "A4") # ตั้งค่า PDF แนวตั้ง (P) หน่วย mm ขนาด A4
        pdf.add_page() # เพิ่มหน้าว่าง 1 หน้า
        # โหลดฟอนต์ไทยจากไฟล์
        font_path = os.path.join(os.path.dirname(__file__), "THSarabunNew.ttf")
        pdf.add_font("THSarabunNew", "", font_path, uni=True)
        pdf.set_font("THSarabunNew", size=16)
        # ส่วนหัวใบเสร็จ
        pdf.set_font("THSarabunNew", size=22)
        pdf.cell(0, 12, txt="ใบเสร็จรับเงิน (Receipt)", ln=True, align="C")
        pdf.set_font("THSarabunNew", size=16)
        pdf.cell(0, 8, txt="ร้าน: SolarTech Store", ln=True, align="C")
        pdf.cell(0, 8, txt="TAX ID: 1234567890123", ln=True, align="C")
        pdf.ln(5)
        pdf.cell(0, 8, txt=f"วันที่: {datetime_str}", ln=True, align="L")
        pdf.cell(0, 8, txt=f"ลูกค้า: {username}", ln=True, align="L")
        pdf.cell(0, 8, txt=f"วิธีชำระเงิน: {method}", ln=True, align="L")
        pdf.ln(6)
        # หัวตารางสินค้า
        pdf.set_fill_color(230, 230, 230)
        pdf.cell(100, 10, "สินค้า", border=1, align="C", fill=True)
        pdf.cell(25, 10, "จำนวน", border=1, align="C", fill=True)
        pdf.cell(35, 10, "ราคา/ชิ้น", border=1, align="C", fill=True)
        pdf.cell(30, 10, "รวม", border=1, align="C", fill=True)
        pdf.ln(10)
        # รายการสินค้า
        for it in items_list:
            name = str(it["name"])
            qty = str(it["qty"])
            price = f"{it['price']:,.2f}"
            subtotal_item = f"{it['subtotal']:,.2f}"
            pdf.cell(100, 10, name, border=1, align="L")
            pdf.cell(25, 10, qty, border=1, align="C")
            pdf.cell(35, 10, price, border=1, align="R")
            pdf.cell(30, 10, subtotal_item, border=1, align="R")
            pdf.ln(10)       
        # สรุปยอดด้านล่าง        
        pdf.ln(4)
        pdf.cell(0, 6, txt="----------------------------------------------", ln=True, align="C")
        pdf.cell(150, 8, "ราคารวมก่อน VAT:", align="R")
        pdf.cell(30, 8, f"{subtotal:,.2f}", align="R", ln=True)
        pdf.cell(150, 8, "VAT 7%:", align="R")
        pdf.cell(30, 8, f"{vat:,.2f}", align="R", ln=True)
        pdf.set_font("THSarabunNew", size=18)
        pdf.cell(150, 10, "ยอดรวมสุทธิ:", align="R")
        pdf.cell(30, 10, f"{total:,.2f}", align="R", ln=True)
        pdf.set_font("THSarabunNew", size=16)
        
        if method == "เงินสด":
            change = paid_amount - total
            pdf.cell(150, 8, "จำนวนเงินที่ลูกค้าชำระ:", align="R")
            pdf.cell(30, 8, f"{paid_amount:,.2f}", align="R", ln=True)
            if change >= 0:
                pdf.cell(150, 8, "เงินทอน:", align="R")
                pdf.cell(30, 8, f"{change:,.2f}", align="R", ln=True)
            else:
                pdf.cell(150, 8, "ยอดชำระไม่พอ:", align="R")
                pdf.cell(30, 8, f"{-change:,.2f}", align="R", ln=True)
        pdf.ln(10)
        pdf.cell(0, 8, "----------------------------------------------", ln=True, align="C")
        pdf.cell(0, 10, "ขอบคุณที่อุดหนุนสินค้ากับเรา SolarTech Store", ln=True, align="C")       
        # บันทึกและเปิดไฟล์ PDF        
        filename = f"receipt_{username}_{datetime_str.replace(':','-').replace(' ','_')}.pdf" # ตั้งชื่อไฟล์แบบปลอดภัย

        try:
            pdf.output(name=filename, dest="F") # สั่งบันทึกไฟล์ลงเครื่อง
        except Exception as e:
            messagebox.showerror("เกิดข้อผิดพลาด", f"ไม่สามารถบันทึกไฟล์ PDF ได้:\n{e}")
            return
        messagebox.showinfo("บันทึกไฟล์สำเร็จ", f"ใบเสร็จถูกบันทึกแล้วเป็นไฟล์:\n{filename}")

        try:
            os.startfile(filename) # เปิดไฟล์ PDF ด้วยโปรแกรมอ่าน PDF ในระบบ
        except Exception as e:
            messagebox.showwarning("ไม่สามารถเปิดไฟล์ได้", f"เกิดข้อผิดพลาดขณะเปิดไฟล์:\n{e}")

if __name__ == "__main__": # ถ้าไฟล์นี้ถูกรันโดยตรง
    username = "Guest" # ตั้งค่า default user เป็น Guest
    if len(sys.argv) >= 2:  # ถ้ามี argument ส่งมาใน command line
        username = sys.argv[1] # ให้ใช้ชื่อผู้ใช้ตาม argument ของ shop_user.py 
    ShopUserApp(username)  # เริ่มต้นโปรแกรมหน้าร้านด้วยชื่อผู้ใช้ที่กำหนด