"""
shop_user.py
=============================
หน้าร้านค้าสำหรับผู้ใช้งานทั่วไป (User)

ฟีเจอร์หลักของไฟล์นี้:
1. แสดงสินค้าจากฐานข้อมูล SQLite
2. เพิ่มสินค้าลงตะกร้า
3. เปิดหน้า "ตะกร้าสินค้า"
4. เพิ่ม/ลดจำนวนสินค้าจากตะกร้า
5. ลบสินค้าออกจากตะกร้า
6. คำนวณราคารวม + VAT 7% แบบ Real-time
7. สร้างใบเสร็จแบบ pop-up
8. รองรับชำระด้วยเงินสด + QR Code
9. บันทึกใบเสร็จเป็น PDF (พร้อมฟอนต์ THSarabun และรองรับภาษาไทย)
10. บันทึกประวัติการขายลงฐานข้อมูล
11. อัปเดตจำนวนสต็อกสินค้าในฐานข้อมูลหลังการขาย

คอมเมนต์ในไฟล์นี้อธิบายเป็น “ระดับ A”
สิ่งสำคัญจะมีคำอธิบายเป็น block ก่อนแต่ละฟังก์ชัน
รวมถึง inline comment ในจุดที่ควรรู้หรือมีความสำคัญ
"""

import tkinter as tk               # ใช้สำหรับสร้าง GUI หลัก
from tkinter import ttk            # ใช้ตารางและ widget ระดับสูง
from tkinter import messagebox     # ใช้สำหรับแจ้งเตือนผู้ใช้
from tkinter import filedialog     # ใช้เลือกไฟล์รูปภาพ (เช่น QR)
from PIL import Image, ImageTk     # ใช้แสดงภาพสินค้าและภาพ QR ใน GUI

import sqlite3                     # ใช้จัดการฐานข้อมูลร้านค้า
import os                          # ใช้ตรวจสอบไฟล์และ path
from datetime import datetime      # ใช้เวลาปัจจุบันในใบเสร็จและประวัติการขาย
from fpdf import FPDF              # ใช้สร้างไฟล์ PDF แบบรองรับภาษาไทย


# ---------------------------------------------------------------------
# Helper function: เปิด connection ไปยังฐานข้อมูล store.db
# - ใช้ row_factory เพื่อให้ข้อมูลอ้างอิงด้วยชื่อคอลัมน์ได้
# ---------------------------------------------------------------------
def get_db_connection():
    conn = sqlite3.connect("store.db")
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------
# คลาสหลักของหน้าร้าน: ShopUserApp
# หน้าที่:
#  - โหลดสินค้า
#  - แสดงสินค้า
#  - จัดการตะกร้า
#  - เปิดหน้าต่างย่อย เช่น หน้าใบเสร็จ หน้าแก้จำนวน ฯลฯ
# ---------------------------------------------------------------------
class ShopUserApp:
    def __init__(self, root, username):
        """
        root     = หน้าต่างหลัก tkinter
        username = ชื่อผู้ใช้ (ส่งมาจาก main_app.py)

        โครงสร้างหน้าจอ:
        =========================================================
        | SolarTech Store (ซ้ายบน)     | Username (ขวาบน)     |
        |--------------------------------------------------------|
        | หมวดหมู่สินค้า (ซ้าย)       | สินค้าทั้งหมด (ขวา)   |
        |--------------------------------------------------------|
        | ปุ่มไปตะกร้า (ล่างซ้าย)                            |
        =========================================================

        self.cart จะเก็บสินค้าในรูปแบบ:
        {
            product_id: { "name":ชื่อ, "price":ราคา, "qty":จำนวน, … }
        }
        """
        self.root = root
        self.username = username
        self.root.title("ร้านค้า - SolarTech Store")
        self.root.state("zoomed")

        # ตะกร้าสินค้าของผู้ใช้งาน
        self.cart = {}

        # ------------------------------------------------------------------
        # HEADER BAR — แถบบนสุดของหน้าจอ
        # แสดงชื่อร้าน + ชื่อผู้ใช้งาน + ปุ่มออกจากระบบ
        # ------------------------------------------------------------------
        top = tk.Frame(self.root, pady=10)
        top.pack(fill=tk.X)

        tk.Label(top,
                 text="SolarTech Store",
                 font=("Arial", 24, "bold")).pack(side=tk.LEFT, padx=20)

        user_frame = tk.Frame(top)
        user_frame.pack(side=tk.RIGHT, padx=20)

        tk.Label(user_frame,
                 text=f"ผู้ใช้: {self.username}",
                 font=("Arial", 16, "bold")).pack(anchor="e")

        tk.Button(user_frame,
                  text="ออกจากระบบ",
                  font=("Arial", 12),
                  command=self.logout).pack(anchor="e", pady=5)

        # ------------------------------------------------------------------
        # MAIN BODY SECTION — ใช้แบ่งหน้าจอเป็น 2 ส่วน
        # ซ้าย: หมวดหมู่สินค้า
        # ขวา: รายการสินค้า
        # ------------------------------------------------------------------
        body = tk.Frame(self.root, padx=10, pady=10)
        body.pack(fill=tk.BOTH, expand=True)

        # ------------------------------------------------------------------
        # LEFT PANEL — หมวดหมู่สินค้า
        # ------------------------------------------------------------------
        left = tk.Frame(body, width=250)
        left.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(left, text="หมวดหมู่สินค้า", font=("Arial", 16, "bold")).pack(pady=10)

        self.category_list = tk.Listbox(left, height=10, font=("Arial", 14))
        self.category_list.pack(fill=tk.X)
        # หมวดหมู่ตัวอย่าง
        self.category_list.insert(tk.END, "ทั้งหมด")
        self.category_list.insert(tk.END, "แผงโซล่าเซล")
        self.category_list.insert(tk.END, "อุปกรณ์อื่นๆ")

        # เมื่อเลือกหมวดหมู่ ให้โหลดสินค้าตามหมวดหมู่ใหม่
        self.category_list.bind("<<ListboxSelect>>", lambda e: self.load_products())

        # ปุ่มไปหน้าตะกร้า
        tk.Button(left,
                  text="เปิดตะกร้าสินค้า",
                  font=("Arial", 14),
                  bg="#4CAF50",
                  fg="white",
                  command=self.open_cart).pack(pady=20, fill=tk.X)

        # ------------------------------------------------------------------
        # RIGHT PANEL — รายการสินค้า
        # ------------------------------------------------------------------
        right = tk.Frame(body)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(right,
                 text="รายการสินค้า",
                 font=("Arial", 18, "bold")).pack(pady=10, anchor="nw")

        # ใช้ Treeview แสดงสินค้าแบบ: ชื่อ | ราคา | ปุ่มเพิ่มตะกร้า
        columns = ("id", "name", "price")
        self.tree = ttk.Treeview(right, columns=columns, show="headings")

        self.tree.heading("id",   text="รหัส", anchor="center")
        self.tree.heading("name", text="สินค้า", anchor="w")
        self.tree.heading("price", text="ราคา", anchor="center")

        self.tree.column("id", width=80, anchor="center")
        self.tree.column("name", width=400, anchor="w")
        self.tree.column("price", width=120, anchor="e")

        self.tree.pack(fill=tk.BOTH, expand=True)

        # โหลดสินค้าเมื่อเปิดโปรแกรม
        self.load_products()
    # ------------------------------------------------------------------
    # ฟังก์ชัน: load_products()
    # โหลดสินค้าจากฐานข้อมูล store.db ตามหมวดหมู่ที่เลือก
    # แล้วแสดงผลใน TreeView
    # ------------------------------------------------------------------
    def load_products(self):
        # ตรวจสอบหมวดหมู่ที่ผู้ใช้เลือกใน Listbox
        category = None
        sel = self.category_list.curselection()
        if sel:
            selected_cat = self.category_list.get(sel[0])
            if selected_cat != "ทั้งหมด":
                category = selected_cat

        # เปิดฐานข้อมูล
        conn = get_db_connection()
        cur = conn.cursor()

        # หากเลือกหมวดหมู่ → กรองตาม category
        if category:
            cur.execute("SELECT id, name, price FROM products WHERE category=?", (category,))
        else:
            cur.execute("SELECT id, name, price FROM products")

        rows = cur.fetchall()
        conn.close()

        # ล้างข้อมูลเก่าใน tree ก่อน
        for r in self.tree.get_children():
            self.tree.delete(r)

        # เพิ่มข้อมูลสินค้าใหม่ทีละรายการลงใน tree
        for row in rows:
            self.tree.insert("", tk.END, values=(
                row["id"],
                row["name"],
                f"{row['price']:,.2f}"
            ))

        # ตั้ง event double-click เพื่อเพิ่มสินค้าเข้าตะกร้า
        self.tree.bind("<Double-1>", self.tree_add_to_cart)


    # ------------------------------------------------------------------
    # ฟังก์ชัน: tree_add_to_cart()
    # ถูกเรียกเมื่อผู้ใช้ "ดับเบิลคลิกสินค้า" ในตาราง
    # ทำหน้าที่เพิ่มสินค้าลงตะกร้า + อัปเดตจำนวนสินค้า
    # ------------------------------------------------------------------
    def tree_add_to_cart(self, event):
        # ตรวจสอบแถวที่ถูกคลิก
        selected = self.tree.selection()
        if not selected:
            return

        # อ่านข้อมูลในแถว
        item = self.tree.item(selected[0])["values"]
        product_id = item[0]
        name = item[1]
        price = float(item[2].replace(",", ""))

        # หากสินค้าอยู่ในตะกร้าอยู่แล้ว → เพิ่มจำนวน
        if product_id in self.cart:
            self.cart[product_id]["qty"] += 1
        else:
            # หากเป็นสินค้าที่เพิ่มใหม่ในตะกร้า
            self.cart[product_id] = {
                "name": name,
                "price": price,
                "qty": 1
            }

        messagebox.showinfo("เพิ่มสินค้า",
                            f"เพิ่ม '{name}' ลงในตะกร้าเรียบร้อย!")
# ----------------------------------------------------------------------
# CartWindow
# หน้าต่างตะกร้าสินค้า — แสดงรายการที่ผู้ใช้เลือกมาจากหน้าร้านหลัก
#
# ฟีเจอร์:
#   - ดูรายการที่อยู่ในตะกร้า
#   - เพิ่ม/ลดจำนวนสินค้า
#   - ลบสินค้าออกจากตะกร้า
#   - คำนวณราคาสินค้า + VAT 7% แบบ Real-time
#   - แสดงผลยอดรวมทั้งหมดด้านล่าง
#   - ปุ่มเลือกวิธีชำระเงิน (เงินสด / QR)
#   - ปุ่มชำระเงิน → ส่งข้อมูลเข้า ReceiptWindow
#
# ข้อมูลตะกร้าถูกอ้างอิงจาก self.app.cart
# ----------------------------------------------------------------------
class CartWindow:
    def __init__(self, app):
        self.app = app  # อ้างอิงกลับไปยัง ShopUserApp
        self.cart = self.app.cart

        # สร้างหน้าต่างใหม่
        self.top = tk.Toplevel(self.app.root)
        self.top.title("ตะกร้าสินค้า")
        self.top.state("zoomed")

        # เฟรมหลัก
        frame = tk.Frame(self.top, padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="ตะกร้าสินค้า",
                 font=("Arial", 24, "bold")).pack(anchor="nw")

        # ---------------------------------------------------------------
        # ตารางแสดงรายการสินค้าในตะกร้า
        # คอลัมน์: ชื่อสินค้า | จำนวน | ราคา/ชิ้น | รวม
        # ---------------------------------------------------------------
        columns = ("name", "qty", "price", "subtotal")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings")

        self.tree.heading("name", text="สินค้า")
        self.tree.heading("qty", text="จำนวน")
        self.tree.heading("price", text="ราคา/ชิ้น")
        self.tree.heading("subtotal", text="รวม")

        # กำหนดขนาดคอลัมน์ให้เหมาะสม
        self.tree.column("name", width=300, anchor="w")
        self.tree.column("qty", width=100, anchor="center")
        self.tree.column("price", width=120, anchor="e")
        self.tree.column("subtotal", width=150, anchor="e")

        self.tree.pack(fill=tk.BOTH, expand=True, pady=20)

        # ---------------------------------------------------------------
        # ด้านล่างของตาราง: ปุ่มเพิ่ม/ลด/ลบสินค้า
        # ---------------------------------------------------------------
        btn_frame = tk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=10)

        tk.Button(btn_frame, text="เพิ่มจำนวน +", font=("Arial", 14),
                  command=self.increase_qty).pack(side=tk.LEFT, padx=10)

        tk.Button(btn_frame, text="ลดจำนวน -", font=("Arial", 14),
                  command=self.decrease_qty).pack(side=tk.LEFT, padx=10)

        tk.Button(btn_frame, text="ลบสินค้า", font=("Arial", 14),
                  bg="#f44336", fg="white",
                  command=self.remove_item).pack(side=tk.LEFT, padx=10)

        # ---------------------------------------------------------------
        # แสดงราคารวม + VAT แบบ Real-time
        #
        # subtotal = ราคารวมก่อน VAT
        # vat      = 7% ของ subtotal
        # total    = subtotal + vat
        #
        # ใช้ StringVar เพื่อให้ refresh ได้โดยง่าย
        # ---------------------------------------------------------------
        self.subtotal_var = tk.StringVar()
        self.vat_var = tk.StringVar()
        self.total_var = tk.StringVar()

        price_frame = tk.Frame(frame)
        price_frame.pack(anchor="e", pady=10)

        tk.Label(price_frame, text="ราคารวมก่อน VAT:",
                 font=("Arial", 16)).grid(row=0, column=0, sticky="e")
        tk.Label(price_frame, textvariable=self.subtotal_var,
                 font=("Arial", 16, "bold")).grid(row=0, column=1, sticky="e")

        tk.Label(price_frame, text="VAT 7%:",
                 font=("Arial", 16)).grid(row=1, column=0, sticky="e")
        tk.Label(price_frame, textvariable=self.vat_var,
                 font=("Arial", 16, "bold")).grid(row=1, column=1, sticky="e")

        tk.Label(price_frame, text="ยอดรวมสุทธิ:",
                 font=("Arial", 18, "bold")).grid(row=2, column=0, sticky="e")
        tk.Label(price_frame, textvariable=self.total_var,
                 font=("Arial", 18, "bold"), fg="blue").grid(row=2, column=1, sticky="e")

        # ---------------------------------------------------------------
        # ตัวเลือก "วิธีชำระเงิน"
        #   - เงินสด  → ให้ผู้ใช้ใส่จำนวนเงินที่จ่าย
        #   - QR Code → ไม่ต้องกรอกเงิน
        # ---------------------------------------------------------------
        pay_frame = tk.Frame(frame)
        pay_frame.pack(anchor="e", pady=20)

        tk.Label(pay_frame, text="วิธีชำระเงิน:",
                 font=("Arial", 16)).grid(row=0, column=0, padx=5)

        self.method = tk.StringVar(value="เงินสด")

        tk.Radiobutton(pay_frame, text="เงินสด",
                       font=("Arial", 14),
                       variable=self.method, value="เงินสด",
                       command=self.toggle_paid_field).grid(row=0, column=1)

        tk.Radiobutton(pay_frame, text="QR Code",
                       font=("Arial", 14),
                       variable=self.method, value="QR",
                       command=self.toggle_paid_field).grid(row=0, column=2)

        # ช่องกรอก "เงินที่ลูกค้าจ่าย"
        tk.Label(pay_frame, text="จำนวนเงินที่ลูกค้าชำระ:",
                 font=("Arial", 14)).grid(row=1, column=0, padx=5)

        self.entry_paid = tk.Entry(pay_frame, font=("Arial", 14), width=15)
        self.entry_paid.grid(row=1, column=1, pady=8)

        # ---------------------------------------------------------------
        # แสดงรูป QR Code ที่มุมขวาล่าง (ถ้ามีไฟล์)
        # ---------------------------------------------------------------
        qr_frame = tk.Frame(frame)
        qr_frame.pack(anchor="se", pady=20, fill=tk.X)

        self.qr_label = tk.Label(qr_frame)
        self.qr_label.pack(side=tk.RIGHT)

        qr_path = "qr.png"  # เซฟวางไฟล์ qr.png ในโฟลเดอร์ได้เลย
        if os.path.exists(qr_path):
            img = Image.open(qr_path).resize((180, 180))
            self.qr_img = ImageTk.PhotoImage(img)
            self.qr_label.config(image=self.qr_img)

        # ---------------------------------------------------------------
        # ปุ่มสุดท้าย: ชำระเงิน
        # จะเปิด ReceiptWindow พร้อมข้อมูลทั้งหมด
        # ---------------------------------------------------------------
        tk.Button(frame, text="ชำระเงิน", font=("Arial", 18, "bold"),
                  bg="#4CAF50", fg="white",
                  command=self.checkout).pack(pady=20)

        # โหลดข้อมูลเข้าตารางตะกร้า + คำนวณยอดรวม
        self.refresh_cart()


    # ================================================================
    # ฟังก์ชันควบคุมตะกร้า
    # ================================================================

    def refresh_cart(self):
        """รีเฟรชข้อมูลตะกร้า → แสดงใหม่ใน Treeview + อัปเดตราคาทั้งหมด"""
        # ล้างข้อมูลตารางก่อน
        for r in self.tree.get_children():
            self.tree.delete(r)

        subtotal = 0

        # เติมข้อมูลใหม่ลงในตาราง
        for pid, item in self.cart.items():
            sub = item["price"] * item["qty"]
            subtotal += sub
            self.tree.insert("", tk.END, values=(
                item["name"],
                item["qty"],
                f"{item['price']:,.2f}",
                f"{sub:,.2f}"
            ))

        # เลขรวมก่อน VAT
        self.subtotal_var.set(f"{subtotal:,.2f} บาท")

        vat = subtotal * 0.07
        self.vat_var.set(f"{vat:,.2f} บาท")

        total = subtotal + vat
        self.total_var.set(f"{total:,.2f} บาท")

        # เก็บตัวเลขให้ใช้ใน receipt
        self._subtotal = subtotal
        self._vat = vat
        self._total = total


    def increase_qty(self):
        """เพิ่มจำนวนสินค้าที่เลือกในตะกร้า"""
        sel = self.tree.selection()
        if not sel:
            return
        
        name = self.tree.item(sel[0])["values"][0]

        # หา product_id ตามชื่อ
        for pid, item in self.cart.items():
            if item["name"] == name:
                item["qty"] += 1
                break

        self.refresh_cart()


    def decrease_qty(self):
        """ลดจำนวนสินค้า ถ้าจำนวน = 1 → ลบออก"""
        sel = self.tree.selection()
        if not sel:
            return
        
        name = self.tree.item(sel[0])["values"][0]

        for pid, item in list(self.cart.items()):
            if item["name"] == name:
                if item["qty"] > 1:
                    item["qty"] -= 1
                else:
                    del self.cart[pid]
                break

        self.refresh_cart()


    def remove_item(self):
        """ลบสินค้าที่เลือกออกจากตะกร้า"""
        sel = self.tree.selection()
        if not sel:
            return
        
        name = self.tree.item(sel[0])["values"][0]

        for pid in list(self.cart.keys()):
            if self.cart[pid]["name"] == name:
                del self.cart[pid]
                break

        self.refresh_cart()


    # ---------------------------------------------------------------
    # เปิด/ปิดช่องกรอกเงิน เมื่อสลับวิธีชำระเงิน
    # ---------------------------------------------------------------
    def toggle_paid_field(self):
        if self.method.get() == "เงินสด":
            self.entry_paid.config(state="normal")
        else:
            self.entry_paid.delete(0, tk.END)
            self.entry_paid.config(state="disabled")


    # ---------------------------------------------------------------
    # เริ่มกระบวนการชำระเงิน → เปิด ReceiptWindow
    # ---------------------------------------------------------------
    def checkout(self):
        # หากไม่เลือกตะกร้า → หยุด
        if not self.cart:
            messagebox.showwarning("แจ้งเตือน", "ตะกร้าสินค้าว่าง")
            return

        method = self.method.get()
        paid_amount = 0

        # ถ้าชำระเงินสด ต้องกรอกจำนวนเงิน
        if method == "เงินสด":
            try:
                paid_amount = float(self.entry_paid.get())
            except:
                messagebox.showerror("ผิดพลาด", "กรุณากรอกจำนวนเงินที่ลูกค้าชำระ")
                return

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # เปิดหน้าต่างใบเสร็จ (ReceiptWindow)
        ReceiptWindow(self.app.root, self.app.username, self.app.cart,
                      self._subtotal, self._vat, self._total,
                      method, now, paid_amount)
# ----------------------------------------------------------------------
# ReceiptWindow
# หน้าต่างใบเสร็จ — แสดงผลสรุปการซื้อสินค้า
#
# ฟีเจอร์:
#   ✓ แสดงข้อมูลร้านค้า / ผู้ซื้อ / วันที่ / วิธีชำระเงิน
#   ✓ แสดงรายการสินค้า (ชื่อ, จำนวน, ราคา/ชิ้น, รวม)
#   ✓ คำนวณยอดรวมก่อน VAT / VAT 7% / ยอดสุทธิ
#   ✓ คำนวณเงินทอน (เฉพาะชำระเงินสด)
#   ✓ บันทึกประวัติการขายลง database
#   ✓ สร้าง PDF ใบเสร็จและเปิดอัตโนมัติ
# ----------------------------------------------------------------------
class ReceiptWindow:
    def __init__(self, root, username, cart, subtotal, vat, total, method, datetime_str, paid_amount):
        self.root = root
        self.username = username
        self.cart = cart
        self.subtotal = subtotal
        self.vat = vat
        self.total = total
        self.method = method
        self.datetime_str = datetime_str
        self.paid_amount = paid_amount

        # คำนวณเงินทอน (เฉพาะกรณีเงินสด)
        if method == "เงินสด":
            self.change = paid_amount - total
        else:
            self.change = 0  # QR ไม่มีเงินทอน

        # สร้างหน้าต่างใบเสร็จ
        self.top = tk.Toplevel(self.root)
        self.top.title("ใบเสร็จรับเงิน")
        self.top.state("zoomed")

        frame = tk.Frame(self.top, padx=30, pady=30)
        frame.pack(fill=tk.BOTH, expand=True)

        # ---------------------------------------------------------------
        # ส่วนหัวใบเสร็จ - จัดไว้ตรงกลางแบบใบจริง
        # ---------------------------------------------------------------
        title = tk.Label(frame, text="ใบเสร็จรับเงิน (RECEIPT)",
                         font=("Arial", 28, "bold"))
        title.pack(pady=10)

        tk.Label(frame, text="SolarTech Store", font=("Arial", 20, "bold")).pack()
        tk.Label(frame, text="TAX ID: 1234567890123", font=("Arial", 14)).pack()
        tk.Label(frame, text=f"วันที่: {datetime_str}", font=("Arial", 14)).pack()
        tk.Label(frame, text=f"ลูกค้า: {username}", font=("Arial", 14)).pack()
        tk.Label(frame, text=f"วิธีชำระเงิน: {method}", font=("Arial", 14)).pack()

        tk.Label(frame, text="-" * 60, font=("Arial", 14)).pack(pady=10)

        # ---------------------------------------------------------------
        # ตารางรายการสินค้า
        # ---------------------------------------------------------------
        header = f"{'สินค้า':<22}{'จำนวน':>6}{'ราคา/ชิ้น':>12}{'รวม':>12}"
        tk.Label(frame, text=header, font=("Arial", 16, "bold")).pack(anchor="center")

        for pid, item in cart.items():
            line = f"{item['name']:<22}{item['qty']:>6}{item['price']:>12,.2f}{(item['price'] * item['qty']):>12,.2f}"
            tk.Label(frame, text=line, font=("Arial", 14)).pack(anchor="center")

        tk.Label(frame, text="-" * 60, font=("Arial", 14)).pack(pady=10)

        # ---------------------------------------------------------------
        # สรุปรายการราคา
        # ---------------------------------------------------------------
        tk.Label(frame, text=f"ราคารวมก่อน VAT: {subtotal:,.2f} บาท",
                 font=("Arial", 16)).pack(anchor="e")

        tk.Label(frame, text=f"VAT 7%: {vat:,.2f} บาท",
                 font=("Arial", 16)).pack(anchor="e")

        tk.Label(frame, text=f"ยอดรวมสุทธิ: {total:,.2f} บาท",
                 font=("Arial", 18, "bold"), fg="blue").pack(anchor="e", pady=5)

        # ---------------------------------------------------------------
        # เงินที่จ่าย + เงินทอน
        # ---------------------------------------------------------------
        if method == "เงินสด":
            tk.Label(frame, text=f"จำนวนเงินที่ลูกค้าชำระ: {paid_amount:,.2f} บาท",
                     font=("Arial", 16)).pack(anchor="e")
            tk.Label(frame, text=f"เงินทอน: {self.change:,.2f} บาท",
                     font=("Arial", 16, "bold"), fg="green").pack(anchor="e", pady=5)

        tk.Label(frame, text="-" * 60, font=("Arial", 14)).pack(pady=10)
        tk.Label(frame, text="ขอบคุณที่อุดหนุน SolarTech Store",
                 font=("Arial", 16, "bold")).pack(pady=10)

        # ---------------------------------------------------------------
        # ปุ่มบันทึก PDF + ปิดหน้าต่าง
        # ---------------------------------------------------------------
        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="บันทึกใบเสร็จเป็น PDF",
                  font=("Arial", 16), bg="#4CAF50", fg="white",
                  command=self.save_pdf).pack(side=tk.LEFT, padx=20)

        tk.Button(btn_frame, text="ปิดใบเสร็จ",
                  font=("Arial", 16),
                  command=self.top.destroy).pack(side=tk.LEFT, padx=20)

        # ---------------------------------------------------------------
        # บันทึกลงฐานข้อมูลทันที
        # ---------------------------------------------------------------
        self.save_to_database()



    # ----------------------------------------------------------------------
    # บันทึกข้อมูลการขายลงฐานข้อมูล SQLite
    #
    # ตาราง sales:
    #   id | username | datetime | subtotal | vat | total | method | paid | change
    #
    # ตาราง sale_items:
    #   id | sale_id | product_id | qty | price | total_price
    #
    # ----------------------------------------------------------------------
    def save_to_database(self):
        conn = get_db_connection()
        cur = conn.cursor()

        # บันทึกหัวรายการขาย
        cur.execute("""
            INSERT INTO sales (username, datetime, subtotal, vat, total, method, paid, change)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (self.username, self.datetime_str, self.subtotal,
              self.vat, self.total, self.method,
              self.paid_amount, self.change))

        sale_id = cur.lastrowid  # ใช้เป็นรหัสใบเสร็จ

        # บันทึกรายการสินค้าของใบเสร็จ
        for pid, item in self.cart.items():
            total_price = item["price"] * item["qty"]
            cur.execute("""
                INSERT INTO sale_items (sale_id, product_id, qty, price, total_price)
                VALUES (?, ?, ?, ?, ?)
            """, (sale_id, pid, item["qty"], item["price"], total_price))

            # อัปเดตสต็อกสินค้า
            cur.execute("""
                UPDATE products SET stock = stock - ?
                WHERE id = ?
            """, (item["qty"], pid))

        conn.commit()
        conn.close()
    # ----------------------------------------------------------------------
    # save_pdf()
    # บันทึกใบเสร็จเป็น PDF พร้อมฟอนต์ภาษาไทย และเปิดไฟล์อัตโนมัติ
    # ----------------------------------------------------------------------
    def save_pdf(self):
        # ตรวจสอบฟอนต์ไทย หากไม่มีจะสร้างขึ้น
        font_path = "THSarabunNew.ttf"
        if not os.path.exists(font_path):
            messagebox.showerror("ผิดพลาด", "ไม่พบฟอนต์ THSarabunNew.ttf")
            return

        pdf = FPDF()
        pdf.add_page()

        # ลงทะเบียนฟอนต์ไทย
        pdf.add_font("THSarabunNew", "", font_path, uni=True)
        pdf.set_font("THSarabunNew", size=18)

        # ชื่อไฟล์ที่จะบันทึก
        filename = f"receipt_{self.username}_{self.datetime_str.replace(':','-').replace(' ','_')}.pdf"

        # ----------------HEADER----------------
        pdf.cell(0, 12, "ใบเสร็จรับเงิน (Receipt)", align="C", ln=True)
        pdf.cell(0, 8, "SolarTech Store", align="C", ln=True)
        pdf.cell(0, 8, "TAX ID: 1234567890123", align="C", ln=True)
        pdf.ln(4)

        pdf.set_font("THSarabunNew", size=16)
        pdf.cell(0, 8, f"วันที่: {self.datetime_str}", ln=True)
        pdf.cell(0, 8, f"ลูกค้า: {self.username}", ln=True)
        pdf.cell(0, 8, f"วิธีชำระเงิน: {self.method}", ln=True)

        pdf.ln(4)
        pdf.cell(0, 6, "-" * 60, align="C", ln=True)

        # ----------------ITEM LIST----------------
        pdf.set_font("THSarabunNew", size=16)
        pdf.cell(0, 10, "สินค้า                     จำนวน    ราคา/ชิ้น     รวม", ln=True)

        for pid, item in self.cart.items():
            line = f"{item['name']:<20}{item['qty']:>6}{item['price']:>12,.2f}{(item['price']*item['qty']):>12,.2f}"
            pdf.cell(0, 8, line, ln=True)

        pdf.cell(0, 6, "-" * 60, align="C", ln=True)

        # ----------------PRICE SUMMARY----------------
        pdf.cell(0, 10, f"ราคารวมก่อน VAT: {self.subtotal:,.2f} บาท", ln=True)
        pdf.cell(0, 10, f"VAT 7%: {self.vat:,.2f} บาท", ln=True)
        pdf.set_font("THSarabunNew", size=18)
        pdf.cell(0, 12, f"ยอดรวมสุทธิ: {self.total:,.2f} บาท", ln=True)

        if self.method == "เงินสด":
            pdf.cell(0, 10, f"จำนวนเงินที่ลูกค้าชำระ: {self.paid_amount:,.2f} บาท", ln=True)
            pdf.cell(0, 10, f"เงินทอน: {self.change:,.2f} บาท", ln=True)

        pdf.ln(4)
        pdf.cell(0, 8, "-" * 60, align="C", ln=True)
        pdf.cell(0, 10, "ขอบคุณที่อุดหนุนสินค้ากับเรา SolarTech Store", align="C", ln=True)

        # ----------------SAVE FILE----------------
        pdf.output(filename)

        # เปิดไฟล์ PDF อัตโนมัติ
        os.startfile(filename)

        messagebox.showinfo("สำเร็จ", f"บันทึก PDF แล้ว: {filename}")
    # ---------------------------------------------------------------
    # ฟังก์ชันออกจากระบบ
    # ---------------------------------------------------------------
    def logout(self):
        """ออกจากระบบ → ปิดหน้าร้าน → กลับไปหน้า Login"""
        self.root.destroy()  # ปิดหน้าร้านหลัก
        messagebox.showinfo("ออกจากระบบ", "ออกจากระบบเรียบร้อยแล้ว")