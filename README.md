# 🛒 Shop Billing & POS System

An industrial-grade, full-stack Point of Sale (POS) and inventory management system designed for small and medium-scale businesses. Built with **Flask**, **MySQL**, and **Bootstrap 5**, featuring real-time business analytics and automatic PDF receipt generation.

---

## 🌟 Key Features

- **Professional POS Terminal**: Optimized for fast billing with barcode scanner support.
- **Real-time Analytics**: Interactive dashboards with Sales/Profit graphs (Chart.js).
- **Inventory Management**: Full product CRUD with low-stock alerts and categories.
- **Smart Data Insights**: Auto-detection of sales trends, top-selling products, and peak days.
- **PDF Receipts**: Automated, printable invoices generated instantly via `jsPDF`.
- **Premium UI**: Modern appearance with smooth transitions and **Dark Mode**.
- **User Roles**: Secure Login for Admins (Full access) and Cashiers (POS only).

---

## 🚀 Installation & Setup

### 1. Prerequisites
Ensure you have the following installed on your Windows system:
- **XAMPP** (Apache and MySQL)
- **Python 3.10+**
- **Pip** (Python package manager)

### 2. Database Configuration
1. Start **Apache** and **MySQL** from the XAMPP Control Panel.
2. Open [phpMyAdmin](http://localhost/phpmyadmin/).
3. Click "New" and create a database named `billing_system`.
4. Select the database, go to the **Import** tab, and upload the `database.sql` file located in the project root.

### 3. Install Dependencies
Open your terminal/command prompt in the project folder and run:
```bash
pip install flask flask-mysql-connector flask-bcrypt flask-login flask-session reportlab pandas openpyxl
```

---

## 🏃 How to Run

1. **Start the Flask Server**:
   In your terminal, within the project directory, run:
   ```bash
   python app.py
   ```
2. **Access the App**:
   Navigate to `http://127.0.0.1:5000` in your web browser.

3. **First Run Setup**:
   On the first visit, the system will automatically show the **Setup Page**. 
   - Enter your Shop Name, Address, and Contact details.
   - Create your **Admin Account** username and password.
   - Once submitted, you are ready to log in!

---

## ⌨️ Keyboard Shortcuts (POS Screen)

| Shortcut | Action |
| :--- | :--- |
| **F8** | Finalize & Generate Bill |
| **F2** | Focus Search Bar |
| **ESC** | Clear Search / Close Modals |
| **Enter** | (In barcode field) Add product to bill |

---

## 🛠️ Technology Stack

- **Backend**: Python Flask
- **Database**: MySQL (via XAMPP)
- **Frontend**: HTML5, Vanilla CSS, JavaScript (jQuery)
- **Charts**: Chart.js
- **PDF**: jsPDF & jsPDF-autotable
- **Icons**: FontAwesome 6

---

## 📜 License
This project is built for professional use and intended for local deployment via XAMPP.

> **Note**: For production deployment, ensure you change the `SECRET_KEY` and `MYSQL_PASSWORD` in `app.py`.
