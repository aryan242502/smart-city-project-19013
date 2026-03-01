import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# ---------- DATABASE ----------
conn = sqlite3.connect("smart_city.db", check_same_thread=False)
c = conn.cursor()

# Users table
c.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    password TEXT,
    role TEXT
)
""")

# Infrastructure table
c.execute("""
CREATE TABLE IF NOT EXISTS infrastructure(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT,
    location TEXT,
    status TEXT
)
""")

# Complaints table
c.execute("""
CREATE TABLE IF NOT EXISTS complaints(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    description TEXT,
    location TEXT,
    latitude REAL,
    longitude REAL,
    photo TEXT,
    priority TEXT,
    status TEXT,
    created_at TEXT
)
""")

conn.commit()

# ---------- DEFAULT ADMIN ----------
c.execute("SELECT * FROM users WHERE username='admin'")
if not c.fetchone():
    c.execute("INSERT INTO users (username, password, role) VALUES ('admin','admin','Admin')")
    conn.commit()

# ---------- LOGIN ----------
st.set_page_config(page_title="Smart City Advanced", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 Smart City Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()

        if user:
            st.session_state.logged_in = True
            st.session_state.role = user[3]
            st.success("Login Successful")
            st.rerun()
        else:
            st.error("Invalid credentials")

    st.stop()

# ---------- MAIN SYSTEM ----------
st.title("🏙️ Smart City Infrastructure Management")

menu = st.sidebar.selectbox(
    "Menu",
    ["Dashboard", "Infrastructure", "Public Complaint", "Admin Panel"]
)

# ---------- DASHBOARD ----------
if menu == "Dashboard":
    st.subheader("Analytics Dashboard")

    df = pd.read_sql_query("SELECT * FROM complaints", conn)

    if not df.empty:
        st.bar_chart(df["category"].value_counts())
        st.bar_chart(df["status"].value_counts())
    else:
        st.info("No data yet")

# ---------- INFRASTRUCTURE ----------
elif menu == "Infrastructure":
    st.subheader("Add Infrastructure")

    infra_type = st.selectbox(
        "Type",
        ["Road", "Street Light", "Water Supply", "Drainage"]
    )

    location = st.text_input("Location")
    status = st.selectbox("Status", ["Working", "Needs Repair", "Critical"])

    if st.button("Add"):
        c.execute(
            "INSERT INTO infrastructure (type, location, status) VALUES (?, ?, ?)",
            (infra_type, location, status)
        )
        conn.commit()
        st.success("Added Successfully")

    st.subheader("Records")
    st.dataframe(pd.read_sql_query("SELECT * FROM infrastructure", conn))

# ---------- PUBLIC COMPLAINT ----------
elif menu == "Public Complaint":
    st.subheader("Register Complaint")

    category = st.selectbox(
        "Category",
        ["Road Damage", "Street Light Fault", "Water Issue", "Drainage Blockage"]
    )

    description = st.text_area("Problem Description")
    location = st.text_input("Location")

    st.write("📍 Map Location")
    latitude = st.number_input("Latitude", value=19.0760)
    longitude = st.number_input("Longitude", value=72.8777)

    photo = st.file_uploader("Upload Photo")

    # AI PRIORITY (Simple logic)
    if "Drainage" in category or "Water" in category:
        priority = "High"
    else:
        priority = "Medium"

    if st.button("Submit Complaint"):
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        c.execute("""
        INSERT INTO complaints 
        (category, description, location, latitude, longitude, photo, priority, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (category, description, location, latitude, longitude,
         str(photo), priority, "Pending", created_at))

        conn.commit()
        st.success(f"Complaint Submitted | Priority: {priority}")

    st.subheader("Complaint Records")
    st.dataframe(pd.read_sql_query("SELECT * FROM complaints", conn))

# ---------- ADMIN PANEL ----------
elif menu == "Admin Panel":

    if st.session_state.role != "Admin":
        st.error("Admin access only")
    else:
        st.subheader("Update Complaint Status")

        df = pd.read_sql_query("SELECT * FROM complaints", conn)
        st.dataframe(df)

        comp_id = st.number_input("Complaint ID", step=1)
        new_status = st.selectbox("Status", ["Pending", "In Progress", "Resolved"])

        if st.button("Update Status"):
            c.execute("UPDATE complaints SET status=? WHERE id=?", (new_status, comp_id))
            conn.commit()
            st.success("Status Updated")
