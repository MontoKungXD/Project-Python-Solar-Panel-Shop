import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from tkcalendar import DateEntry  
from fpdf import FPDF  # ใช้ fpdf (รองรับการใส่ฟอนต์ไทยแบบ uni=True)

# ----- ค่าคงที่ -----
DB_PATH = "store.db"         # ฐานข้อมูล (ใช้ร่วมกับไฟล์อื่น)
STORE_NAME = "SolarTech Store"  # ชื่อร้านที่จะแสดงใน PDF

# ---------------------------
# Helper: เชื่อมต่อ DB
# ---------------------------
def get_db_connection():
    """คืน connection ไปยังไฟล์ SQLite"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------
# AdminApp: หน้าหลักของผู้ดูแล
# ---------------------------
class AdminApp:
    def __init__(self, root):
        """สร้าง GUI หลักของผู้ดูแลร้าน"""
        self.root = root
        self.root.title("Admin - " + STORE_NAME)
        self.root.state("zoomed")

        # top frame: ปุ่มหลัก
        top = tk.Frame(self.root, pady=10)
        top.pack(fill=tk.X)

        tk.Label(top, text=STORE_NAME + " - Admin Panel",
                 font=("Arial", 24, "bold")).pack(side=tk.LEFT, padx=20)

        # ปุ่มจัดการต่างๆ
        btn_frame = tk.Frame(top)
        btn_frame.pack(side=tk.RIGHT, padx=20)

        tk.Button(btn_frame, text="จัดการสินค้า", width=16, height=2,
                  command=self.open_manage_products, bg="#4CAF50", fg="white",
                  font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=8)

        tk.Button(btn_frame, text="ประวัติการขาย", width=16, height=2,
                  command=self.open_sales_history, bg="#2196F3", fg="white",
                  font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=8)

        tk.Button(btn_frame, text="สรุปยอดขาย", width=16, height=2,
                  command=self.open_sales_summary, bg="#FF9800", fg="white",
                  font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=8)

        # Main area: แสดงรายการสินค้าสั้น ๆ (ชื่อ + ราคา + ปุ่ม)
        main = tk.Frame(self.root, padx=20, pady=10)
        main.pack(fill=tk.BOTH, expand=True)

        left = tk.Frame(main, width=250)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0,10))

        tk.Label(left, text="หมวดหมู่สินค้า", font=("Arial", 14, "bold")).pack(anchor="nw")
        # ปุ่มตัวกรองหมวดหมู่ (ตัวอย่าง fixed) -> สามารถดึงหมวดหมู่จาก DB เพิ่มได้
        self.cat_listbox = tk.Listbox(left, height=10, font=("Arial", 12))
        self.cat_listbox.pack(fill=tk.X, pady=10)
        self.cat_listbox.insert(tk.END, "ทั้งหมด")
        self.cat_listbox.insert(tk.END, "แผงโซล่าเซล")
        self.cat_listbox.insert(tk.END, "อุปกรณ์อื่นๆ")
        self.cat_listbox.bind("<<ListboxSelect>>", lambda e: self.load_products())

        # ปุ่มไปหน้าจัดการสินค้าเต็ม
        tk.Button(left, text="หน้าแก้ไขสินค้าขั้นสูง", command=self.open_manage_products,
                  font=("Arial", 12)).pack(pady=10, fill=tk.X)

        # ขวา: แสดงสินค้าเป็นตาราง (ชื่อ + ราคา + ปุ่มเพิ่มตะกร้าไม่ได้ที่นี่)
        right = tk.Frame(main)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(right, text="สินค้าที่มีในร้าน (ชื่อ + ราคา)", font=("Arial", 16, "bold")).pack(anchor="nw")

        # treeview แสดงสินค้า
        cols = ("id", "name", "price", "stock")
        self.tree = ttk.Treeview(right, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
        self.tree.column("id", width=60, anchor="center")
        self.tree.column("name", width=400, anchor="w")
        self.tree.column("price", width=120, anchor="e")
        self.tree.column("stock", width=100, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, pady=10)

        # ปุ่ม refresh / เปิดหน้าจัดการสินค้าแบบ pop-up
        bottom = tk.Frame(self.root, pady=10)
        bottom.pack(fill=tk.X)
        tk.Button(bottom, text="รีเฟรชรายการสินค้า", command=self.load_products,
                  bg="#607D8B", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=10)
        tk.Button(bottom, text="เพิ่มสินค้าใหม่", command=self.open_product_form_add,
                  bg="#4CAF50", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=10)

        # เริ่มโหลดสินค้า
        self.load_products()

    def load_products(self):
        """โหลดสินค้าโดยรวมจาก DB แล้วแสดงใน Treeview"""
        # อ่านค่า filter หมวดหมู่จาก listbox (ถ้าเลือก 'ทั้งหมด' ให้ไม่กรอง)
        sel = self.cat_listbox.curselection()
        category = None
        if sel:
            val = self.cat_listbox.get(sel[0])
            if val != "ทั้งหมด":
                category = val

        conn = get_db_connection()
        cur = conn.cursor()
        if category:
            cur.execute("SELECT id, name, price, stock FROM products WHERE category=?", (category,))
        else:
            cur.execute("SELECT id, name, price, stock FROM products")
        rows = cur.fetchall()
        conn.close()

        # เคลียร์ tree แล้วเติมข้อมูลใหม่
        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in rows:
            self.tree.insert("", tk.END, values=(row["id"], row["name"], f"{row['price']:,.2f}", row["stock"]))

    # -------------------------
    # หน้าจัดการสินค้า (เต็มรูปแบบ)
    # -------------------------
    def open_manage_products(self):
        ManageProductsWindow(self.root, self)

    def open_product_form_add(self):
        ProductFormWindow(self.root, self, mode="add")

    # -------------------------
    # หน้าประวัติการขาย (list ของ sale + ปุ่มดูรายละเอียด)
    # -------------------------
    def open_sales_history(self):
        SalesHistoryWindow(self.root)

    # -------------------------
    # หน้าสรุปยอดขายรายวัน/เดือน/ปี
    # -------------------------
    def open_sales_summary(self):
        SalesSummaryWindow(self.root)


# ---------------------------
# ManageProductsWindow: จัดการสินค้า (เพิ่ม/แก้ไข/ลบ)
# ---------------------------
class ManageProductsWindow:
    def __init__(self, master, app: AdminApp):
        """หน้าจอแสดงตารางสินค้า พร้อมปุ่มเพิ่ม แก้ไข ลบ"""
        self.app = app
        self.top = tk.Toplevel(master)
        self.top.title("จัดการสินค้า")
        self.top.state("zoomed")

        frame = tk.Frame(self.top, padx=20, pady=20)
        frame.pack(fill=tk.BOTH, expand=True)

        # ตารางสินค้า
        cols = ("id", "name", "price", "category", "stock")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
        self.tree.column("id", width=60, anchor="center")
        self.tree.column("name", width=300, anchor="w")
        self.tree.column("price", width=120, anchor="e")
        self.tree.column("category", width=150, anchor="center")
        self.tree.column("stock", width=100, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)

        # ปุ่มควบคุม
        ctrl = tk.Frame(self.top, pady=10)
        ctrl.pack(fill=tk.X)
        tk.Button(ctrl, text="เพิ่มสินค้า", command=lambda: ProductFormWindow(self.top, self, mode="add"),
                  bg="#4CAF50", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=8)
        tk.Button(ctrl, text="แก้ไขสินค้า", command=self.edit_product,
                  bg="#2196F3", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=8)
        tk.Button(ctrl, text="ลบสินค้า", command=self.delete_product,
                  bg="#f44336", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=8)
        tk.Button(ctrl, text="รีเฟรช", command=self.load_products,
                  bg="#607D8B", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=8)

        self.load_products()

    def load_products(self):
        """โหลดสินค้าแล้วแสดงในตารางของหน้าจัดการ"""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, name, price, category, stock FROM products")
        rows = cur.fetchall()
        conn.close()

        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in rows:
            self.tree.insert("", tk.END, values=(row["id"], row["name"], f"{row['price']:,.2f}", row["category"], row["stock"]))

    def edit_product(self):
        """เปิดหน้าฟอร์มพร้อมข้อมูลสินค้าเพื่อแก้ไข"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกสินค้าที่ต้องการแก้ไข")
            return
        item = self.tree.item(sel[0])["values"]
        pid = item[0]
        ProductFormWindow(self.top, self, mode="edit", product_id=pid)

    def delete_product(self):
        """ลบสินค้าที่เลือกออกจากฐานข้อมูล"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกสินค้าที่ต้องการลบ")
            return
        item = self.tree.item(sel[0])["values"]
        pid = item[0]
        if messagebox.askyesno("ยืนยัน", "คุณต้องการลบสินค้านี้ใช่หรือไม่?"):
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("DELETE FROM products WHERE id=?", (pid,))
            conn.commit()
            conn.close()
            messagebox.showinfo("สำเร็จ", "ลบสินค้าเรียบร้อย")
            self.load_products()
            # ถ้ามีหน้าหลักให้รีเฟรชด้วย
            try:
                self.app.load_products()
            except Exception:
                pass


# ---------------------------
# ProductFormWindow: ฟอร์มเพิ่ม/แก้ไขสินค้า
# ---------------------------
class ProductFormWindow:
    def __init__(self, master, parent_window, mode="add", product_id=None):
        """
        ฟอร์มสำหรับเพิ่ม/แก้ไขสินค้า
        mode: "add" หรือ "edit"
        product_id: ถ้า edit ให้ส่ง id ของสินค้า
        """
        self.parent_window = parent_window
        self.mode = mode
        self.product_id = product_id

        self.top = tk.Toplevel(master)
        self.top.title("ฟอร์มสินค้า")
        self.top.geometry("700x420")

        frame = tk.Frame(self.top, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        # ฟิลด์กรอกข้อมูล
        tk.Label(frame, text="ชื่อสินค้า:", font=("Arial", 12)).grid(row=0, column=0, sticky="w")
        self.entry_name = tk.Entry(frame, font=("Arial", 12), width=40)
        self.entry_name.grid(row=0, column=1, pady=6)

        tk.Label(frame, text="ราคา:", font=("Arial", 12)).grid(row=1, column=0, sticky="w")
        self.entry_price = tk.Entry(frame, font=("Arial", 12), width=20)
        self.entry_price.grid(row=1, column=1, pady=6, sticky="w")

        tk.Label(frame, text="หมวดหมู่:", font=("Arial", 12)).grid(row=2, column=0, sticky="w")
        self.entry_category = tk.Entry(frame, font=("Arial", 12), width=30)
        self.entry_category.grid(row=2, column=1, pady=6, sticky="w")

        tk.Label(frame, text="จำนวนในสต็อก:", font=("Arial", 12)).grid(row=3, column=0, sticky="w")
        self.entry_stock = tk.Entry(frame, font=("Arial", 12), width=20)
        self.entry_stock.grid(row=3, column=1, pady=6, sticky="w")

        tk.Label(frame, text="รายละเอียด:", font=("Arial", 12)).grid(row=4, column=0, sticky="nw")
        self.text_desc = tk.Text(frame, width=50, height=6, font=("Arial", 12))
        self.text_desc.grid(row=4, column=1, pady=6, sticky="w")

        # ปุ่มเลือกรูป (จะเก็บเป็น path เท่านั้น) — ถ้าต้องการแสดงรูปใน GUI เพิ่มโค้ดได้
        tk.Button(frame, text="เลือกรูปภาพ (ทางเลือก)", command=self.choose_image,
                  font=("Arial", 12)).grid(row=5, column=1, sticky="w", pady=6)

        # ปุ่มบันทึก
        tk.Button(frame, text="บันทึก", bg="#4CAF50", fg="white", font=("Arial", 12),
                  command=self.save_product).grid(row=6, column=1, sticky="e", pady=10)

        # ถ้าเป็น edit ให้โหลดข้อมูลเดิมมาแสดง
        if self.mode == "edit" and self.product_id:
            self.load_product()

    def choose_image(self):
        """เลือกไฟล์รูปจากเครื่อง (เอา path เก็บเก็บ)"""
        path = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.gif"), ("All files", "*.*")])
        if path:
            self.image_path = path
            messagebox.showinfo("เลือกภาพ", "เลือกภาพสำเร็จ (จะเก็บ path ไว้)")

    def load_product(self):
        """โหลดข้อมูลสินค้าเพื่อแก้ไข"""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM products WHERE id=?", (self.product_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            self.entry_name.insert(0, row["name"])
            self.entry_price.insert(0, str(row["price"]))
            self.entry_category.insert(0, row["category"])
            self.entry_stock.insert(0, str(row["stock"]))
            if row["description"]:
                self.text_desc.insert("1.0", row["description"])
            self.image_path = row["image"] if row["image"] else None

    def save_product(self):
        """บันทึกข้อมูลสินค้า (เพิ่มหรือแก้ไข)"""
        name = self.entry_name.get().strip()
        try:
            price = float(self.entry_price.get())
        except Exception:
            messagebox.showwarning("ข้อมูลผิดพลาด", "กรุณากรอกราคาที่เป็นตัวเลข")
            return
        category = self.entry_category.get().strip() or "อื่นๆ"
        try:
            stock = int(self.entry_stock.get())
        except Exception:
            stock = 0
        description = self.text_desc.get("1.0", tk.END).strip()
        image = getattr(self, "image_path", None)

        conn = get_db_connection()
        cur = conn.cursor()
        if self.mode == "add":
            cur.execute("INSERT INTO products (name, price, category, description, image, stock) VALUES (?, ?, ?, ?, ?, ?)",
                        (name, price, category, description, image, stock))
        else:
            cur.execute("UPDATE products SET name=?, price=?, category=?, description=?, image=?, stock=? WHERE id=?",
                        (name, price, category, description, image, stock, self.product_id))
        conn.commit()
        conn.close()
        messagebox.showinfo("สำเร็จ", "บันทึกข้อมูลสินค้าเรียบร้อย")
        # รีเฟรชตารางของ parent
        try:
            self.parent_window.load_products()
        except Exception:
            pass
        self.top.destroy()


# ---------------------------
# SalesHistoryWindow: แสดงประวัติการขาย
# ---------------------------
class SalesHistoryWindow:
    def __init__(self, master):
        """แสดงตาราง sales + ปุ่มดูรายละเอียดแต่ละรายการ"""
        self.top = tk.Toplevel(master)
        self.top.title("ประวัติการขาย")
        self.top.state("zoomed")

        frame = tk.Frame(self.top, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        # ตารางสรุปการขาย
        cols = ("sale_id", "username", "total", "method", "datetime")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)

        # ปุ่มดูรายละเอียด
        ctrl = tk.Frame(self.top, pady=10)
        ctrl.pack(fill=tk.X)
        tk.Button(ctrl, text="รีเฟรช", command=self.load_sales).pack(side=tk.LEFT, padx=6)
        tk.Button(ctrl, text="ดูรายละเอียด", command=self.open_sale_detail).pack(side=tk.LEFT, padx=6)
        tk.Button(ctrl, text="บันทึกใบเสร็จ (PDF)", command=self.save_selected_receipt).pack(side=tk.LEFT, padx=6)

        self.load_sales()

    def load_sales(self):
        """โหลดข้อมูล sales จาก DB แล้วแสดงในตาราง"""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, total, method, datetime FROM sales ORDER BY datetime DESC")
        rows = cur.fetchall()
        conn.close()

        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in rows:
            self.tree.insert("", tk.END, values=(row["id"], row["username"], f"{row['total']:,.2f}", row["method"], row["datetime"]))

    def open_sale_detail(self):
        """เปิดหน้ารายละเอียดการขาย (ต้องเลือกแถวก่อน)"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกการขายที่ต้องการดูรายละเอียด")
            return
        sale_id = self.tree.item(sel[0])["values"][0]
        # เปิดหน้ารายละเอียดโดยส่ง sale_id
        SaleDetailWindow(self.top, sale_id)

    def save_selected_receipt(self):
        """บันทึกใบเสร็จของรายการที่เลือกเป็น PDF (เรียก save_pdf ของ SaleDetailWindow)"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกการขายที่ต้องการบันทึก")
            return
        sale_id = self.tree.item(sel[0])["values"][0]

        # อ่านรายการขายจาก DB
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT username, total, method, datetime FROM sales WHERE id=?", (sale_id,))
        sale = cur.fetchone()
        cur.execute("SELECT product_name, qty, price, subtotal FROM sale_items WHERE sale_id=?", (sale_id,))
        items = cur.fetchall()
        conn.close()

        if not sale:
            messagebox.showerror("ผิดพลาด", "ไม่พบการขายนี้")
            return

        # เตรียม rows เพื่อส่งให้ save_pdf (list of tuples)
        rows = [(it["product_name"], it["qty"], it["price"], it["subtotal"]) for it in items]
        subtotal = sum(it["subtotal"] for it in items)
        vat = subtotal * 0.07
        total = sale["total"]
        method = sale["method"]
        username = sale["username"]
        datetime_str = sale["datetime"]
        paid_amount = total  # ข้อมูลการชำระจริงอาจถูกบันทึกแยก ถ้าไม่มีให้สมมติเท่ากับ total

        # เรียกฟังก์ชัน save_pdf ใน SaleDetailWindow แบบชั่วคราว
        sdw = SaleDetailWindow(self.top, sale_id, readonly=True)
        sdw.save_pdf(username, rows, subtotal, vat, total, method, datetime_str, paid_amount)
        sdw.top.destroy()  # ปิดหน้ารายละเอียดที่เปิดชั่วคราว

# ---------------------------
# SaleDetailWindow: แสดงรายละเอียดใบเสร็จ (และบันทึก PDF)
# ---------------------------
class SaleDetailWindow:
    def __init__(self, master, sale_id, readonly=False):
        """
        แสดงรายละเอียดการขาย (รายการสินค้า) และมีปุ่มบันทึก PDF
        readonly: ถ้า True จะปิดการแก้ไข (ใช้เวลาเรียกจาก SalesHistoryWindow เพื่อบันทึก PDF)
        """
        self.sale_id = sale_id
        self.top = tk.Toplevel(master)
        self.top.title(f"รายละเอียดการขาย #{sale_id}")
        self.top.geometry("800x600")

        frame = tk.Frame(self.top, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        # หัวข้อมูล basic
        self.lbl_info = tk.Label(frame, text="ข้อมูลการขาย", font=("Arial", 16, "bold"))
        self.lbl_info.pack(anchor="w")

        # treeview แสดงรายการสินค้าในใบเสร็จ
        cols = ("สินค้า", "จำนวน", "ราคา", "รวม")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c)
        self.tree.column("สินค้า", width=300, anchor="w")
        self.tree.column("จำนวน", width=80, anchor="center")
        self.tree.column("ราคา", width=120, anchor="e")
        self.tree.column("รวม", width=120, anchor="e")
        self.tree.pack(fill=tk.BOTH, expand=True, pady=6)

        # ดึงข้อมูลจาก DB และเติมลง treeview + แสดงยอด
        self.load_sale()

        # ปุ่มบันทึก PDF และปิด
        ctrl = tk.Frame(self.top, pady=8)
        ctrl.pack(fill=tk.X)
        tk.Button(ctrl, text="บันทึกใบเสร็จเป็น PDF", bg="#2196F3", fg="white",
                  command=lambda: self.save_pdf(self.username, self.rows, self.subtotal, self.vat, self.total, self.method, self.datetime_str, self.paid_amount),
                  font=("Arial", 12)).pack(side=tk.LEFT, padx=6)
        tk.Button(ctrl, text="ปิด", command=self.top.destroy, font=("Arial", 12)).pack(side=tk.RIGHT, padx=6)

    def load_sale(self):
        """อ่านข้อมูลการขายจาก DB และเติมลง treeview"""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT username, total, method, datetime FROM sales WHERE id=?", (self.sale_id,))
        sale = cur.fetchone()
        cur.execute("SELECT product_name, qty, price, subtotal FROM sale_items WHERE sale_id=?", (self.sale_id,))
        items = cur.fetchall()
        conn.close()

        if not sale:
            messagebox.showerror("ผิดพลาด", "ไม่พบข้อมูลการขาย")
            self.top.destroy()
            return

        # เก็บข้อมูลไว้เป็น attribute เพื่อใช้งานต่อ
        self.username = sale["username"]
        self.total = sale["total"]
        self.method = sale["method"]
        self.datetime_str = sale["datetime"]

        # เตรียม rows (list of tuples) และคำนวณ subtotal
        self.rows = []
        self.subtotal = 0.0
        for it in items:
            name = it["product_name"]
            qty = it["qty"]
            price = it["price"]
            sub = it["subtotal"]
            self.rows.append((name, qty, price, sub))
            self.subtotal += sub

        self.vat = self.subtotal * 0.07  # VAT 7%
        # กำหนด paid_amount ถ้าจำไม่ได้ให้เท่ากับ total
        self.paid_amount = self.total

        # เติมข้อมูลลง treeview
        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in self.rows:
            self.tree.insert("", tk.END, values=(row[0], row[1], f"{row[2]:,.2f}", f"{row[3]:,.2f}"))

    # ====== ฟังก์ชันสำคัญ: บันทึกใบเสร็จเป็น PDF ======
    def save_pdf(self, username, rows, subtotal, vat, total, method, datetime_str, paid_amount):
        """
        สร้าง PDF ใบเสร็จรูปแบบเดียวกับ shop_user.py
        - username: ชื่อลูกค้า
        - rows: list of tuples (name, qty, price, subtotal)
        - subtotal, vat, total, method, datetime_str, paid_amount: ตัวเลข/สตริงที่ต้องการแสดง
        """
        # import ภายในฟังก์ชันเพื่อป้องกันปัญหา import เมื่อโมดูลไม่ได้ใช้
        from fpdf import FPDF
        import os

        # สร้างเอกสาร PDF ขนาด A4 แนวตั้ง
        pdf = FPDF("P", "mm", "A4")
        pdf.add_page()

        # โหลดฟอนต์ไทย (ถ้ามีไฟล์ THSarabunNew.ttf ในโฟลเดอร์เดียวกัน)
        font_path = os.path.join(os.path.dirname(__file__), "THSarabunNew.ttf")
        if os.path.exists(font_path):
            pdf.add_font("THSarabunNew", "", font_path, uni=True)
            pdf.set_font("THSarabunNew", size=16)
        else:
            # fallback ถ้าไม่มีฟอนต์ไทย ให้ใช้ Arial (อังกฤษ) — อาจไม่พิมพ์ไทยได้ครบ
            pdf.set_font("Arial", size=12)

        # ---------- ส่วนหัว ----------
        pdf.set_font_size(20)
        pdf.cell(0, 10, txt=STORE_NAME, ln=True, align="C")
        pdf.set_font_size(12)
        pdf.cell(0, 6, txt=f"วันที่: {datetime_str}", ln=True, align="L")
        pdf.cell(0, 6, txt=f"ลูกค้า: {username}", ln=True, align="L")
        pdf.cell(0, 6, txt=f"วิธีชำระเงิน: {method}", ln=True, align="L")
        pdf.ln(6)

        # ---------- หัวตาราง ----------
        pdf.set_fill_color(230, 230, 230)
        pdf.set_font_size(12)
        pdf.cell(100, 8, "สินค้า", border=1, align="C", fill=True)
        pdf.cell(25, 8, "จำนวน", border=1, align="C", fill=True)
        pdf.cell(35, 8, "ราคา/ชิ้น", border=1, align="C", fill=True)
        pdf.cell(30, 8, "รวม", border=1, align="C", fill=True)
        pdf.ln(8)

        # ---------- รายการสินค้า ----------
        for name, qty, price, sub in rows:
            pdf.cell(100, 8, str(name), border=1, align="L")
            pdf.cell(25, 8, str(qty), border=1, align="C")
            pdf.cell(35, 8, f"{price:,.2f}", border=1, align="R")
            pdf.cell(30, 8, f"{sub:,.2f}", border=1, align="R")
            pdf.ln(8)

        # ---------- สรุปยอด ----------
        pdf.ln(4)
        pdf.cell(150, 8, "ราคารวมก่อน VAT:", align="R")
        pdf.cell(30, 8, f"{subtotal:,.2f}", ln=True, align="R")
        pdf.cell(150, 8, "VAT 7%:", align="R")
        pdf.cell(30, 8, f"{vat:,.2f}", ln=True, align="R")
        pdf.set_font_size(14)
        pdf.cell(150, 10, "ยอดรวมสุทธิ:", align="R")
        pdf.cell(30, 10, f"{total:,.2f}", ln=True, align="R")

        # ถ้าจ่ายเงินสด แสดง paid + change
        if method == "เงินสด":
            change = paid_amount - total
            pdf.cell(150, 8, "จำนวนเงินที่ลูกค้าชำระ:", align="R")
            pdf.cell(30, 8, f"{paid_amount:,.2f}", ln=True, align="R")
            pdf.cell(150, 8, "เงินทอน:" if change >= 0 else "ยอดชำระไม่พอ:", align="R")
            pdf.cell(30, 8, f"{abs(change):,.2f}", ln=True, align="R")

        pdf.ln(10)
        pdf.cell(0, 8, "--------------------------------------------", ln=True, align="C")
        pdf.cell(0, 10, "ขอบคุณที่อุดหนุนสินค้ากับเรา " + STORE_NAME, ln=True, align="C")

        # ---------- บันทึกไฟล์และเปิดอัตโนมัติ (Windows) ----------
        filename = f"receipt_{username}_{datetime_str.replace(':','-').replace(' ', '_').replace(':','-')}.pdf"
        try:
            pdf.output(filename)
        except Exception as e:
            messagebox.showerror("บันทึก PDF ผิดพลาด", f"ไม่สามารถบันทึกไฟล์ PDF ได้:\n{e}")
            return

        messagebox.showinfo("บันทึกสำเร็จ", f"ใบเสร็จถูกบันทึกเป็นไฟล์:\n{filename}")
        try:
            os.startfile(filename)
        except Exception:
            pass
# SalesSummaryWindow: สรุปยอดขายรายวัน/เดือน/ปี
class SalesSummaryWindow:
    def __init__(self, master):
        """หน้าสรุปยอดขาย — เลือกวันที่/เดือน/ปี เพื่อดูยอดรวม"""
        self.top = tk.Toplevel(master)
        self.top.title("สรุปยอดขาย")
        self.top.state("zoomed")

        frame = tk.Frame(self.top, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="สรุปยอดขาย", font=("Arial", 22, "bold")).pack(anchor="w")

        ctrl = tk.Frame(frame)
        ctrl.pack(fill=tk.X, pady=8)

        tk.Label(ctrl, text="เลือกวันที่:", font=("Arial", 14)).pack(side=tk.LEFT, padx=6)
        self.date_entry = DateEntry(ctrl, width=12, font=("Arial", 12))
        self.date_entry.pack(side=tk.LEFT, padx=6)

        tk.Button(ctrl, text="ยอดรายวัน", command=self.show_daily, bg="#4CAF50", fg="white",
                  font=("Arial", 12)).pack(side=tk.LEFT, padx=6)

        # เดือน และ ปี
        tk.Label(ctrl, text="เดือน:", font=("Arial", 14)).pack(side=tk.LEFT, padx=6)
        months = [f"{i:02d}" for i in range(1, 13)]
        self.month_var = tk.StringVar()
        ttk.Combobox(ctrl, textvariable=self.month_var, values=months, width=5).pack(side=tk.LEFT, padx=6)

        tk.Label(ctrl, text="ปี:", font=("Arial", 14)).pack(side=tk.LEFT, padx=6)
        years = [str(y) for y in range(2020, datetime.now().year + 1)]
        self.year_var = tk.StringVar()
        ttk.Combobox(ctrl, textvariable=self.year_var, values=years, width=7).pack(side=tk.LEFT, padx=6)

        tk.Button(ctrl, text="ยอดรายเดือน", command=self.show_monthly, bg="#2196F3", fg="white",
                  font=("Arial", 12)).pack(side=tk.LEFT, padx=6)
        tk.Button(ctrl, text="ยอดรายปี", command=self.show_yearly, bg="#FF9800", fg="white",
                  font=("Arial", 12)).pack(side=tk.LEFT, padx=6)
        # แสดงผล
        self.daily_label = tk.Label(frame, text="ยอดรายวัน: -", font=("Arial", 18))
        self.daily_label.pack(anchor="w", pady=6)
        self.monthly_label = tk.Label(frame, text="ยอดรายเดือน: -", font=("Arial", 18))
        self.monthly_label.pack(anchor="w", pady=6)
        self.yearly_label = tk.Label(frame, text="ยอดรายปี: -", font=("Arial", 18))
        self.yearly_label.pack(anchor="w", pady=6)
        tk.Button(frame, text="ปิด", command=self.top.destroy, font=("Arial", 12)).pack(pady=12)

    def query_total(self, mode, value):
        """Query ยอดรวมจากตาราง sales ตามโหมด"""
        conn = get_db_connection()
        cur = conn.cursor()
        if mode == "daily":
            # ตรงกับวันที่แบบ YYYY-MM-DD
            cur.execute("SELECT SUM(total) FROM sales WHERE date(datetime)=?", (value,))
        elif mode == "monthly":
            # value เช่น "2025-11"
            cur.execute("SELECT SUM(total) FROM sales WHERE strftime('%Y-%m', datetime)=?", (value,))
        elif mode == "yearly":
            cur.execute("SELECT SUM(total) FROM sales WHERE strftime('%Y', datetime)=?", (value,))
        result = cur.fetchone()[0]
        conn.close()
        return result or 0.0

    def show_daily(self):
        d = self.date_entry.get_date().strftime("%Y-%m-%d")
        total = self.query_total("daily", d)
        self.daily_label.config(text=f"ยอดขายวันที่ {d}: {total:,.2f} บาท")

    def show_monthly(self):
        month = self.month_var.get().strip()
        year = self.year_var.get().strip()
        if not month or not year:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกเดือนและปี")
            return
        ym = f"{year}-{month}"
        total = self.query_total("monthly", ym)
        self.monthly_label.config(text=f"ยอดขายเดือน {ym}: {total:,.2f} บาท")

    def show_yearly(self):
        year = self.year_var.get().strip()
        if not year:
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกปี")
            return
        total = self.query_total("yearly", year)
        self.yearly_label.config(text=f"ยอดขายปี {year}: {total:,.2f} บาท")
# main (ถ้า run ไฟล์นี้โดยตรง)
if __name__ == "__main__":
    # เปิดหน้าต่าง admin เมื่อรันไฟล์นี้โดยตรง (สำหรับทดสอบ)
    root = tk.Tk()
    app = AdminApp(root)
    root.mainloop()