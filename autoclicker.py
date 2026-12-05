import ctypes  # ใช้เรียก API ของ Windows สำหรับปุ่มลัด
import math  # ตรวจว่าค่าเวลาพักเป็นตัวเลขจำกัด
import os  # ตรวจระบบปฏิบัติการก่อนเปิดตัวตรวจปุ่ม
import queue  # ส่งเหตุการณ์ระหว่างเธรดอย่างปลอดภัย
import threading  # ตรวจปุ่มลัดโดยไม่ค้างหน้าต่าง
import tkinter as tk  # สร้างหน้าต่างและวิดเจ็ต
from tkinter import messagebox  # แสดงคำเตือนและคำยืนยัน
import pyautogui  # สั่งคลิกเมาส์และกดปุ่ม

# เปิด FailSafe เพื่อหยุด PyAutoGUI เมื่อเลื่อนเมาส์ไปมุมจอ
pyautogui.FAILSAFE = True  # เปิดระบบหยุดฉุกเฉินของ PyAutoGUI

class AutoClickerApp:  # รวมหน้าจอและการทำงานของโปรแกรมไว้ในคลาสเดียว
    """หน้าต่างหลักและการควบคุม Auto Clicker"""

    def __init__(self, root):  # รับหน้าต่างหลักเพื่อสร้างส่วนติดต่อผู้ใช้
        """ตั้งค่าสถานะ สี และวิดเจ็ตทั้งหมดของหน้าต่าง"""
        self.root = root  # เก็บหน้าต่างหลักไว้ใช้ในเมธอดอื่น
        self.root.title("NEON CLICKER | Automation Console")  # ตั้งชื่อหน้าต่าง
        self.root.geometry("520x840")  # กำหนดขนาดเริ่มต้นของหน้าต่าง
        self.root.resizable(False, False)  # ล็อกขนาดไม่ให้ย่อหรือขยาย
        self.root.configure(bg="#080D1A")  # ตั้งสีพื้นหลัง

        self.target_positions = []  # รายการพิกัดที่จะคลิกตามลำดับ
        self.is_running = False  # สถานะว่ากำลังทำงานหรือไม่
        self.click_count = 0  # จำนวนคลิกที่ทำไปแล้ว
        self.run_id = 0  # แยกรอบการทำงานเพื่อข้าม callback เก่า
        self.hotkey_stop_event = threading.Event()  # สั่งหยุดเธรดตรวจปุ่มลัด
        self.hotkey_events = queue.Queue()  # ส่งเหตุการณ์จากเธรดมาที่หน้าต่าง
        self.pick_request = threading.Event()  # รอคลิกเพื่อบันทึกพิกัดใหม่

        # กำหนดชุดสีธีมเข้มและสีเน้นของหน้าต่าง
        colors = {  # เริ่มกำหนดค่าสีที่ใช้ในธีม
            "background": "#080D1A",  # สีพื้นหลังนอกการ์ด
            "panel": "#101A2D",  # สีพื้นหลังของการ์ด
            "panel_dark": "#0B1425",  # สีพื้นหลังของรายการและช่องกรอก
            "border": "#1D2D47",  # สีขอบการ์ด
            "text": "#E7F2FF",  # สีข้อความหลัก
            "muted": "#8293AC",  # สีข้อความรอง
            "cyan": "#29D8FF",  # สีเน้นฟ้า
            "green": "#36E59A",  # สีสถานะพร้อม
            "red": "#FF5C7A",  # สีปุ่มหยุดและลบ
        }  # จบชุดสีที่ใช้ในหน้าจอ
        self.colors = colors  # เก็บชุดสีไว้ใช้กับสถานะภายหลัง
        main = tk.Frame(root, bg=colors["background"])  # สร้างกรอบเนื้อหาหลัก
        main.pack(fill="both", expand=True, padx=22, pady=18)  # จัดกรอบให้เต็มพื้นที่พร้อมเว้นขอบ

        header = tk.Frame(main, bg=colors["background"])  # สร้างส่วนหัวโปรแกรม
        header.pack(fill="x", pady=(0, 14))  # วางส่วนหัวและเว้นด้านล่าง
        tk.Label(  # สร้างป้ายข้อความแบรนด์
            header, text="NEXUS  /  AUTOMATION", bg=colors["background"],  # ข้อความแบรนด์
            fg=colors["cyan"], font=("Segoe UI", 9, "bold"),  # สีฟ้าและตัวหนา
        ).pack(anchor="w")  # จัดชิดซ้าย
        tk.Label(  # สร้างชื่อโปรแกรมตัวใหญ่
            header, text="NEON CLICKER", bg=colors["background"],  # ชื่อโปรแกรม
            fg=colors["text"], font=("Segoe UI", 23, "bold"),  # ใช้ตัวอักษรขนาดใหญ่
        ).pack(anchor="w", pady=(3, 0))  # วางชิดซ้ายพร้อมเว้นระยะ
        tk.Label(  # สร้างคำโปรยของโปรแกรม
            header, text="พิกัดแม่นยำ • ควบคุมง่าย • ทำงานต่อเนื่อง",  # คำโปรยใต้ชื่อ
            bg=colors["background"], fg=colors["muted"],  # ใช้สีข้อความรอง
            font=("Segoe UI", 9),  # กำหนดขนาดตัวอักษร
        ).pack(anchor="w", pady=(1, 0))  # วางชิดซ้าย

        # การ์ดสำหรับเพิ่ม ดู และลบตำแหน่งคลิก
        position_card = tk.Frame(  # เริ่มสร้างกรอบส่วนจัดการพิกัด
            main, bg=colors["panel"], padx=16, pady=13,  # สีการ์ดและระยะขอบด้านใน
            highlightbackground=colors["border"], highlightthickness=1,  # เส้นขอบการ์ด
        )  # จบการสร้างการ์ดตำแหน่ง
        position_card.pack(fill="x", pady=(0, 11))  # ขยายการ์ดเต็มความกว้าง
        tk.Label(  # สร้างหัวข้อการ์ดพิกัด
            position_card, text="01  /  CLICK TARGETS", bg=colors["panel"],  # หัวข้อส่วนพิกัด
            fg=colors["text"], font=("Segoe UI", 10, "bold"),  # สีและตัวหนาของหัวข้อ
        ).pack(anchor="w")  # วางหัวข้อชิดซ้าย
        self.pos_label = tk.Label(  # สร้างป้ายบอกสถานะพิกัด
            position_card, text="ยังไม่ได้เลือกตำแหน่ง", bg=colors["panel"],  # ข้อความสถานะตำแหน่ง
            fg=colors["muted"], font=("Segoe UI", 9),  # สีและขนาดข้อความ
        )  # จบการสร้างป้ายสถานะ
        self.pos_label.pack(anchor="w", pady=(3, 8))  # วางป้ายและเว้นระยะ

        self.pick_btn = tk.Button(  # สร้างปุ่มเพิ่มตำแหน่ง
            position_card, text="+  เพิ่มตำแหน่ง  ·  คลิกจุดบนหน้าจอ  ·  [X]",  # ข้อความปุ่มและปุ่มลัด
            command=self.start_pick_position, bg="#12364A", fg=colors["cyan"],  # เริ่มโหมดเลือกพิกัด
            activebackground="#194960", activeforeground="#FFFFFF",  # สีเมื่อกดปุ่ม
            disabledforeground="#557184",  # สีข้อความขณะปุ่มปิดใช้งาน
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"),  # รูปแบบปุ่ม
            pady=8,  # เพิ่มพื้นที่แนวตั้งภายในปุ่ม
        )  # จบการสร้างปุ่มเพิ่มตำแหน่ง
        self.pick_btn.pack(fill="x", pady=(0, 9))  # ขยายปุ่มเต็มแนวกว้าง

        list_frame = tk.Frame(position_card, bg=colors["panel_dark"])  # กรอบรายการพิกัด
        list_frame.pack(fill="x")  # ขยายกรอบรายการเต็มความกว้าง
        self.position_list = tk.Listbox(  # สร้างรายการแสดงพิกัด
            list_frame, width=42, height=5, bg=colors["panel_dark"],  # กำหนดขนาดและพื้นหลังรายการ
            fg=colors["text"], selectbackground="#17465B",  # สีข้อความและแถวที่เลือก
            selectforeground="#FFFFFF", font=("Consolas", 10),  # สีข้อความที่เลือกและฟอนต์พิกัด
            relief="flat", bd=0, highlightthickness=0,  # ซ่อนขอบและเส้นโฟกัส
            activestyle="none",  # ไม่แสดงกรอบพิเศษรอบแถว
        )  # จบการสร้างรายการพิกัด
        self.position_list.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=6)  # วางรายการด้านซ้าย
        position_scrollbar = tk.Scrollbar(  # สร้างแถบเลื่อนรายการพิกัด
            list_frame, command=self.position_list.yview,  # เชื่อมแถบเลื่อนกับรายการ
            bg=colors["panel"], troughcolor=colors["panel_dark"],  # ตั้งสีแถบเลื่อน
            activebackground=colors["cyan"], relief="flat", bd=0,  # สีขณะใช้งานและซ่อนขอบ
        )  # จบการสร้างแถบเลื่อน
        position_scrollbar.pack(side="right", fill="y", padx=(4, 5), pady=5)  # วางแถบเลื่อนด้านขวา
        self.position_list.config(yscrollcommand=position_scrollbar.set)  # ให้รายการอัปเดตแถบเลื่อน

        position_actions = tk.Frame(position_card, bg=colors["panel"])  # กรอบรวมปุ่มลบพิกัด
        position_actions.pack(fill="x", pady=(5, 0))  # วางกรอบปุ่มเต็มความกว้าง
        self.clear_positions_btn = tk.Button(  # สร้างปุ่มลบพิกัดทั้งหมด
            position_actions, text="ลบทั้งหมด", command=self.clear_positions,  # เรียกเมื่อลบทุกพิกัด
            bg="#321C2A", fg=colors["red"],  # ใช้โทนแดงเตือน
            activebackground="#512437", activeforeground="#FFFFFF",  # สีเมื่อกด
            disabledforeground="#70515C",  # สีเมื่อปุ่มปิด
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9),  # รูปแบบปุ่ม
            pady=5, state="disabled",  # เริ่มต้นยังไม่มีพิกัดให้ลบ
        )  # จบการสร้างปุ่มลบทั้งหมด
        self.clear_positions_btn.pack(side="right")  # วางปุ่มชิดขวา
        self.remove_position_btn = tk.Button(  # สร้างปุ่มลบพิกัดที่เลือก
            position_actions, text="ลบตำแหน่งที่เลือก", command=self.remove_selected_position,  # ลบแถวที่เลือก
            bg=colors["panel"], fg=colors["muted"],  # สีพื้นและข้อความ
            activebackground=colors["border"], activeforeground=colors["text"],  # สีเมื่อกด
            disabledforeground="#526078",  # สีเมื่อปิดใช้งาน
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9),  # รูปแบบปุ่ม
            pady=5,  # เพิ่มพื้นที่ในแนวตั้ง
        )  # จบการสร้างปุ่มลบที่เลือก
        self.remove_position_btn.pack(side="right", padx=(0, 8))  # วางชิดขวาและเว้นช่อง

        # การ์ดตั้งค่าจำนวนคลิก เวลาหน่วง และปุ่มที่จะส่ง
        settings_card = tk.Frame(  # เริ่มสร้างกรอบส่วนตั้งค่าการทำงาน
            main, bg=colors["panel"], padx=16, pady=13,  # สร้างการ์ดและกำหนดระยะขอบ
            highlightbackground=colors["border"], highlightthickness=1,  # วาดเส้นขอบบาง
        )  # จบการสร้างการ์ดตั้งค่า
        settings_card.pack(fill="x", pady=(0, 11))  # ขยายการ์ดเต็มแนวกว้าง
        tk.Label(  # สร้างหัวข้อการ์ดตั้งค่า
            settings_card, text="02  /  SESSION SETTINGS",  # หัวข้อการ์ดตั้งค่า
            bg=colors["panel"], fg=colors["text"],  # กำหนดสีพื้นหลังและข้อความ
            font=("Segoe UI", 10, "bold"),  # ใช้ตัวหนาแยกหัวข้อ
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 9))  # วางพาดสองคอลัมน์

        entry_style = {  # เริ่มกำหนดรูปแบบช่องกรอกตัวเลขและชื่อปุ่ม
            "bg": colors["panel_dark"], "fg": colors["cyan"],  # สีพื้นหลังและข้อความ
            "insertbackground": colors["cyan"], "selectbackground": "#17465B",  # สีเคอร์เซอร์และข้อความที่เลือก
            "relief": "flat", "bd": 0, "font": ("Consolas", 11),  # ซ่อนขอบและตั้งฟอนต์
            "justify": "center",  # จัดค่าที่กรอกให้อยู่กลางช่อง
        }  # จบรูปแบบช่องกรอก
        tk.Label(  # สร้างป้ายจำนวนคลิก
            settings_card, text="จำนวนคลิก  (0 = ไม่จำกัด)",  # คำอธิบายจำนวนคลิก
            bg=colors["panel"], fg=colors["muted"], font=("Segoe UI", 9),  # รูปแบบข้อความ
        ).grid(row=1, column=0, sticky="w", pady=5)  # วางป้ายด้านซ้าย
        self.limit_entry = tk.Entry(settings_card, width=10, **entry_style)  # ช่องกรอกจำนวนคลิก
        self.limit_entry.insert(0, "0")  # ตั้งค่าเริ่มต้นเป็นไม่จำกัด
        self.limit_entry.grid(row=1, column=1, sticky="e", padx=(12, 0), ipady=6)  # วางช่องด้านขวา

        tk.Label(  # สร้างป้ายเวลาหน่วง
            settings_card, text="หน่วงเวลาต่อคลิก  (วินาที)",  # คำอธิบายเวลาหน่วง
            bg=colors["panel"], fg=colors["muted"], font=("Segoe UI", 9),  # รูปแบบข้อความ
        ).grid(row=2, column=0, sticky="w", pady=5)  # วางป้ายด้านซ้าย
        self.interval_entry = tk.Entry(settings_card, width=10, **entry_style)  # ช่องกรอกเวลาหน่วง
        self.interval_entry.insert(0, "0.5")  # ตั้งค่าเริ่มต้นครึ่งวินาที
        self.interval_entry.grid(row=2, column=1, sticky="e", padx=(12, 0), ipady=6)  # วางช่องด้านขวา

        tk.Label(  # สร้างป้ายชื่อปุ่มที่จะกด
            settings_card, text="ปุ่มเมื่อจบรอบ  (เว้นว่าง = ไม่กด)",  # คำอธิบายปุ่มที่จะส่ง
            bg=colors["panel"], fg=colors["muted"], font=("Segoe UI", 9),  # รูปแบบข้อความ
        ).grid(row=3, column=0, sticky="w", pady=5)  # วางป้ายด้านซ้าย
        self.key_entry = tk.Entry(settings_card, width=10, **entry_style)  # ช่องกรอกชื่อปุ่ม
        self.key_entry.insert(0, "f2")  # ตั้งปุ่ม F2 เป็นค่าเริ่มต้น
        self.key_entry.grid(row=3, column=1, sticky="e", padx=(12, 0), ipady=6)  # วางช่องด้านขวา

        tk.Label(  # สร้างป้ายอธิบายกติกาเวลาพักเพิ่ม
            settings_card, text="พักเพิ่มทุกรอบ: หลังคลิก=วินาที (เช่น 2:2,5:1; 0=ปกติ)",  # ยกตัวอย่างรูปแบบต่อรอบ
            bg=colors["panel"], fg=colors["muted"], font=("Segoe UI", 9),  # ใช้สีข้อความรอง
        ).grid(row=4, column=0, sticky="w", pady=5)  # วางป้ายด้านซ้าย
        self.pause_rules_entry = tk.Entry(settings_card, width=18, **entry_style)  # ช่องกรอกกติกาหลายช่วง
        self.pause_rules_entry.insert(0, "0")  # เริ่มต้นโดยไม่มีเวลาพักพิเศษ
        self.pause_rules_entry.grid(row=4, column=1, sticky="e", padx=(12, 0), ipady=6)  # วางช่องด้านขวา
        self.pause_enabled_var = tk.BooleanVar(master=self.root, value=True)  # เปิดเวลาพักพิเศษทุกครั้ง
        self.pause_toggle = tk.Checkbutton(  # สร้างสวิตช์เปิดหรือปิดเวลาพักพิเศษ
            settings_card, text="ใช้เวลาพักเพิ่มทุกรอบ (ปิด = ใช้เวลาปกติเท่านั้น)",  # อธิบายผลของสวิตช์
            variable=self.pause_enabled_var,  # เชื่อมสวิตช์กับค่าบูลีน
            bg=colors["panel"], fg=colors["cyan"],  # ตั้งสีพื้นและข้อความ
            activebackground=colors["panel"], activeforeground=colors["text"],  # ตั้งสีเมื่อกด
            selectcolor=colors["panel_dark"], font=("Segoe UI", 9),  # สีช่องติ๊กและฟอนต์
            relief="flat", bd=0, cursor="hand2", highlightthickness=0,  # ซ่อนขอบและตั้งเคอร์เซอร์
        )  # จบการสร้างสวิตช์เวลาพัก
        self.pause_toggle.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))  # วางใต้ช่องกติกา
        settings_card.grid_columnconfigure(0, weight=1)  # ให้คอลัมน์ข้อความขยายตามพื้นที่

        # การ์ดแสดงจำนวนคลิกและสถานะปัจจุบัน
        stats_card = tk.Frame(  # สร้างการ์ดแสดงยอดและสถานะ
            main, bg=colors["panel"], padx=16, pady=11,  # สีและระยะขอบของการ์ด
            highlightbackground=colors["border"], highlightthickness=1,  # เส้นขอบการ์ด
        )  # จบการสร้างการ์ดสถานะ
        stats_card.pack(fill="x", pady=(0, 12))  # ขยายเต็มแนวกว้าง
        tk.Label(  # สร้างหัวข้อยอดคลิก
            stats_card, text="TOTAL CLICKS", bg=colors["panel"],  # ป้ายชื่อยอดคลิก
            fg=colors["muted"], font=("Segoe UI", 8, "bold"),  # ตั้งสีและตัวหนา
        ).pack(anchor="w")  # วางชิดซ้าย
        self.count_label = tk.Label(  # สร้างป้ายตัวเลขยอดคลิก
            stats_card, text="0", bg=colors["panel"], fg=colors["cyan"],  # แสดงยอดคลิก
            font=("Segoe UI", 26, "bold"),  # ทำตัวเลขให้เด่น
        )  # จบการสร้างป้ายยอดคลิก
        self.count_label.pack(anchor="w", pady=(0, 1))  # วางตัวเลขชิดซ้าย
        self.state_label = tk.Label(  # สร้างป้ายสถานะการทำงาน
            stats_card, text="●  READY  /  พร้อมเริ่ม",  # แสดงสถานะเริ่มต้น
            bg=colors["panel"], fg=colors["green"],  # ใช้สีเขียวเมื่อพร้อม
            font=("Segoe UI", 9, "bold"),  # ทำข้อความสถานะเป็นตัวหนา
        )  # จบการสร้างป้ายสถานะ
        self.state_label.pack(anchor="w")  # วางป้ายชิดซ้าย

        # ปุ่มเริ่มและหยุดใช้คอลัมน์ที่กว้างเท่ากัน
        controls = tk.Frame(main, bg=colors["background"])  # กรอบรวมปุ่มควบคุม
        controls.pack(fill="x", pady=(0, 9))  # ขยายกรอบเต็มแนวกว้าง
        controls.grid_columnconfigure(0, weight=1, uniform="control_buttons")  # แบ่งพื้นที่คอลัมน์แรก
        controls.grid_columnconfigure(1, weight=1, uniform="control_buttons")  # แบ่งพื้นที่คอลัมน์ที่สองให้เท่ากัน
        self.start_btn = tk.Button(  # สร้างปุ่มเริ่มทำงาน
            controls, text="เริ่มทำงาน  [F1]", command=self.start_clicking,  # ผูกปุ่มกับฟังก์ชันเริ่ม
            bg="#123D35", fg=colors["green"], activebackground="#195746",  # สีปุ่มเริ่ม
            activeforeground="#FFFFFF", disabledforeground="#60756F",  # สีข้อความปกติและตอนปิด
            relief="flat", bd=0, cursor="hand2",  # ซ่อนขอบและเปลี่ยนเคอร์เซอร์
            font=("Segoe UI", 11, "bold"), pady=13,  # ขนาดตัวอักษรและความสูงปุ่ม
        )  # จบการสร้างปุ่มเริ่ม
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 5))  # วางในคอลัมน์ซ้าย
        self.stop_btn = tk.Button(  # สร้างปุ่มหยุดทำงาน
            controls, text="หยุดการทำงาน  [F4]", command=self.stop_clicking,  # ผูกปุ่มกับฟังก์ชันหยุด
            bg="#3B1C2A", fg=colors["red"], activebackground="#572437",  # สีปุ่มหยุด
            activeforeground="#FFFFFF", disabledforeground="#70515C",  # สีข้อความตอนกดและตอนปิด
            relief="flat", bd=0, cursor="hand2",  # ซ่อนขอบและเปลี่ยนเคอร์เซอร์
            font=("Segoe UI", 11, "bold"), pady=13, state="disabled",  # ปิดไว้จนเริ่มคลิก
        )  # จบการสร้างปุ่มหยุด
        self.stop_btn.grid(row=0, column=1, sticky="ew", padx=(5, 0))  # วางในคอลัมน์ขวา

        tk.Label(  # สร้างคำใบ้ปุ่มลัดด้านล่าง
            main, text="F1  /  START     •     X  /  ADD POSITION     •     F4  /  GLOBAL STOP",  # ข้อความสรุปปุ่มลัด
            bg=colors["background"], fg=colors["muted"],  # สีพื้นหลังและข้อความรอง
            font=("Consolas", 8),  # ใช้ฟอนต์แบบคงความกว้าง
        ).pack(anchor="center", pady=(1, 0))  # จัดไว้กึ่งกลางด้านล่าง

        self.root.bind_all("<F4>", self.handle_stop_hotkey)  # รับ F4 เมื่อหน้าต่างมีโฟกัส
        self.root.protocol("WM_DELETE_WINDOW", self.close)  # เรียกปิดเธรดก่อนปิดหน้าต่าง
        if os.name == "nt":  # เปิดตัวตรวจปุ่มลัดเฉพาะบน Windows
            threading.Thread(target=self.watch_global_stop_hotkey, daemon=True).start()  # เริ่มตรวจปุ่มลัดทั่วระบบ
            self.root.after(50, self.process_hotkey_events)  # ตรวจคิวเหตุการณ์ทุก 50 มิลลิวินาที

    def start_pick_position(self):  # เริ่มรอคลิกเพื่อเพิ่มพิกัด
        """เปิดโหมดรอคลิกบนหน้าจอเพื่อบันทึกพิกัด"""
        self.pick_request.set()  # แจ้งเธรดให้รอคลิกเมาส์ครั้งถัดไป
        self.pick_btn.config(state="disabled", text="กำลังรอคลิกบนหน้าจอ...")  # ป้องกันกดซ้ำ
        self.pos_label.config(  # เปลี่ยนข้อความแจ้งสถานะรอ
            text="คลิกจุดที่ต้องการบนหน้าจอเพื่อบันทึกตำแหน่ง",  # บอกวิธีเลือกพิกัด
            fg=self.colors["cyan"],  # ใช้สีฟ้าระหว่างรอ
        )  # จบการอัปเดตป้ายสถานะ

    def add_position(self, x, y):  # รับพิกัด x และ y มาเพิ่มในรายการ
        """เพิ่มพิกัดที่รับมาลงรายการและอัปเดตหน้าจอ"""
        self.target_positions.append((x, y))  # เก็บพิกัดใหม่ท้ายรายการ
        self.position_list.insert(tk.END, f"{len(self.target_positions)}. X={x}, Y={y}")  # เพิ่มพิกัดลงรายการบนจอ
        self.pos_label.config(  # แจ้งจำนวนตำแหน่งที่เลือก
            text=f"เลือกแล้ว {len(self.target_positions)} ตำแหน่ง",  # แสดงจำนวนพิกัดที่มี
            fg=self.colors["green"],  # แสดงสถานะสำเร็จเป็นสีเขียว
        )  # จบการอัปเดตสถานะ
        self.clear_positions_btn.config(state="normal")  # เปิดใช้งานปุ่มลบทั้งหมด
        self.pick_btn.config(  # คืนปุ่มเพิ่มตำแหน่งให้กดได้
            state="normal", text="+  เพิ่มตำแหน่ง  ·  คลิกจุดบนหน้าจอ  ·  [X]"  # เปิดปุ่มเลือกพิกัดรอบถัดไป
        )  # จบการตั้งค่าปุ่มเพิ่มตำแหน่ง

    def remove_selected_position(self):  # ลบตำแหน่งที่ผู้ใช้เลือก
        """ลบพิกัดที่เลือก แล้วจัดลำดับรายการใหม่"""
        selected = self.position_list.curselection()  # อ่านแถวที่ผู้ใช้เลือก
        if not selected:  # ตรวจว่ามีแถวที่เลือกหรือไม่
            return  # ไม่มีแถวเลือกจึงไม่ต้องลบ

        index = selected[0]  # ใช้ตำแหน่งแถวแรกที่เลือก
        self.position_list.delete(index)  # ลบแถวนั้นจากหน้าจอ
        self.target_positions.pop(index)  # ลบพิกัดเดียวกันจากข้อมูล
        self.position_list.delete(0, tk.END)  # ล้างรายการเพื่อสร้างลำดับใหม่
        for position_number, (x, y) in enumerate(self.target_positions, start=1):  # ไล่พิกัดเพื่อสร้างหมายเลขใหม่
            self.position_list.insert(tk.END, f"{position_number}. X={x}, Y={y}")  # แสดงพิกัดพร้อมหมายเลขใหม่
        count = len(self.target_positions)  # นับจำนวนพิกัดที่เหลือ
        status_text = f"เลือกแล้ว {count} ตำแหน่ง" if count else "ยังไม่ได้เลือกตำแหน่ง"  # เลือกข้อความสถานะ
        self.pos_label.config(  # อัปเดตจำนวนตำแหน่งที่เหลือ
            text=status_text,  # แสดงสถานะตามจำนวนพิกัด
            fg=self.colors["green"] if count else self.colors["muted"],  # เลือกสีตามว่ามีพิกัดหรือไม่
        )  # จบการอัปเดตป้ายสถานะ
        if not count:  # ตรวจว่ารายการว่างแล้วหรือไม่
            self.clear_positions_btn.config(state="disabled")  # ปิดปุ่มลบทั้งหมดเมื่อไม่มีพิกัด

    def clear_positions(self):  # ลบตำแหน่งทั้งหมดหลังยืนยัน
        """ถามยืนยันก่อนลบพิกัดทั้งหมด"""
        if not self.target_positions:  # ข้ามเมื่อไม่มีตำแหน่งให้ลบ
            return  # ไม่มีพิกัดจึงไม่ต้องทำอะไร
        if not messagebox.askyesno(  # ถามยืนยันก่อนลบข้อมูลทั้งหมด
            "ยืนยันการลบ",  # ชื่อหน้าต่างยืนยัน
            f"ต้องการลบตำแหน่งทั้งหมด {len(self.target_positions)} จุดหรือไม่?",  # ข้อความถามผู้ใช้
            parent=self.root,  # ผูกกล่องยืนยันกับหน้าต่างหลัก
        ):  # ตรวจว่าผู้ใช้ไม่ได้ยืนยัน
            return  # ยกเลิกการลบเมื่อเลือก No

        self.target_positions.clear()  # ล้างพิกัดทั้งหมดจากข้อมูล
        self.position_list.delete(0, tk.END)  # ล้างรายการบนหน้าจอ
        self.pos_label.config(  # แสดงสถานะว่าไม่มีตำแหน่งแล้ว
            text="ยังไม่ได้เลือกตำแหน่ง",  # แจ้งว่ายังไม่มีพิกัด
            fg=self.colors["muted"],  # คืนสีสถานะเป็นสีรอง
        )  # จบการอัปเดตป้ายสถานะ
        self.clear_positions_btn.config(state="disabled")  # ปิดปุ่มลบทั้งหมดอีกครั้ง

    def parse_pause_rules(self, value):  # แปลงข้อความช่วงพักเป็นตารางตัวเลข
        """อ่านกติกา เช่น 2:2,5:1 หมายถึงหลังคลิกที่ 2 เพิ่ม 2 วินาที"""
        value = value.strip()  # ตัดช่องว่างหัวท้าย
        if not value or value == "0":  # ช่องว่างหรือศูนย์หมายถึงไม่มีช่วงพักพิเศษ
            return {}  # ส่งกลับกติกาว่าง

        rules = {}  # สร้างตารางเลขคลิกต่อเวลาพักเพิ่ม
        for rule_text in value.split(","):  # แยกกติกาด้วยเครื่องหมายจุลภาค
            rule_text = rule_text.strip()  # ตัดช่องว่างของแต่ละกติกา
            if rule_text == "0":  # อนุญาตให้ใส่ศูนย์เป็นกติกาปกติ
                continue  # ข้ามเพราะไม่ต้องเพิ่มเวลา

            parts = rule_text.split(":")  # แยกเลขคลิกกับเวลาพัก
            if len(parts) != 2:  # ตรวจว่ามีข้อมูลสองส่วนตามรูปแบบ
                raise ValueError("ใช้รูปแบบ หลังคลิก:วินาที เช่น 2:2,5:1 หรือใส่ 0")  # แจ้งรูปแบบที่ถูกต้อง

            try:  # แปลงค่าทั้งสองส่วนเป็นตัวเลข
                click_number = int(parts[0].strip())  # อ่านหมายเลขคลิกที่จะพักหลังจากนั้น
                extra_seconds = float(parts[1].strip())  # อ่านเวลาที่จะบวกเพิ่มเป็นวินาที
            except ValueError as error:  # จัดการกรณีกรอกข้อความที่ไม่ใช่ตัวเลข
                raise ValueError("เลขคลิกต้องเป็นจำนวนเต็มและเวลาต้องเป็นตัวเลข") from error  # ส่งข้อความผิดพลาดที่เข้าใจง่าย

            if click_number < 0 or extra_seconds < 0 or not math.isfinite(extra_seconds):  # ปฏิเสธค่าติดลบและค่าอนันต์
                raise ValueError("เลขคลิกและเวลาพักต้องไม่ติดลบ และเวลาต้องเป็นค่าจำกัด")  # แจ้งเงื่อนไขค่าที่รับได้
            if click_number == 0 or extra_seconds == 0:  # ศูนย์หมายถึงไม่เพิ่มเวลาพัก
                continue  # ข้ามกติกาที่ไม่มีผล
            if click_number in rules:  # ตรวจว่ามีเลขคลิกซ้ำหรือไม่
                raise ValueError(f"กำหนดช่วงพักหลังคลิกครั้งที่ {click_number} ซ้ำกัน")  # แจ้งให้ใช้เลขคลิกไม่ซ้ำ
            rules[click_number] = extra_seconds  # บันทึกเวลาพักของเลขคลิกนั้น

        return rules  # ส่งตารางกติกาที่ตรวจแล้วกลับไปใช้

    def start_clicking(self):  # ตรวจค่าตั้งค่าและเริ่มคลิก
        """ตรวจค่าตั้งต้น แล้วเริ่มวนคลิกตามพิกัด"""
        if not self.target_positions:  # ต้องมีพิกัดอย่างน้อยหนึ่งจุด
            messagebox.showwarning("แจ้งเตือน", "กรุณาเลือกตำแหน่งที่จะคลิกก่อนครับ!")  # เตือนเมื่อยังไม่มีพิกัด
            return  # จบการเริ่มทำงาน

        try:  # แปลงข้อความในช่องกรอกเป็นตัวเลข
            max_clicks = int(self.limit_entry.get())  # อ่านจำนวนคลิกสูงสุด
            interval = float(self.interval_entry.get())  # อ่านเวลาหน่วงระหว่างคลิก
            if max_clicks < 0 or interval < 0:  # ป้องกันค่าติดลบ
                raise ValueError  # ปฏิเสธค่าติดลบ
        except ValueError:  # จัดการกรณีกรอกค่าที่ไม่ใช่ตัวเลข
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกตัวเลขจำนวนรอบและเวลาให้ถูกต้อง")  # แจ้งค่าที่ไม่ถูกต้อง
            return  # ไม่เริ่มเมื่อข้อมูลผิด

        key_name = self.key_entry.get().strip().lower()  # อ่านชื่อปุ่มและปรับเป็นตัวพิมพ์เล็ก
        if key_name and key_name not in pyautogui.KEYBOARD_KEYS:  # ตรวจชื่อปุ่มกับรายการที่รองรับ
            messagebox.showerror(  # แจ้งว่าชื่อปุ่มไม่ถูกต้อง
                "ข้อผิดพลาด",  # ชื่อกล่องแจ้งข้อผิดพลาด
                "ชื่อปุ่มไม่ถูกต้อง กรุณาใช้ชื่อปุ่มที่รองรับ เช่น f2, enter หรือ esc",  # แนะนำชื่อปุ่มที่ใช้ได้
            )  # แสดงข้อผิดพลาดเรื่องชื่อปุ่ม
            return  # ไม่เริ่มเมื่อชื่อปุ่มไม่รองรับ

        pause_rules = {}  # เริ่มด้วยการไม่เพิ่มเวลาพักพิเศษ
        if self.pause_enabled_var.get():  # ตรวจว่าสวิตช์เวลาพักเปิดอยู่หรือไม่
            try:  # ตรวจสอบรูปแบบเวลาพักพิเศษ
                pause_rules = self.parse_pause_rules(self.pause_rules_entry.get())  # อ่านกติกาทั้งหมดจากช่องกรอก
            except ValueError as error:  # จัดการรูปแบบหรือค่าที่ไม่ถูกต้อง
                messagebox.showerror("ช่วงพักไม่ถูกต้อง", str(error), parent=self.root)  # แจ้งสาเหตุให้ผู้ใช้
                return  # ไม่เริ่มเมื่อกติกาเวลาผิด
            if any(number > len(self.target_positions) for number in pause_rules):  # ตรวจเลขคลิกเกินจำนวนตำแหน่ง
                messagebox.showerror(  # แจ้งว่ากติกาไม่อยู่ในรอบที่เลือก
                    "ช่วงพักไม่ถูกต้อง",  # ชื่อกล่องแจ้งข้อผิดพลาด
                    "เลขคลิกในกติกาต้องไม่เกินจำนวนตำแหน่งที่เลือก",  # อธิบายขอบเขตเลขคลิกต่อรอบ
                    parent=self.root,  # ผูกกล่องแจ้งเตือนกับหน้าต่างหลัก
                )  # แสดงข้อผิดพลาดเกี่ยวกับเลขคลิก
                return  # ไม่เริ่มเมื่อเลขคลิกอยู่นอกช่วง

        self.is_running = True  # เปลี่ยนสถานะเป็นกำลังทำงาน
        self.run_id += 1  # สร้างหมายเลขรอบใหม่
        run_id = self.run_id  # เก็บหมายเลขไว้กับ callback ของรอบนี้
        self.click_count = 0  # เริ่มนับคลิกใหม่
        self.count_label.config(text="0")  # แสดงยอดคลิกเป็นศูนย์
        self.state_label.config(  # เปลี่ยนป้ายเป็นสถานะกำลังทำงาน
            text="●  RUNNING  /  กด F4 เพื่อหยุด",  # เปลี่ยนข้อความเป็นกำลังทำงาน
            fg=self.colors["green"],  # เปลี่ยนสถานะเป็นสีเขียว
        )  # จบการอัปเดตสถานะ
        self.start_btn.config(state="disabled")  # ป้องกันเริ่มซ้ำ
        self.stop_btn.config(state="normal")  # เปิดใช้งานปุ่มหยุด
        self.pick_btn.config(state="disabled")  # ป้องกันเพิ่มพิกัดระหว่างทำงาน
        self.remove_position_btn.config(state="disabled")  # ป้องกันลบพิกัดระหว่างทำงาน
        self.clear_positions_btn.config(state="disabled")  # ป้องกันลบทั้งหมดระหว่างทำงาน
        self.pause_rules_entry.config(state="disabled")  # ป้องกันแก้กติกาขณะกำลังทำงาน
        self.pause_toggle.config(state="disabled")  # ป้องกันสลับโหมดกลางรอบ

        interval_ms = max(1, round(interval * 1000))  # แปลงวินาทีเป็นมิลลิวินาทีอย่างน้อย 1 ms
        self.click_loop(  # เรียกการคลิกครั้งแรก
            max_clicks, interval_ms, tuple(self.target_positions), run_id, key_name, pause_rules  # ส่งค่าตั้งต้นให้ลูป
        )  # เริ่มคลิกทันที

    def click_loop(self, max_clicks, interval_ms, positions, run_id, key_name, pause_rules):  # ทำงานคลิกตามพิกัดและกติกาพัก
        """คลิกพิกัดถัดไปและส่งปุ่มเมื่อครบหนึ่งรอบ"""
        if not self.is_running or run_id != self.run_id:  # ข้ามเมื่องานหยุดหรือเป็น callback เก่า
            return  # ข้าม callback ที่หยุดแล้วหรือเป็นรอบเก่า
        if max_clicks > 0 and self.click_count >= max_clicks:  # ตรวจว่าครบจำนวนคลิกที่กำหนด
            self.stop_clicking()  # หยุดเมื่อถึงจำนวนคลิกที่กำหนด
            return  # ไม่ตั้งเวลาคลิกครั้งต่อไป

        x, y = positions[self.click_count % len(positions)]  # เลือกพิกัดถัดไปแบบวนรายการ
        pyautogui.click(x, y)  # คลิกเมาส์ที่พิกัดนั้น
        self.click_count += 1  # เพิ่มยอดคลิก
        self.count_label.config(text=str(self.click_count))  # อัปเดตตัวเลขบนหน้าจอ
        if self.click_count % len(positions) == 0 and key_name:  # กดปุ่มเมื่อคลิกครบหนึ่งรอบ
            pyautogui.press(key_name)  # ส่งปุ่มเมื่อคลิกครบหนึ่งรอบของพิกัด
        extra_delay_ms = 0  # ตั้งเวลาพักเพิ่มเริ่มต้นเป็นศูนย์
        if max_clicks == 0 or self.click_count < max_clicks:  # ตรวจว่าหลังคลิกนี้ยังมีคลิกถัดไป
            click_in_round = (self.click_count - 1) % len(positions) + 1  # หาลำดับคลิกภายในรอบปัจจุบัน
            extra_delay_ms = round(pause_rules.get(click_in_round, 0) * 1000)  # หาเวลาพักของลำดับนี้ในทุก ๆ รอบ
        self.root.after(  # ตั้งเวลาเรียกคลิกครั้งต่อไป
            interval_ms + extra_delay_ms, self.click_loop, max_clicks, interval_ms, positions,  # รวมเวลาปกติกับเวลาพักเพิ่ม
            run_id, key_name, pause_rules,  # ส่งค่ารอบ ปุ่ม และกติกาไปยัง callback
        )  # จบการตั้งเวลา callback

    def handle_stop_hotkey(self, event):  # จัดการ F4 ที่ส่งจาก Tkinter
        """หยุดเมื่อกด F4 ขณะหน้าต่างมีโฟกัส"""
        if event.keysym == "F4" and self.is_running:  # ตรวจปุ่มและสถานะการทำงาน
            self.stop_clicking()  # สั่งหยุดทันทีเมื่อกำลังคลิก
        return "break"  # ไม่ส่งเหตุการณ์ F4 ต่อไปยังวิดเจ็ตอื่น

    def watch_global_stop_hotkey(self):  # ตรวจปุ่มลัดและเมาส์ทั่วหน้าจอ
        """ตรวจ F1, X, F4 และคลิกเมาส์ทั่วระบบในเธรดเบื้องหลัง"""
        was_pressed = False  # เก็บสถานะปุ่ม F4 รอบก่อน
        was_start_pressed = False  # เก็บสถานะปุ่ม F1 รอบก่อน
        was_add_position_pressed = False  # เก็บสถานะปุ่ม X รอบก่อน
        mouse_was_pressed = False  # เก็บสถานะเมาส์ซ้ายรอบก่อน
        try:  # เริ่มตรวจสถานะจาก Windows
            while not self.hotkey_stop_event.wait(0.03):  # ตรวจทุก 30 มิลลิวินาทีจนกว่าจะถูกสั่งหยุด
                start_pressed = bool(ctypes.windll.user32.GetAsyncKeyState(0x70) & 0x8000)  # อ่านสถานะปุ่ม F1
                if start_pressed and not was_start_pressed:  # จับเฉพาะจังหวะกด F1 ใหม่
                    self.hotkey_events.put("start")  # ส่งคำสั่งเริ่มทำงาน
                was_start_pressed = start_pressed  # บันทึกสถานะ F1 รอบนี้

                add_position_pressed = bool(  # แปลงสถานะปุ่ม X เป็นค่าบูลีน
                    ctypes.windll.user32.GetAsyncKeyState(0x58) & 0x8000  # อ่านสถานะปุ่ม X
                )  # แปลงสถานะปุ่มเป็น True/False
                if add_position_pressed and not was_add_position_pressed:  # จับเฉพาะจังหวะกด X ใหม่
                    self.hotkey_events.put("add_position")  # ส่งคำสั่งเริ่มเลือกพิกัด
                was_add_position_pressed = add_position_pressed  # บันทึกสถานะ X รอบนี้

                is_pressed = bool(ctypes.windll.user32.GetAsyncKeyState(0x73) & 0x8000)  # อ่านสถานะปุ่ม F4
                if is_pressed and not was_pressed:  # จับเฉพาะจังหวะกด F4 ใหม่
                    self.hotkey_events.put("stop")  # ส่งคำสั่งหยุด
                was_pressed = is_pressed  # บันทึกสถานะ F4 รอบนี้

                mouse_is_pressed = bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)  # อ่านสถานะคลิกซ้าย
                if self.pick_request.is_set() and mouse_is_pressed and not mouse_was_pressed:  # จับคลิกแรกในโหมดเลือกพิกัด
                    x, y = pyautogui.position()  # อ่านพิกัดเมาส์ขณะคลิก
                    self.pick_request.clear()  # ปิดโหมดรอเมื่อได้ตำแหน่งแล้ว
                    self.hotkey_events.put(("position", x, y))  # ส่งพิกัดไปแสดงบนหน้าต่าง
                mouse_was_pressed = mouse_is_pressed  # บันทึกสถานะเมาส์รอบนี้
        except (AttributeError, OSError) as error:  # ส่งข้อผิดพลาดจาก Windows API กลับหน้าต่าง
            self.hotkey_events.put(("error", str(error)))  # แจ้งข้อผิดพลาดกลับหน้าต่างหลัก

    def process_hotkey_events(self):  # นำเหตุการณ์จากคิวมาอัปเดตหน้าต่าง
        """ประมวลผลเหตุการณ์บนเธรดหน้าต่างเพื่ออัปเดต Tkinter อย่างปลอดภัย"""
        while True:  # อ่านเหตุการณ์ทั้งหมดที่รออยู่
            try:  # ดึงเหตุการณ์โดยไม่รอคิว
                event = self.hotkey_events.get_nowait()  # ดึงเหตุการณ์ถัดไปโดยไม่รอ
            except queue.Empty:  # ออกจากลูปเมื่อไม่มีเหตุการณ์
                break  # จบเมื่อคิวไม่มีเหตุการณ์

            if event == "stop" and self.is_running:  # ตรวจคำสั่งหยุด
                self.stop_clicking()  # หยุดคลิกเมื่อได้รับเหตุการณ์ F4
            elif event == "start" and not self.is_running:  # ตรวจคำสั่งเริ่มเมื่อยังไม่ได้ทำงาน
                self.start_clicking()  # เริ่มทำงานเหมือนกดปุ่มเริ่ม
            elif event == "add_position" and not self.is_running:  # ตรวจคำสั่งเพิ่มตำแหน่ง
                self.start_pick_position()  # เปิดโหมดรอคลิกเมื่อได้รับ X
            elif isinstance(event, tuple) and event[0] == "position":  # ตรวจเหตุการณ์ที่มีพิกัด
                self.add_position(event[1], event[2])  # เพิ่มพิกัดที่เธรดตรวจพบ
            elif isinstance(event, tuple) and event[0] == "error":  # ตรวจเหตุการณ์ผิดพลาด
                messagebox.showwarning(  # แสดงคำเตือนแก่ผู้ใช้
                    "แจ้งเตือน",  # ชื่อกล่องแจ้งเตือน
                    f"ไม่สามารถตรวจจับคีย์หรือคลิกทั่วทั้งระบบได้: {event[1]}\n"  # แสดงสาเหตุ
                    "ปุ่ม F4 ยังใช้ได้เมื่อหน้าต่างโปรแกรมเปิดใช้งาน",  # แจ้งวิธีหยุดสำรอง
                )  # แสดงข้อผิดพลาดแก่ผู้ใช้

        self.root.after(50, self.process_hotkey_events)  # ตรวจคิวซ้ำอีก 50 มิลลิวินาที

    def close(self):  # จัดการปิดแอปอย่างปลอดภัย
        """หยุดการตรวจปุ่มลัดก่อนปิดหน้าต่าง"""
        self.pick_request.clear()  # ยกเลิกสถานะรอเลือกพิกัด
        self.hotkey_stop_event.set()  # สั่งให้เธรดตรวจปุ่มลัดจบ
        self.root.destroy()  # ปิดหน้าต่างโปรแกรม

    def stop_clicking(self):  # หยุดการทำงานและคืนสถานะปุ่ม
        """หยุดรอบปัจจุบันและเปิดปุ่มควบคุมกลับ"""
        self.is_running = False  # ปิดสถานะการทำงาน
        self.run_id += 1  # ทำให้ callback เก่าหยุดทำงาน
        self.start_btn.config(state="normal")  # เปิดปุ่มเริ่มอีกครั้ง
        self.stop_btn.config(state="disabled")  # ปิดปุ่มหยุดเมื่อไม่ได้ทำงาน
        self.pick_btn.config(state="normal")  # เปิดปุ่มเพิ่มตำแหน่ง
        self.remove_position_btn.config(state="normal")  # เปิดปุ่มลบตำแหน่งที่เลือก
        self.pause_rules_entry.config(state="normal")  # เปิดช่องแก้กติกาอีกครั้ง
        self.pause_toggle.config(state="normal")  # เปิดสวิตช์เวลาพักอีกครั้ง
        self.clear_positions_btn.config(  # กำหนดสถานะปุ่มลบตามจำนวนพิกัด
            state="normal" if self.target_positions else "disabled"  # เปิดลบทั้งหมดเมื่อมีพิกัด
        )  # จบการตั้งค่าสถานะปุ่มลบ
        self.state_label.config(  # แสดงสถานะกลับเป็นพร้อม
            text="●  READY  /  พร้อมเริ่ม",  # แสดงสถานะพร้อม
            fg=self.colors["green"],  # เปลี่ยนสีสถานะเป็นเขียว
        )  # จบการอัปเดตสถานะ

# สร้างหน้าต่างและเริ่ม event loop เมื่อรันไฟล์นี้โดยตรง
if __name__ == "__main__":  # ทำงานส่วนนี้เฉพาะเมื่อเปิดไฟล์นี้โดยตรง
    root = tk.Tk()  # สร้างหน้าต่าง Tkinter
    app = AutoClickerApp(root)  # สร้างแอปและวิดเจ็ตทั้งหมด
    root.mainloop()  # เริ่มวนรับเหตุการณ์จนกว่าจะปิดหน้าต่าง