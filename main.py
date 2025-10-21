import sys
import sqlite3
import datetime
import pandas as pd
from hashlib import sha256
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLineEdit, QLabel, 
                             QTextEdit, QMessageBox, QTableWidget, QTableWidgetItem,
                             QDialog, QFormLayout, QComboBox, QDateEdit,
                             QInputDialog, QFileDialog)
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QFont, QDoubleValidator

# إعداد قاعدة البيانات
def setup_db():
    conn = sqlite3.connect('data.db')
    c = conn.cursor()
    
    # جدول مواد واردة
    c.execute('''CREATE TABLE IF NOT EXISTS incoming_materials
                 (id INTEGER PRIMARY KEY, supplier_name TEXT, description TEXT, quantity REAL, 
                  unit_price REAL, total_price REAL, notes TEXT, user_name TEXT, entry_date TEXT, entry_time TEXT)''')
    
    # جدول مواد مستخدمة
    c.execute('''CREATE TABLE IF NOT EXISTS used_materials
                 (id INTEGER PRIMARY KEY, user_name TEXT, quantity REAL, notes TEXT, 
                  entry_date TEXT, entry_time TEXT)''')
    
    # جدول المصنعيات
    c.execute('''CREATE TABLE IF NOT EXISTS manufacturing
                 (id INTEGER PRIMARY KEY, employee_name TEXT, amount REAL, notes TEXT, 
                  user_name TEXT, entry_date TEXT, entry_time TEXT)''')
    
    # جدول الفواتير
    c.execute('''CREATE TABLE IF NOT EXISTS bills
                 (id INTEGER PRIMARY KEY, bill_entity TEXT, amount REAL, notes TEXT, 
                  user_name TEXT, entry_date TEXT, entry_time TEXT)''')
    
    # جدول الإيرادات
    c.execute('''CREATE TABLE IF NOT EXISTS revenues
                 (id INTEGER PRIMARY KEY, client_name TEXT, amount REAL, work_done TEXT, 
                  special_discount REAL, notes TEXT, user_name TEXT, entry_date TEXT, entry_time TEXT)''')
    
    conn.commit()
    conn.close()

setup_db()

# نافذة تسجيل الدخول
class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("تسجيل الدخول")
        self.setGeometry(300, 300, 300, 200)
        
        widget = QWidget()
        self.setCentralWidget(widget)
        layout = QVBoxLayout()
        
        layout.addWidget(QLabel("أدخل اسمك:", font=QFont("Arial", 12)))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)
        
        login_btn = QPushButton("دخول")
        login_btn.clicked.connect(self.login)
        layout.addWidget(login_btn)
        
        widget.setLayout(layout)
    
    def login(self):
        user_name = self.name_input.text()
        if user_name:
            self.close()
            self.main_window = MainWindow(user_name)
            self.main_window.show()
        else:
            QMessageBox.warning(self, "خطأ", "أدخل اسمك!")

# الواجهة الرئيسية مع الأيقونات
class MainWindow(QMainWindow):
    def __init__(self, user_name):
        super().__init__()
        self.user_name = user_name
        self.setWindowTitle(f"برنامج حسابات - مرحباً {user_name}")
        self.setGeometry(100, 100, 800, 600)
        
        widget = QWidget()
        self.setCentralWidget(widget)
        layout = QVBoxLayout()
        
        # الأيقونات للإدخالات
        categories = [
            ("📦", "مواد واردة", "incoming_materials"),
            ("🔧", "مواد مستخدمة", "used_materials"),
            ("🏭", "مصنعية", "manufacturing"),
            ("📋", "فواتير", "bills"),
            ("💰", "إيرادات", "revenues")
        ]
        
        for icon, label, entry_type in categories:
            btn = QPushButton(f"{icon} {label}")
            btn.setFont(QFont("Arial", 14))
            btn.setFixedSize(200, 80)
            btn.clicked.connect(lambda checked, et=entry_type: self.open_entry_dialog(et))
            layout.addWidget(btn)
        
        # زر لإصدار التقارير (مع رمز سري)
        report_btn = QPushButton("📊 إصدار تقرير (رمز سري)")
        report_btn.setFont(QFont("Arial", 14))
        report_btn.setFixedSize(200, 80)
        report_btn.clicked.connect(self.request_report_pass)
        layout.addWidget(report_btn)
        
        # زر إغلاق التطبيق
        close_btn = QPushButton("🚪 إغلاق التطبيق")
        close_btn.setFont(QFont("Arial", 14))
        close_btn.setFixedSize(200, 80)
        close_btn.clicked.connect(QApplication.quit)
        layout.addWidget(close_btn)

        footer_label = QLabel("Developed by >>REMO_OX<<")
        footer_label.setFont(QFont("Arial", 12))
        footer_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(footer_label)
        
        widget.setLayout(layout)
    
    def open_entry_dialog(self, entry_type):
        dialog = EntryDialog(entry_type, self.user_name)
        dialog.exec_()
    
    def request_report_pass(self):
        entered_pass, ok = QInputDialog.getText(self, "رمز سري", "أدخل الرمز السري:", QLineEdit.Password)
        if ok:
            hashed_entered = sha256(entered_pass.encode()).hexdigest()
            stored_hash = sha256('sec5555'.encode()).hexdigest()#ضع الرقم السرى هنا
            if hashed_entered == stored_hash:
                self.open_report_dialog()
            else:
                QMessageBox.warning(self, "خطأ", "رمز سري خاطئ! لا يمكن فتح التقارير.")
    
    def open_report_dialog(self):
        dialog = ReportDialog(self.user_name)
        dialog.exec_()

# نافذة إدخال البيانات (مخصصة حسب النوع)
class EntryDialog(QDialog):
    def __init__(self, entry_type, user_name, parent=None):
        super().__init__(parent)
        self.user_name = user_name
        self.entry_type = entry_type
        self.setWindowTitle(f"إدخال {entry_type}")
        self.setGeometry(300, 300, 400, 400)
        
        self.layout = QFormLayout()
        self.create_fields()
        
        save_btn = QPushButton("حفظ")
        save_btn.clicked.connect(self.save_entry)
        self.layout.addWidget(save_btn)
        
        self.setLayout(self.layout)
    
    def create_fields(self):
        conn = sqlite3.connect('data.db')
        c = conn.cursor()
        
        if self.entry_type == "incoming_materials":
            c.execute("SELECT DISTINCT supplier_name FROM incoming_materials")
            suppliers = [row[0] for row in c.fetchall() if row[0]]
            self.supplier_combo = QComboBox()
            self.supplier_combo.addItems(suppliers)
            self.supplier_combo.setEditable(True)
            self.layout.addRow("اسم المورد:", self.supplier_combo)
            
            self.description_input = QTextEdit()
            self.layout.addRow("البيان:", self.description_input)
            
            self.quantity_input = QLineEdit()
            self.quantity_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("الكمية:", self.quantity_input)
            
            self.unit_price_input = QLineEdit()
            self.unit_price_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("سعر الوحدة:", self.unit_price_input)
            
            self.notes_input = QTextEdit()
            self.layout.addRow("ملاحظات:", self.notes_input)
        
        elif self.entry_type == "used_materials":
            c.execute("SELECT DISTINCT user_name FROM used_materials")
            users = [row[0] for row in c.fetchall() if row[0]]
            self.user_combo = QComboBox()
            self.user_combo.addItems(users)
            self.user_combo.setEditable(True)
            self.layout.addRow("اسم المستخدم:", self.user_combo)
            
            self.quantity_input = QLineEdit()
            self.quantity_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("الكمية:", self.quantity_input)
            
            self.notes_input = QTextEdit()
            self.layout.addRow("ملاحظات:", self.notes_input)
        
        elif self.entry_type == "manufacturing":
            c.execute("SELECT DISTINCT employee_name FROM manufacturing")
            employees = [row[0] for row in c.fetchall() if row[0]]
            self.employee_combo = QComboBox()
            self.employee_combo.addItems(employees)
            self.employee_combo.setEditable(True)
            self.layout.addRow("اسم الموظف:", self.employee_combo)
            
            self.amount_input = QLineEdit()
            self.amount_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("المبلغ:", self.amount_input)
            
            self.notes_input = QTextEdit()
            self.layout.addRow("ملاحظات:", self.notes_input)
        
        elif self.entry_type == "bills":
            c.execute("SELECT DISTINCT bill_entity FROM bills")
            entities = [row[0] for row in c.fetchall() if row[0]]
            self.entity_combo = QComboBox()
            self.entity_combo.addItems(entities)
            self.entity_combo.setEditable(True)
            self.layout.addRow("جهة الفاتورة:", self.entity_combo)
            
            self.amount_input = QLineEdit()
            self.amount_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("المبلغ:", self.amount_input)
            
            self.notes_input = QTextEdit()
            self.layout.addRow("ملاحظات:", self.notes_input)
        
        elif self.entry_type == "revenues":
            c.execute("SELECT DISTINCT client_name FROM revenues")
            clients = [row[0] for row in c.fetchall() if row[0]]
            self.client_combo = QComboBox()
            self.client_combo.addItems(clients)
            self.client_combo.setEditable(True)
            self.layout.addRow("اسم العميل:", self.client_combo)
            
            self.amount_input = QLineEdit()
            self.amount_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("المبلغ:", self.amount_input)
            
            self.work_done_input = QTextEdit()
            self.layout.addRow("ما تم عمله:", self.work_done_input)
            
            self.discount_input = QLineEdit()
            self.discount_input.setValidator(QDoubleValidator(0.0, 9999999.99, 2))
            self.layout.addRow("خصم خاص:", self.discount_input)
            
            self.notes_input = QTextEdit()
            self.layout.addRow("ملاحظات:", self.notes_input)
        
        conn.close()
    
    def save_entry(self):
        now = datetime.datetime.now()
        conn = sqlite3.connect('data.db')
        c = conn.cursor()
        
        try:
            if self.entry_type == "incoming_materials":
                supplier_name = self.supplier_combo.currentText()
                description = self.description_input.toPlainText()
                quantity = self.quantity_input.text()
                unit_price = self.unit_price_input.text()
                notes = self.notes_input.toPlainText()
                
                if supplier_name and description and quantity and unit_price:
                    quantity = float(quantity)
                    unit_price = float(unit_price)
                    total_price = quantity * unit_price
                    c.execute("INSERT INTO incoming_materials (supplier_name, description, quantity, unit_price, total_price, notes, user_name, entry_date, entry_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                              (supplier_name, description, quantity, unit_price, total_price, notes, self.user_name, 
                               now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                else:
                    raise ValueError("أدخل جميع الحقول الإلزامية!")
            
            elif self.entry_type == "used_materials":
                user_name_filter = self.user_combo.currentText()
                quantity = self.quantity_input.text()
                notes = self.notes_input.toPlainText()
                
                if user_name_filter and quantity:
                    quantity = float(quantity)
                    c.execute("INSERT INTO used_materials (user_name, quantity, notes, entry_date, entry_time) VALUES (?, ?, ?, ?, ?)",
                              (user_name_filter, quantity, notes, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                else:
                    raise ValueError("أدخل جميع الحقول الإلزامية!")
            
            elif self.entry_type == "manufacturing":
                employee_name = self.employee_combo.currentText()
                amount = self.amount_input.text()
                notes = self.notes_input.toPlainText()
                
                if employee_name and amount:
                    amount = float(amount)
                    c.execute("INSERT INTO manufacturing (employee_name, amount, notes, user_name, entry_date, entry_time) VALUES (?, ?, ?, ?, ?, ?)",
                              (employee_name, amount, notes, self.user_name, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                else:
                    raise ValueError("أدخل جميع الحقول الإلزامية!")
            
            elif self.entry_type == "bills":
                bill_entity = self.entity_combo.currentText()
                amount = self.amount_input.text()
                notes = self.notes_input.toPlainText()
                
                if bill_entity and amount:
                    amount = float(amount)
                    c.execute("INSERT INTO bills (bill_entity, amount, notes, user_name, entry_date, entry_time) VALUES (?, ?, ?, ?, ?, ?)",
                              (bill_entity, amount, notes, self.user_name, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                else:
                    raise ValueError("أدخل جميع الحقول الإلزامية!")
            
            elif self.entry_type == "revenues":
                client_name = self.client_combo.currentText()
                amount = self.amount_input.text()
                work_done = self.work_done_input.toPlainText()
                special_discount = self.discount_input.text() or "0"
                notes = self.notes_input.toPlainText()
                
                if client_name and amount and work_done:
                    amount = float(amount)
                    special_discount = float(special_discount)
                    c.execute("INSERT INTO revenues (client_name, amount, work_done, special_discount, notes, user_name, entry_date, entry_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                              (client_name, amount, work_done, special_discount, notes, self.user_name, 
                               now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")))
                else:
                    raise ValueError("أدخل جميع الحقول الإلزامية!")
            
            conn.commit()
            QMessageBox.information(self, "نجاح", "تم الحفظ!")
            self.accept()
        
        except ValueError as ve:
            QMessageBox.warning(self, "خطأ", str(ve))
        except sqlite3.Error as se:
            QMessageBox.warning(self, "خطأ", f"فشل الحفظ: {str(se)}")
        finally:
            conn.close()

# نافذة إصدار التقارير
class ReportDialog(QDialog):
    def __init__(self, user_name, parent=None):
        super().__init__(parent)
        self.user_name = user_name
        self.setWindowTitle("إصدار تقرير")
        self.setGeometry(300, 300, 900, 600)
        
        layout = QVBoxLayout()
        
        # نموذج إدخال البيانات
        form_layout = QFormLayout()
        
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-7))
        form_layout.addRow("تاريخ البداية:", self.start_date)
        
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        form_layout.addRow("تاريخ النهاية:", self.end_date)
        
        self.name_filter = QLineEdit()
        form_layout.addRow("فلتر الاسم (شخص/بند، اختياري):", self.name_filter)
        
        self.entry_type_combo = QComboBox()
        self.entry_type_combo.addItems(["جميع", "مواد واردة", "مواد مستخدمة", "مصنعية", "فواتير", "إيرادات"])
        form_layout.addRow("نوع البند:", self.entry_type_combo)
        
        self.details_filter = QLineEdit()
        form_layout.addRow("فلتر البيان/الملاحظات (اختياري):", self.details_filter)
        
        layout.addLayout(form_layout)
        
        generate_btn = QPushButton("إنشاء التقرير")
        generate_btn.clicked.connect(self.generate_report)
        layout.addWidget(generate_btn)
        
        # جدول لعرض النتائج
        self.report_table = QTableWidget()
        layout.addWidget(self.report_table)
        
        # زر التصدير
        export_btn = QPushButton("تصدير إلى Excel")
        export_btn.clicked.connect(self.export_report)
        layout.addWidget(export_btn)
        
        self.setLayout(layout)
        self.df = None
    
    def generate_report(self):
        params = {
            "start_date": self.start_date.date().toString("yyyy-MM-dd"),
            "end_date": self.end_date.date().toString("yyyy-MM-dd"),
            "name_filter": self.name_filter.text() or "",
            "entry_type": self.entry_type_combo.currentText(),
            "details_filter": self.details_filter.text() or ""
        }
        
        try:
            self.df = self.query_database(params)
            
            if self.df.empty:
                QMessageBox.information(self, "النتيجة", "لا توجد بيانات متاحة.")
                self.report_table.clear()
                return
            
            # عرض في الجدول
            self.report_table.setRowCount(len(self.df))
            self.report_table.setColumnCount(len(self.df.columns))
            self.report_table.setHorizontalHeaderLabels(self.df.columns)
            
            for i, row in self.df.iterrows():
                for j, value in enumerate(row):
                    self.report_table.setItem(i, j, QTableWidgetItem(str(value)))
            
            # ضبط عرض الأعمدة تلقائيًا
            self.report_table.resizeColumnsToContents()
            self.report_table.setSortingEnabled(True)
            
            QMessageBox.information(self, "نجاح", f"تم العثور على {len(self.df)} سجل.")
        
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"فشل إنشاء التقرير: {str(e)}")
    
    def query_database(self, params):
        conn = sqlite3.connect('data.db')
        dfs = []
        
        # قاموس لربط الأسماء العربية بالجداول
        table_mapping = {
            "مواد واردة": "incoming_materials",
            "مواد مستخدمة": "used_materials",
            "مصنعية": "manufacturing",
            "فواتير": "bills",
            "إيرادات": "revenues"
        }
        
        tables = {
            "incoming_materials": ["id", "supplier_name AS name", "description", "quantity", "unit_price", "total_price", "notes", "user_name", "entry_date", "entry_time"],
            "used_materials": ["id", "user_name AS name", "quantity", "notes", "entry_date", "entry_time"],
            "manufacturing": ["id", "employee_name AS name", "amount", "notes", "user_name", "entry_date", "entry_time"],
            "bills": ["id", "bill_entity AS name", "amount", "notes", "user_name", "entry_date", "entry_time"],
            "revenues": ["id", "client_name AS name", "amount", "work_done", "special_discount", "notes", "user_name", "entry_date", "entry_time"]
        }
        
        entry_type = params["entry_type"]
        if entry_type in table_mapping:
            table_names = [table_mapping[entry_type]]
        else:
            table_names = list(tables.keys())
        
        for table in table_names:
            columns = tables[table]
            query = f"SELECT {', '.join(columns)} FROM {table} WHERE 1=1"
            query_params = []
            
            if params["start_date"]:
                query += " AND entry_date >= ?"
                query_params.append(params["start_date"])
            if params["end_date"]:
                query += " AND entry_date <= ?"
                query_params.append(params["end_date"])
            if params["name_filter"]:
                query += " AND name LIKE ?"
                query_params.append(f"%{params['name_filter']}%")
            if params["details_filter"]:
                if table == "incoming_materials":
                    query += " AND (description LIKE ? OR notes LIKE ?)"
                elif table == "revenues":
                    query += " AND (work_done LIKE ? OR notes LIKE ?)"
                else:
                    query += " AND notes LIKE ?"
                query_params.extend([f"%{params['details_filter']}%"] * (2 if table in ["incoming_materials", "revenues"] else 1))
            
            temp_df = pd.read_sql_query(query, conn, params=query_params)
            temp_df['source_table'] = entry_type if entry_type else table_mapping.get(table, table)  # اسم الجدول بالعربية
            
            # إضافة عمود إجمالي المبلغ
            if table == "incoming_materials":
                temp_df['إجمالي المبلغ'] = temp_df['total_price']
            elif table == "revenues":
                temp_df['إجمالي المبلغ'] = temp_df['amount'].fillna(0) - temp_df['special_discount'].fillna(0)
            elif table in ["manufacturing", "bills"]:
                temp_df['إجمالي المبلغ'] = temp_df['amount'].fillna(0)
            else:
                temp_df['إجمالي المبلغ'] = 0
            
            dfs.append(temp_df)
        
        conn.close()
        if dfs:
            return pd.concat(dfs, ignore_index=True)
        return pd.DataFrame()
    
    def export_report(self):
        if self.df is not None and not self.df.empty:
            filename, _ = QFileDialog.getSaveFileName(self, "حفظ التقرير", "report.xlsx", "Excel Files (*.xlsx)")
            if filename:
                try:
                    self.df.to_excel(filename, index=False)
                    QMessageBox.information(self, "نجاح", f"تم تصدير التقرير إلى:\n{filename}")
                except Exception as e:
                    QMessageBox.warning(self, "خطأ", f"فشل التصدير: {str(e)}")
        else:
            QMessageBox.warning(self, "خطأ", "لا يوجد تقرير للتصدير!")

# تشغيل التطبيق
if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())