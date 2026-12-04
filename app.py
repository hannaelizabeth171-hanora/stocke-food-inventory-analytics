import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from database import (
    initialize_database,
    add_product,
    get_products,
    add_batch,
    get_inventory,
    get_sales,
    record_sale,
    load_demo_data
)

from analytics import (
    calculate_expiry_risk,
    calculate_summary,
    calculate_sales_summary
)


# PAGE CONFIGURATION
st.set_page_config(
    page_title="STOCKÉ🧾🛒",
    page_icon="🧾🛒",
    layout="wide"
)


# INITIALIZE DATABASE
initialize_database()
load_demo_data()


# CUSTOM STYLE
st.sidebar.markdown("""
<div class="brand">
    <h1>STOCKÉ</h1>
    <p>Smarter Stock,Fresher Choices.</p>
</div>
""", unsafe_allow_html=True)


# SIDEBAR
st.sidebar.title("STOCKÉ")
st.sidebar.caption("Food Inventory Analytics System")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Inventory Management",
        "Record Sales",
        "Expiry Risk Analysis",
        "Sales Analytics",
        "About Project"
    ]
)


# GET DATA
inventory = get_inventory()
sales = get_sales()

analysis = calculate_expiry_risk(inventory, sales)
summary = calculate_summary(analysis)


# ------------------------------------------------
# PAGE 1: OVERVIEW
# ------------------------------------------------

if page == "Overview":

    st.title("STOCKÉ Dashboard 🥬")
    st.write(
        "Monitor food inventory, expiry risks and potential stock wastage."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Stock",
        f"{summary['total_stock']} units"
    )

    col2.metric(
        "At-Risk Batches",
        summary["at_risk"]
    )

    col3.metric(
        "Expired Stock",
        f"{summary['expired']} units"
    )

    col4.metric(
        "Estimated Loss",
        f"₹{summary['estimated_loss']:,.2f}"
    )

    st.divider()

    st.subheader("Inventory by Category")

    if not inventory.empty:

        category_data = (
            inventory.groupby("category")["quantity"]
            .sum()
            .reset_index()
        )

        fig = px.pie(
            category_data,
            names="category",
            values="quantity",
            hole=0.45,
            title="Stock Distribution"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Products Requiring Attention")

    if not analysis.empty:

        attention = analysis[
            analysis["risk_level"].isin(
                ["Expired", "Critical", "High"]
            )
        ]

        st.dataframe(
            attention[
                [
                    "product_name",
                    "batch_code",
                    "quantity",
                    "days_remaining",
                    "risk_level",
                    "estimated_loss"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No inventory records available.")


# ------------------------------------------------
# PAGE 2: INVENTORY MANAGEMENT
# ------------------------------------------------

elif page == "Inventory Management":

    st.title("📦 Inventory Management")

    st.subheader("Current Inventory")

    st.dataframe(
        inventory,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Add New Product")

    with st.form("product_form"):

        name = st.text_input("Product Name")
        category = st.selectbox(
            "Category",
            ["Dairy", "Bakery", "Fruits", "Vegetables",
             "Beverages", "Other"]
        )

        unit = st.selectbox(
            "Unit",
            ["Pieces", "Kg", "Litres", "Cartons",
             "Bottles", "Packs", "Loaves", "Cups"]
        )

        selling_price = st.number_input(
            "Selling Price (₹)", min_value=0.0
        )

        cost_price = st.number_input(
            "Cost Price (₹)", min_value=0.0
        )

        submitted = st.form_submit_button("Add Product")

        if submitted:

            if not name.strip():
                st.error("Please enter a product name.")

            elif cost_price > selling_price:
                st.error("Cost price cannot exceed selling price.")

            else:
                try:
                    add_product(
                        name.strip(),
                        category,
                        unit,
                        selling_price,
                        cost_price
                    )

                    st.success("Product added successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Unable to add product: {e}")

    st.divider()

    st.subheader("Add Stock Batch")

    products = get_products()

    if products:

        product_options = {
            product[1]: product[0]
            for product in products
        }

        with st.form("batch_form"):

            selected_product = st.selectbox(
                "Select Product",
                list(product_options.keys())
            )

            batch_code = st.text_input("Batch Code")

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                step=1
            )

            received_date = st.date_input(
                "Received Date",
                value=date.today()
            )

            expiry_date = st.date_input(
                "Expiry Date",
                min_value=date.today()
            )

            submitted = st.form_submit_button("Add Batch")

            if submitted:

                if not batch_code.strip():
                    st.error("Enter a batch code.")

                elif expiry_date <= received_date:
                    st.error("Expiry date must be after received date.")

                else:
                    try:
                        add_batch(
                            product_options[selected_product],
                            batch_code.strip(),
                            quantity,
                            received_date.isoformat(),
                            expiry_date.isoformat()
                        )

                        st.success("Stock batch added!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Unable to add batch: {e}")


# ------------------------------------------------
# PAGE 3: RECORD SALES
# ------------------------------------------------

elif page == "Record Sales":

    st.title("🛒 Record Sales")

    products = get_products()

    if products:

        product_options = {
            product[1]: product
            for product in products
        }

        with st.form("sales_form"):

            selected_name = st.selectbox(
                "Product",
                list(product_options.keys())
            )

            selected_product = product_options[selected_name]

            quantity = st.number_input(
                "Quantity Sold",
                min_value=1,
                step=1
            )

            sale_date = st.date_input(
                "Sale Date",
                value=date.today()
            )

            unit_price = st.number_input(
                "Selling Price per Unit (₹)",
                min_value=0.0,
                value=float(selected_product[4])
            )

            submitted = st.form_submit_button("Record Sale")

            if submitted:

                try:

                    record_sale(
                        selected_product[0],
                        quantity,
                        sale_date.isoformat(),
                        unit_price
                    )

                    st.success("Sale recorded successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    st.subheader("Recent Sales")

    st.dataframe(
        sales.sort_values(
            "sale_date", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------------
# PAGE 4: EXPIRY RISK ANALYSIS
# ------------------------------------------------

elif page == "Expiry Risk Analysis":

    st.title("⚠️ Expiry Risk Analysis")

    st.write(
        "Identify products that may remain unsold before their expiry dates."
    )

    if not analysis.empty:

        risk_filter = st.multiselect(
            "Filter by Risk Level",
            ["Expired", "Critical", "High", "Medium", "Low"],
            default=["Expired", "Critical", "High", "Medium", "Low"]
        )

        filtered = analysis[
            analysis["risk_level"].isin(risk_filter)
        ]

        st.dataframe(
            filtered[
                [
                    "product_name",
                    "batch_code",
                    "quantity",
                    "expiry_date",
                    "days_remaining",
                    "avg_daily_sales",
                    "expected_demand",
                    "projected_unsold",
                    "estimated_loss",
                    "risk_level"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Risk Distribution")

        risk_counts = (
            analysis["risk_level"]
            .value_counts()
            .reset_index()
        )

        risk_counts.columns = ["Risk Level", "Batches"]

        fig = px.bar(
            risk_counts,
            x="Risk Level",
            y="Batches",
            color="Risk Level",
            title="Inventory Expiry Risk"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Suggested Actions")

        for _, row in analysis.iterrows():

            if row["risk_level"] == "Expired":
                st.error(
                    f"{row['product_name']} ({row['batch_code']}): "
                    "Expired stock. Remove from sale and follow safe disposal procedures."
                )

            elif row["risk_level"] == "Critical":
                st.warning(
                    f"{row['product_name']} ({row['batch_code']}): "
                    "Expires very soon. Review stock urgently."
                )

            elif row["risk_level"] == "High":
                st.warning(
                    f"{row['product_name']} ({row['batch_code']}): "
                    "Consider a promotion or discount if appropriate."
                )

            elif row["risk_level"] == "Medium":
                st.info(
                    f"{row['product_name']} ({row['batch_code']}): "
                    "Monitor sales and stock movement."
                )

    else:
        st.info("No inventory data available.")


# ------------------------------------------------
# PAGE 5: SALES ANALYTICS
# ------------------------------------------------

elif page == "Sales Analytics":

    st.title("📊 Sales Analytics")

    if not sales.empty:

        sales_summary = calculate_sales_summary(sales)

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Units Sold",
            int(sales["quantity"].sum())
        )

        col2.metric(
            "Total Revenue",
            f"₹{sales['revenue'].sum():,.2f}"
        )

        st.divider()

        st.subheader("Revenue by Product")

        fig = px.bar(
            sales_summary,
            x="product_name",
            y="revenue",
            color="product_name",
            title="Product-wise Revenue"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Sales Trend")

        sales["sale_date"] = pd.to_datetime(sales["sale_date"])

        daily_sales = (
            sales.groupby("sale_date")["quantity"]
            .sum()
            .reset_index()
        )

        fig = px.line(
            daily_sales,
            x="sale_date",
            y="quantity",
            markers=True,
            title="Daily Sales Quantity"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Product Sales Summary")

        st.dataframe(
            sales_summary,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No sales data available yet.")


# ------------------------------------------------
# PAGE 6: ABOUT PROJECT
# ------------------------------------------------

elif page == "About Project":

    st.title("About STOCKÉ ")

    st.write("""
    STOCKÉ is a Python-based food inventory analytics application.

    It helps retailers monitor stock, analyse sales patterns,
    identify expiry risks and estimate potential financial losses.

    **Main Features**

    - Inventory and batch management
    - Food expiry monitoring
    - Sales analytics
    - FEFO stock handling
    - Estimated unsold stock calculation
    - Financial loss estimation
    - Interactive dashboard

    **Technologies Used**

    - Python
    - Pandas
    - NumPy
    - SQLite
    - Plotly
    - Streamlit

    **Analytics Method**

    The current version uses average recent daily sales
    to estimate expected demand before each batch expires.

    This is a rule-based analytical estimate, not a trained
    machine learning prediction model.
    """)