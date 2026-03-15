# 🏪 ShopFlow — Smart Retail System

## 📁 Files in this folder

| File               | Purpose                              |
|--------------------|--------------------------------------|
| customer_app.html  | Mobile customer app                  |
| admin.html         | Admin dashboard (desktop)            |
| db.js              | Shared database (localStorage)       |
| style.css          | Shared styles                        |
| server.py          | Python local server                  |
| START.bat          | Start server on Windows (double-click)|
| START.sh           | Start server on Mac/Linux            |

---

## 🚀 How to Run

### Windows
Double-click **START.bat**

### Mac / Linux
```bash
bash START.sh
```

### Any OS
```bash
python server.py
```

---

## 🌐 Host Online (Public Link)

Fastest option: **Render (free tier available)**

### 1) Push this project to GitHub
- Create a new GitHub repo
- Upload all files from this folder

### 2) Deploy on Render
- Open https://render.com
- Click **New +** → **Web Service**
- Connect your GitHub repo
- Set:
	- **Environment**: `Python`
	- **Start Command**: `python server.py`
	- **Build Command**: (leave empty)

### 3) Open your public URL
After deploy, Render gives a link like:

`https://your-app-name.onrender.com`

Use:
- Admin: `https://your-app-name.onrender.com/admin.html`
- Customer: `https://your-app-name.onrender.com/customer.html`

### Important note
`data.json` is local file storage. On free cloud instances, file changes may reset on restart/redeploy. For permanent production data, move to a real database (PostgreSQL/MongoDB/Supabase).

---

## 📱 Open on Phone

1. Run the server (above)
2. You'll see a URL like `http://192.168.1.5:8000`
3. Make sure phone is on **same WiFi** as computer
4. Open **Chrome** on phone
5. Type: `192.168.1.5:8000/customer_app.html`

---

## 🖥️ Admin Panel

Open in your computer browser:
`http://localhost:8000/admin.html`

---

## ✨ Features

### Customer App (Mobile)
- Sign in / Register with name + phone
- Personal account with order history
- Browse products with QR codes
- 📷 Camera QR scanner to add to cart
- Cart with GST calculation
- UPI / Card / Cash payment
- Receipt after payment
- Profile page with stats

### Admin Dashboard (Desktop)
- Overview with live stats
- Revenue & sales charts
- Analytics tab with charts
- Full product management (add/edit/delete/restock)
- Complete sales history + CSV export
- Customer list with spending data

---

*Both apps share the same database — data syncs in real time.*
