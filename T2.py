import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import plotly.express as px

import utils.transport
import utils.session
# --- Database Setup ---
conn = sqlite3.connect("laundry.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT,
    phone TEXT,
    clothes_count INTEGER,
    price_per_cloth REAL,
    total_price REAL,
    date TEXT,
    status TEXT
)''')
conn.commit()

# --- Streamlit Page Config ---
st.set_page_config(page_title="Dress Managment System", page_icon="", layout="wide")

# --- Custom Background and Styling ---
st.markdown("""
    <style>
    body {
        background-image: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        font-family: 'Segoe UI', sans-serif;
    }
    .main {
        background-color: rgba(255, 255, 255, 0.7);
        padding: 30px;
        border-radius: 20px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.1);
        backdrop-filter: blur(10px);
    }
    .stButton>button {
        background-color: #3B82F6;
        color: white;
        border: None;
        border-radius: 8px;
        padding: 10px 20px;
        transition: 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #2563EB;
        transform: scale(1.02);
    }
    .metric-label {
        color: #4B5563;
        font-size: 16px;
    }
    .metric-value {
        color: #1F2937;
        font-size: 24px;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# --- Status Badge Renderer ---
def render_status(status):
    color_map = {
        "Pending": "#F59E0B",
        "Completed": "#10B981",
        "Delivered": "#3B82F6",
        "Cancelled": "#EF4444"
    }
    color = color_map.get(status, "#6B7280")
    return f"<span style='color:white; background-color:{color}; padding:4px 10px; border-radius:10px;'>{status}</span>"

# --- Load Orders Data ---
df = pd.read_sql_query("SELECT * FROM orders", conn)

# --- Header ---
st.markdown("<h1 style='color:#111827;'> Dress cleaning Management System </h1>", unsafe_allow_html=True)
st.markdown('<div class="main">', unsafe_allow_html=True)

# --- Tabs Layout ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "➕ Add Order", "📋 View Orders", "✏️ Update Status", "❌ Delete Order", "📊 Dashboard"
])

# --- Tab 1: Add Order ---
with tab1:
    st.subheader("➕ Add New Laundry Order")
    with st.form("add_order_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Customer Name")
            phone = st.text_input("Phone Number")
        with col2:
            clothes = st.number_input("Clothes Count", min_value=1)
            price = st.number_input("Price per Cloth", min_value=0.0)
        submit = st.form_submit_button("✅ Add Order")

        if submit:
            if not name or not phone:
                st.error("Please fill in all required fields.")
            else:
                total = clothes * price
                date = datetime.now().strftime("%Y-%m-%d %H:%M")
                c.execute("""INSERT INTO orders (customer_name, phone, clothes_count, price_per_cloth, total_price, date, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                          (name, phone, clothes, price, total, date, "Pending"))
                conn.commit()
                st.success("✅ Order Added Successfully!")
                st.experimental_rerun()

# --- Tab 2: View Orders ---
with tab2:
    st.subheader("📋 All Laundry Orders")
    with st.expander("🔎 Filter Options", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.selectbox("Filter by Status", ["All"] + df["status"].unique().tolist())
        with col2:
            search_name = st.text_input("Search by Name")
        with col3:
            search_phone = st.text_input("Search by Phone")

        filtered_df = df.copy()
        if status_filter != "All":
            filtered_df = filtered_df[filtered_df['status'] == status_filter]
        if search_name:
            filtered_df = filtered_df[filtered_df['customer_name'].str.contains(search_name, case=False)]
        if search_phone:
            filtered_df = filtered_df[filtered_df['phone'].str.contains(search_phone)]

    if not filtered_df.empty:
        filtered_df['status'] = filtered_df['status'].apply(lambda x: render_status(x))
        st.write(filtered_df.to_html(escape=False, index=False), unsafe_allow_html=True)
    else:
        st.info("No matching orders found.")

    st.download_button("⬇️ Download Orders CSV", data=filtered_df.to_csv(index=False), file_name="orders.csv", mime="text/csv")

# --- Tab 3: Update Status ---
with tab3:
    st.subheader("✏️ Update Order Status")
    with st.form("update_status_form"):
        order_id = st.number_input("Order ID", min_value=1, step=1)
        new_status = st.selectbox("New Status", ["Pending", "Completed", "Delivered", "Cancelled"])
        update = st.form_submit_button("🔁 Update Status")
    if update:
        c.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        conn.commit()
        st.success("✅ Order status updated.")
        st.rerun()

# --- Tab 4: Delete Order ---
with tab4:
    st.subheader("❌ Delete Order")
    with st.form("delete_form"):
        del_id = st.number_input("Enter Order ID to Delete", min_value=1, step=1)
        del_btn = st.form_submit_button("🗑️ Delete")
        if del_btn:
            c.execute("DELETE FROM orders WHERE id = ?", (del_id,))
            conn.commit()
            st.warning("⚠️ Order has been deleted.")
            st.experimental_rerun()

# --- Tab 5: Dashboard ---
with tab5:
    st.subheader("📊 Analytics Dashboard")
    col1, col2, col3 = st.columns(3)
    col1.metric("📦 Total Orders", len(df))
    col2.metric("⏳ Pending", df[df["status"].str.contains("Pending")].shape[0])
    col3.metric("✅ Completed", df[df["status"].str.contains("Completed")].shape[0])

    if not df.empty:
        status_df = df.copy()
        status_df['status'] = status_df['status'].str.extract('>(.*?)<')

        pie = px.pie(status_df, names="status", title="Order Status Breakdown", color_discrete_sequence=px.colors.qualitative.Safe)
        bar = px.bar(status_df.groupby("status")["total_price"].sum().reset_index(),
                     x="status", y="total_price", title="Total Revenue by Status",
                     color="status", color_discrete_sequence=px.colors.sequential.RdBu)

        st.plotly_chart(pie, use_container_width=True)
        st.plotly_chart(bar, use_container_width=True)
    else:
        st.info("No data available for visualization.")

# --- Close Main Container ---
st.markdown('</div>', unsafe_allow_html=True)
