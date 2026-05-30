# ImportBiz Manager - India to Nigeria Import Business App

A complete, production-ready web application for managing an import and distribution business. Built with **Python Flask** and **SQLite** — simple, fast, and runs locally on any computer or phone.

---

## What This App Does

| Feature | What It Means For You |
|---------|----------------------|
| **Dashboard** | See sales today, this month, stock value, and money owed at a glance |
| **Stock Management** | Track every part from India — cost price, selling price, quantity, low stock alerts |
| **Sales & Invoicing** | Record sales, generate printable invoices, track payment status |
| **Debtor Tracking** | See who owes money, their payment history, and send WhatsApp reminders |
| **Currency Converter** | Convert INR/USD to NGN instantly using any exchange rate |
| **Data Backup** | Download everything as a CSV file with one click |

---

## How to Run (Step by Step)

### Option 1: On Your Computer (Recommended)

**Step 1 — Install Python**
- Go to https://python.org/downloads
- Download Python 3.10 or newer
- During installation, **check "Add Python to PATH"**

**Step 2 — Install Flask**
Open your terminal/command prompt and type:
```
pip install flask
```

**Step 3 — Run the App**
1. Put `app.py` and the `templates` folder in the same folder
2. Open terminal in that folder
3. Type:
```
python app.py
```
4. Open your browser and go to: **http://localhost:5000**

The app will create a file called `business.db` — this is your database. Keep it safe!

### Option 2: On Your Phone (Using Termux)

1. Install **Termux** from the Play Store
2. Open Termux and type:
```
pkg install python
pip install flask
```
3. Copy `app.py` and the `templates` folder to your phone
4. Navigate to that folder in Termux and run:
```
python app.py
```
5. Open your phone browser to **http://localhost:5000**

---

## File Structure

```
importbiz/
├── app.py              # The main application (backend)
├── business.db         # Your SQLite database (created automatically)
├── templates/
│   └── index.html      # The entire frontend (single-page app)
└── README.md           # This file
```

---

## How to Use

### Adding New Stock (Shipment from India)
1. Click **"New Shipment"** on the dashboard or go to **Stock**
2. Fill in part number, name, cost price in INR or USD, exchange rate
3. The app automatically calculates the cost in NGN
4. Set selling price and quantity received
5. Click **Save to Stock**

### Recording a Sale
1. Click **"Record Sale"** on the dashboard or go to **Sales**
2. Enter customer name and phone number
3. Add items from your stock
4. Enter amount paid (if any)
5. The payment status updates automatically

### Tracking Debtors
1. Go to **Debtors** to see everyone who owes money
2. Click on a customer to see their invoices and payment history
3. Click **"Add Payment"** to record a new payment
4. Click **"Remind"** to send a WhatsApp message automatically

### Currency Converter
- On the **Stock** page, use the converter widget
- Enter amount in INR or USD, enter the current exchange rate
- Get instant NGN value

### Backup Your Data
- On the dashboard, click **"Download Backup (CSV)"**
- This saves ALL your data to a file on your computer/phone
- Do this regularly!

---

## Color Guide

| Color | Meaning |
|-------|---------|
| **Green** | Money coming in, profits, fully paid |
| **Red** | Money owed, low stock, debts |
| **Blue** | Navigation, stock, general info |
| **Yellow/Gold** | Partial payments, warnings |

---

## Tips

- The app works perfectly on phones — great for using in the warehouse
- All data is stored locally in `business.db` — no internet needed
- Set the exchange rate to match the current black market or official rate
- Low stock items turn red when quantity drops below 5 (you can change this per item)
- Invoice numbers are generated automatically (e.g., INV-20250528-143022)

---

## Need Help?

If the app won't start:
1. Make sure Python is installed correctly
2. Make sure Flask is installed (`pip install flask`)
3. Make sure `app.py` and `templates/index.html` are in the same folder
4. Check that port 5000 is not being used by another program

---

Built for simplicity. No technical knowledge required.
