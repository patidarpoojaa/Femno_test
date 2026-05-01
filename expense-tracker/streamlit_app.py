import streamlit as st
import pandas as pd
from datetime import date
import sqlite3
import os
from contextlib import contextmanager
from backend.database import init_db, get_db

# Page config
st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")

# Initialize database
init_db()

st.title("💰 Personal Expense Tracker")

# Sidebar for adding new expenses
with st.sidebar:
    st.header("Add New Expense")
    with st.form("add_expense_form"):
        amount = st.number_input("Amount (INR)", min_value=0.01, format="%.2f")
        category = st.selectbox("Category", [
            "Food & Dining", "Transportation", "Shopping", "Entertainment", 
            "Housing", "Utilities", "Health & Fitness", "Travel", "Other"
        ])
        expense_date = st.date_input("Date", date.today())
        description = st.text_input("Description (Optional)")
        
        submitted = st.form_submit_button("Add Expense")
        
        if submitted:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO expenses (amount, category, description, date)
                    VALUES (?, ?, ?, ?)
                """, (amount, category, description, expense_date.strftime("%Y-%m-%d")))
                conn.commit()
            st.success("Expense added successfully!")
            # Rerun is usually not needed as Streamlit reruns on interaction, 
            # but if it doesn't show up immediately, we can use st.rerun()
            # st.rerun()

# Main area for viewing expenses
col1, col2 = st.columns([2, 1])

# Fetch data
with get_db() as conn:
    df = pd.read_sql_query("SELECT * FROM expenses ORDER BY date DESC, id DESC", conn)

with col1:
    st.subheader("Recent Expenses")
    
    # Filters
    filter_col1, filter_col2 = st.columns(2)
    with filter_col1:
        category_options = ["All"] + sorted(list(df['category'].unique())) if not df.empty else ["All"]
        selected_category = st.selectbox("Filter by Category", category_options)
    with filter_col2:
        sort_order = st.selectbox("Sort by Date", ["Newest First", "Oldest First"])
        
    # Apply filters
    filtered_df = df.copy()
    if selected_category != "All" and not filtered_df.empty:
        filtered_df = filtered_df[filtered_df['category'] == selected_category]
        
    if not filtered_df.empty:
        if sort_order == "Oldest First":
            filtered_df = filtered_df.sort_values(by=["date", "id"], ascending=[True, True])
        else:
            filtered_df = filtered_df.sort_values(by=["date", "id"], ascending=[False, False])
        
    if filtered_df.empty:
        st.info("No expenses found. Add some from the sidebar!")
    else:
        # Prepare display dataframe
        display_df = filtered_df[['date', 'category', 'description', 'amount']].copy()
        
        # Format columns for display
        display_df['amount_display'] = display_df['amount'].apply(lambda x: f"₹{x:,.2f}")
        
        # We display the formatted amount but keep the original for sorting if needed
        st.dataframe(
            display_df[['date', 'category', 'description', 'amount_display']],
            column_config={
                "date": "Date",
                "category": "Category",
                "description": "Description",
                "amount_display": "Amount"
            },
            use_container_width=True,
            hide_index=True
        )

with col2:
    st.subheader("Summary")
    if not df.empty:
        total_amount = df['amount'].sum()
        st.metric("Total Expenses", f"₹{total_amount:,.2f}")
        
        st.write("### Breakdown")
        summary_df = df.groupby('category')['amount'].sum().reset_index()
        summary_df = summary_df.sort_values(by='amount', ascending=False)
        
        # Display breakdown nicely
        for _, row in summary_df.iterrows():
            st.markdown(f"**{row['category']}**: ₹{row['amount']:,.2f}")
            
        # Chart
        st.write("### Spending by Category")
        chart_df = summary_df.set_index('category')
        st.bar_chart(chart_df)
    else:
        st.write("No data for summary yet.")
