import streamlit as st
import pandas as pd
from datetime import date
import hashlib
import hmac

from database import (
    get_medicines,
    add_medicine,
    search_medicine,
    update_medicine,
    delete_medicine,
    get_expiry_alerts,
    get_daily_sales,
    create_sale,
    get_sales_history,
    get_sale_details
)

# PAGE CONFIGURATION
st.set_page_config(
    page_title="MediPlus Pharmacy",
    page_icon="💊",
    layout="wide"
)
# ADMIN LOGIN
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔐 MediPlus Admin Login")
    st.write("Authorized personnel only")

    username = st.text_input("Admin Username")
    password = st.text_input("Admin Password", type="password")

    if st.button("Login"):
        if (
            hmac.compare_digest(username, st.secrets["ADMIN_USERNAME"])
            and hmac.compare_digest(password, st.secrets["ADMIN_PASSWORD"])
        ):
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("Invalid username or password")

    st.stop()

if st.sidebar.button("Logout"):
    st.session_state.authenticated = False
    st.rerun()

# SIDEBAR
st.sidebar.title("💊 MediPlus Pharmacy")
st.sidebar.caption("Your Health, Our Priority.")
st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Medicine",
        "Search Medicine",
        "Update Medicine",
        "Delete Medicine",
        "Expiry Alerts",
        "Daily Sales",
        "New Sale",
        "Sales History"
    ]
)

st.sidebar.divider()
st.sidebar.caption("MediPlus Pharmacy Management System")
st.sidebar.write("📍 Pharmacy Management")


# ==========================
# DASHBOARD
# ==========================

if page == "Dashboard":

    st.title("💊 MediPlus Pharmacy")
    st.subheader("Inventory Dashboard")
    st.write("Welcome to MediPlus Pharmacy Management System.")

    medicines = get_medicines()

    if medicines:

        df = pd.DataFrame(
            medicines,
            columns=[
                "Medicine ID",
                "Name",
                "Category",
                "Manufacturer",
                "Price",
                "Quantity",
                "Expiry Date"
            ]
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Medicines", len(medicines))
        col2.metric("Total Stock", sum(m[5] for m in medicines))
        col3.metric(
            "Stock Value",
            f"Rs. {sum(m[4] * m[5] for m in medicines):,.2f}"
        )

        st.divider()
        st.subheader("Medicine Inventory")
        st.dataframe(df, use_container_width=True)

    else:
        st.info("No medicines available.")


# ==========================
# ADD MEDICINE
# ==========================

elif page == "Add Medicine":

    st.title("➕ Add New Medicine")

    with st.form("add_medicine_form"):

        name = st.text_input("Medicine Name")
        category = st.text_input("Category")
        manufacturer = st.text_input("Manufacturer")
        price = st.number_input("Price", min_value=0.01, step=1.0)
        quantity = st.number_input("Quantity", min_value=0, step=1)
        expiry_date = st.date_input(
            "Expiry Date",
            min_value=date.today()
        )

        submitted = st.form_submit_button("Add Medicine")

        if submitted:

            if name.strip():

                add_medicine(
                    name,
                    category,
                    manufacturer,
                    price,
                    quantity,
                    expiry_date.isoformat()
                )

                st.success("Medicine added successfully!")
                st.rerun()

            else:
                st.error("Please enter medicine name.")


# ==========================
# SEARCH MEDICINE
# ==========================

elif page == "Search Medicine":

    st.title("🔍 Search Medicine")

    search_name = st.text_input("Enter Medicine Name")

    if search_name:

        results = search_medicine(search_name)

        if results:

            df = pd.DataFrame(
                results,
                columns=[
                    "Medicine ID",
                    "Name",
                    "Category",
                    "Manufacturer",
                    "Price",
                    "Quantity",
                    "Expiry Date"
                ]
            )

            st.dataframe(df, use_container_width=True)

        else:
            st.warning("Medicine not found.")


# ==========================
# UPDATE MEDICINE
# ==========================

elif page == "Update Medicine":

    st.title("✏️ Update Medicine")

    medicines = get_medicines()

    if medicines:

        options = {
            f"{m[1]} (ID: {m[0]})": m
            for m in medicines
        }

        selected = st.selectbox(
            "Select Medicine",
            list(options.keys())
        )

        medicine = options[selected]

        with st.form("update_form"):

            name = st.text_input("Name", value=medicine[1])

            category = st.text_input(
                "Category",
                value=medicine[2] or ""
            )

            manufacturer = st.text_input(
                "Manufacturer",
                value=medicine[3] or ""
            )

            price = st.number_input(
                "Price",
                min_value=0.01,
                value=float(medicine[4]),
                step=1.0
            )

            quantity = st.number_input(
                "Quantity",
                min_value=0,
                value=int(medicine[5]),
                step=1
            )

            expiry = st.date_input(
                "Expiry Date",
                value=date.fromisoformat(medicine[6])
            )

            submitted = st.form_submit_button("Update Medicine")

            if submitted:

                if name.strip():

                    update_medicine(
                        medicine[0],
                        name,
                        category,
                        manufacturer,
                        price,
                        quantity,
                        expiry.isoformat()
                    )

                    st.success("Medicine updated successfully!")
                    st.rerun()

                else:
                    st.error("Medicine name cannot be empty.")

    else:
        st.info("No medicines available.")


# ==========================
# DELETE MEDICINE
# ==========================

elif page == "Delete Medicine":

    st.title("🗑️ Delete Medicine")

    medicines = get_medicines()

    if medicines:

        options = {
            f"{m[1]} (ID: {m[0]})": m[0]
            for m in medicines
        }

        selected = st.selectbox(
            "Select Medicine",
            list(options.keys())
        )

        confirm = st.checkbox(
            "I confirm that I want to delete this medicine."
        )

        if st.button("Delete Medicine"):

            if confirm:

                try:

                    delete_medicine(options[selected])

                    st.success("Medicine deleted successfully!")
                    st.rerun()

                except ValueError as e:
                    st.error(str(e))

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No medicines available.")


# ==========================
# EXPIRY ALERTS
# ==========================

elif page == "Expiry Alerts":

    st.title("⚠️ Medicine Expiry Alerts")

    alerts = get_expiry_alerts()

    if alerts:

        for item in alerts:

            name, quantity, expiry = item

            st.warning(
                f"{name} | Stock: {quantity} | Expiry Date: {expiry}"
            )

    else:
        st.success("No medicines expiring within 30 days.")


# ==========================
# DAILY SALES
# ==========================

elif page == "Daily Sales":

    st.title("📈 Daily Sales Report")

    sales = get_daily_sales()

    if sales:

        for sale in sales:

            sale_date, transactions, revenue = sale

            col1, col2, col3 = st.columns(3)

            col1.metric("Date", sale_date)
            col2.metric("Transactions", transactions)
            col3.metric("Revenue", f"Rs. {revenue:,.2f}")

    else:
        st.info("No sales recorded today.")


# ==========================
# NEW SALE
# ==========================

elif page == "New Sale":

    st.title("🛒 New Sale")
    st.caption("Sell multiple medicines in one transaction.")

    medicines = get_medicines()

    available = [m for m in medicines if m[5] > 0]

    if "cart" not in st.session_state:
        st.session_state.cart = []

    if available:

        options = {
            f"{m[1]} (Stock: {m[5]})": m
            for m in available
        }

        selected = st.selectbox(
            "Select Medicine",
            list(options.keys())
        )

        medicine = options[selected]

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            max_value=int(medicine[5]),
            step=1
        )

        if st.button("Add to Cart"):

            existing = next(
                (
                    item for item in st.session_state.cart
                    if item["medicine_id"] == medicine[0]
                ),
                None
            )

            if existing:

                new_quantity = existing["quantity"] + int(quantity)

                if new_quantity > medicine[5]:
                    st.error("Not enough stock!")

                else:
                    existing["quantity"] = new_quantity
                    st.success("Cart updated!")

            else:

                st.session_state.cart.append({
                    "medicine_id": medicine[0],
                    "name": medicine[1],
                    "price": medicine[4],
                    "quantity": int(quantity)
                })

                st.success("Medicine added to cart!")

    else:
        st.warning("No medicines available in stock.")

    st.divider()
    st.subheader("🛍️ Shopping Cart")

    if st.session_state.cart:

        total = 0

        for item in st.session_state.cart:

            subtotal = item["price"] * item["quantity"]
            total += subtotal

            st.write(
                f"**{item['name']}** | "
                f"Quantity: {item['quantity']} | "
                f"Subtotal: Rs. {subtotal:,.2f}"
            )

        st.metric("Grand Total", f"Rs. {total:,.2f}")

        if st.button("Clear Cart"):

            st.session_state.cart = []
            st.rerun()

        if st.button("Generate Complete Bill"):

            try:

                receipt = create_sale(st.session_state.cart)

                st.session_state["last_receipt"] = receipt
                st.session_state.cart = []

                st.success("Complete bill generated!")
                st.rerun()

            except Exception as e:
                st.error(str(e))

    else:
        st.info("Your cart is empty.")

    # RECEIPT

    if "last_receipt" in st.session_state:

        st.divider()
        st.subheader(" Latest Sales Receipt")

        receipt = st.session_state["last_receipt"]

        st.write("**MEDIPLUS PHARMACY**")
        st.caption("Your Health, Our Priority.")

        st.write(f"Receipt No: {receipt['sale_id']}")
        st.write(f"Date: {receipt['sale_date']}")

        lines = [
            "MEDIPLUS PHARMACY",
            "Your Health, Our Priority.",
            f"Receipt No: {receipt['sale_id']}",
            f"Date: {receipt['sale_date']}",
            "",
            "MEDICINES:"
        ]

        for item in receipt["items"]:

            st.write(
                f"{item['name']} | "
                f"Qty: {item['quantity']} | "
                f"Price: Rs. {item['price']:.2f} | "
                f"Subtotal: Rs. {item['subtotal']:.2f}"
            )

            lines.append(
                f"{item['name']} | Qty: {item['quantity']} | "
                f"Price: Rs. {item['price']:.2f} | "
                f"Subtotal: Rs. {item['subtotal']:.2f}"
            )

        st.metric(
            "Grand Total",
            f"Rs. {receipt['total_amount']:,.2f}"
        )

        lines.append(
            f"Grand Total: Rs. {receipt['total_amount']:.2f}"
        )

        st.download_button(
            "📥 Download Receipt",
            data="\n".join(lines),
            file_name=f"Receipt_{receipt['sale_id']}.txt",
            mime="text/plain"
        )


# ==========================
# SALES HISTORY
# ==========================

elif page == "Sales History":

    st.title("📜 Sales History")

    sales = get_sales_history()

    if sales:

        total_sales = len(sales)
        total_revenue = sum(sale[2] for sale in sales)

        col1, col2 = st.columns(2)

        col1.metric("Total Transactions", total_sales)

        col2.metric(
            "Total Revenue",
            f"Rs. {total_revenue:,.2f}"
        )

        st.divider()

        for sale in sales:

            sale_id, sale_date, total_amount = sale

            with st.expander(
                f"Receipt #{sale_id} - Rs. {total_amount:,.2f}"
            ):

                st.write(f"**Date:** {sale_date}")
                st.write(f"**Total:** Rs. {total_amount:,.2f}")

                details = get_sale_details(sale_id)

                st.subheader("Medicines Sold")

                for item in details:

                    name, quantity, price, subtotal = item

                    st.write(
                        f"{name} | Quantity: {quantity} | "
                        f"Price: Rs. {price:.2f} | "
                        f"Subtotal: Rs. {subtotal:.2f}"
                    )

    else:
        st.info("No sales history available.")
