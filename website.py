import streamlit as st
from datetime import datetime
from app import calculate_budget, calculate_payoff, setup_database, save_budget
import sqlite3
from pathlib import Path
import altair as alt
st.set_page_config(layout="wide")

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
        }
        div[data-testid="stTable"] table {
                font-size: 1.1rem;
        }
    </style>
    <h1 style="text-align: center; font-family: Georgia, serif;
               font-weight: 600; letter-spacing: 1px; margin-top: 0;">
        Budget Tracker
    </h1>
    """,
    unsafe_allow_html=True
)

if "budget_month" not in st.session_state:
    st.session_state.budget_month = "January"

if "budget_year" not in st.session_state:
    st.session_state.budget_year = datetime.now().year

if "budget_income" not in st.session_state:
    st.session_state.budget_income = 0.0


def remember_month():
    st.session_state.budget_month = st.session_state.month_input


def remember_year():
    st.session_state.budget_year = st.session_state.year_input


def remember_income():
    st.session_state.budget_income = st.session_state.income_input

navigation_column, content_column = st.columns([1, 5])

with navigation_column:
    st.markdown(
        """
        <style>
            .st-key-main_navigation {
                padding-top: 100px;
            }
            .st-key-main_navigation label p {
                font-size: 1.15rem;
            }
            .st-key-month_input label p,
            .st-key-year_input label p {
            font-size: 1.1rem;
            }

            .st-key-month_input [data-baseweb="select"],
            .st-key-year_input [data-baseweb="select"] {
            font-size: 1.1rem;
            }
        </style>
        """,
        unsafe_allow_html=True
    )

    page = st.radio(
        "Navigation",
        ["Create budget", "Summary", "Past budgets"],
        key="main_navigation"
    )

month_name = st.session_state.budget_month
year = st.session_state.budget_year
income = st.session_state.budget_income

with content_column:
    if page == "Create budget":
        st.subheader("Create budget")
        current_year = datetime.now().year

        month_column, year_column = st.columns(2)

        with month_column:
            months = [
                "January", "February", "March", "April",
                "May", "June", "July", "August",
                "September", "October", "November", "December"
            ]

            month_name = st.selectbox(
                "Choose a month",
                months,
                index=months.index(st.session_state.budget_month),
                key="month_input",
                on_change=remember_month
            )

        with year_column:
            years = list(range(current_year - 5, current_year + 6))

            year = st.selectbox(
                "Choose a year",
                years,
                index=years.index(st.session_state.budget_year),
                key="year_input",
                on_change=remember_year
            )

        with st.container(border=True):
            st.subheader("Monthly income")
            income = st.number_input(
                "Enter your monthly income",
                min_value=0.0,
                value=st.session_state.budget_income,
                step=100.0,
                format="%.2f",
                key="income_input",
                on_change=remember_income
            )

        st.subheader("Expenses")

        selected_month_number = datetime.strptime(month_name, "%B").month
        selected_month = f"{year}-{selected_month_number:02d}"

        setup_database()
        database_path = Path(__file__).resolve().with_name("budget.db")

        def get_previous_expenses(month):
            with sqlite3.connect(database_path) as connection:
                previous = connection.execute(
                    """
                    SELECT id, month FROM budget
                    WHERE month < ?
                    ORDER BY month DESC
                    LIMIT 1
                    """,
                    (month,)
                ).fetchone()

                if previous is None:
                    return None, []

                budget_id, previous_month = previous
                expenses = connection.execute(
                    """
                    SELECT name, amount FROM expenses
                    WHERE budget_id = ?
                    ORDER BY id
                    """,
                    (budget_id,)
                ).fetchall()

                return previous_month, expenses


        if "expenses" not in st.session_state:
            previous_month, previous_expenses = get_previous_expenses(selected_month)
            st.session_state.expenses = previous_expenses
            st.session_state.expenses_month = selected_month

            if previous_month:
                st.info(f"Expenses copied from the saved budget for {previous_month}.")

        if "expenses_month" not in st.session_state:
            st.session_state.expenses_month = selected_month

        if st.session_state.expenses_month != selected_month:
            previous_month, previous_expenses = get_previous_expenses(selected_month)

            if previous_month:
                st.info(
                    f"The most recent saved budget before this month is "
                    f"{previous_month}."
                )

                if st.button("Copy expenses from that budget"):
                    st.session_state.expenses = previous_expenses
                    st.session_state.expenses_month = selected_month
                    st.session_state.editing_expense = None
                    st.rerun()
            else:
                st.write("There is no earlier saved budget to copy expenses from.")

            st.caption(
                "Copying expenses replaces the current expense list. "
                "The saved budget stays unchanged."
            )

        expense_entry_column, expense_list_column = st.columns(2)

        with expense_entry_column.container(border=True):
            category = st.selectbox(
                "Expense category",
                [
                    "Rent / Mortgage",
                    "Car Insurance",
                    "Health Insurance",
                    "Gas",
                    "Electric",
                    "Water",
                    "Trash",
                    "Subscriptions",
                    "Eating Out",
                    "Groceries",
                    "Phone Bill",
                    "Internet",
                    "Transportation",
                    "Entertainment",
                    "Miscellaneous",
                    "Add Your Own Category"
                ]
            )

            if category == "Add Your Own Category":
                category = st.text_input("Enter your expense category").strip()

            amount = st.number_input(
                "Expense amount",
                min_value=0.0,
                step=10.0,
                format="%.2f"
            )

            if st.button("Add expense"):
                if not category:
                    st.warning("Enter a name for your expense category.")
                elif amount <= 0:
                    st.warning("Enter an amount greater than zero.")
                else:
                    st.session_state.expenses.append((category, amount))


        st.subheader("Debts")
        debt_entry_column, debt_list_column = st.columns(2)


        with debt_entry_column.container(border=True):
            debt_name = st.selectbox(
                "Debt category",
                [
                    "Auto Loan",
                    "Credit Card Debt",
                    "Student Loan",
                    "Personal Loan",
                    "Medical Debt",
                    "Miscellaneous",
                    "Add Your Own Category"
                ]
            )

            if debt_name == "Add Your Own Category":
                debt_name = st.text_input("Enter your debt category").strip()

            debt_balance = st.number_input(
                "Remaining balance",
                min_value=0.0,
                step=100.0,
                format="%.2f"
            )

            apr = st.number_input(
                "Annual interest rate (APR %)",
                min_value=0.0,
                step=1.0,
                format="%.2f"
            )

            minimum_payment = st.number_input(
                "Minimum monthly payment",
                min_value=0.0,
                step=10.0,
                format="%.2f"
            )

            paid_this_month = st.number_input(
                "Amount paid this month",
                min_value=0.0,
                step=10.0,
                format="%.2f"
            )
            if "debts" not in st.session_state:
                st.session_state.debts = []

            if st.button("Add debt"):
                if not debt_name:
                    st.warning("Enter a name for your debt category.")
                elif debt_balance <= 0 or minimum_payment <= 0:
                    st.warning("Enter a balance and minimum payment greater than zero.")
                else:
                    debt = {
                        "name": debt_name,
                        "balance": debt_balance,
                        "apr": apr,
                        "minimum_payment": minimum_payment,
                        "paid_this_month": paid_this_month
                    }

                    st.session_state.debts.append(debt)

        with expense_list_column.container(border=True):
            if "editing_expenses" not in st.session_state:
                st.session_state.editing_expenses = False

            st.write("**Expenses added**")

            if st.session_state.expenses:
                expense_rows = [
                    {
                        "Delete": False,
                        "Category": name,
                        "Amount": float(amount)
                    }
                    for name, amount in st.session_state.expenses
                ]

                if not st.session_state.editing_expenses:

                    st.table([
                        {
                            "Category": row["Category"],
                            "Amount": f"${row['Amount']:,.2f}"
                        }
                        for row in expense_rows
                    ])

                    total = sum(amount for _, amount in st.session_state.expenses)
                    st.write(f"**Total expenses: ${total:,.2f}**")

                    if st.button("Edit expenses"):
                        st.session_state.editing_expenses = True
                        st.rerun()

                else:
                    with st.form("edit_expenses_form"):
                        edited_rows = st.data_editor(
                            expense_rows,
                            num_rows="fixed",
                            hide_index=True,
                            column_config={
                                "Amount": st.column_config.NumberColumn(
                                    "Amount",
                                    format="%.2f"
                                )
                            },
                            key="expenses_editor"
                        )

                        save_edits = st.form_submit_button("Save changes")
                        cancel_edits = st.form_submit_button("Cancel")

                    if cancel_edits:
                        st.session_state.editing_expenses = False
                        st.rerun()

                    if save_edits:
                        edited_rows = [
                            row for row in edited_rows if not row["Delete"]
                        ]
                        valid = all(
                            isinstance(row["Category"], str)
                            and row["Category"].strip()
                            and row["Amount"] is not None
                            and row["Amount"] > 0
                            for row in edited_rows
                        )

                        if not valid:
                            st.warning(
                                "Each expense needs a name and an amount "
                                "greater than zero."
                            )
                        else:
                            st.session_state.expenses = [
                                (row["Category"].strip(), float(row["Amount"]))
                                for row in edited_rows
                            ]
                            st.session_state.editing_expenses = False
                            st.rerun()
            else:
                st.write("No expenses added yet.")

        with debt_list_column.container(border=True):
            if "editing_debts" not in st.session_state:
                st.session_state.editing_debts = False

            st.write("**Debts added**")

            if not st.session_state.debts:
                st.write("No debts added yet.")

            elif not st.session_state.editing_debts:
                for debt in st.session_state.debts:
                    estimate = calculate_payoff(debt)

                    if estimate["months"] is None:
                        payoff_time = "Not available"
                        interest = "Not available"
                    else:
                        payoff_time = f"{estimate['months']} months"
                        interest = f"${estimate['total_interest']:,.2f}"

                    st.write(f"**{debt['name']}**")
                    st.table({
                        "Detail": [
                            "Balance",
                            "APR",
                            "Estimated payoff time",
                            "Estimated interest",
                            "Paid this month"
                        ],
                        "Amount": [
                            f"${debt['balance']:,.2f}",
                            f"{debt['apr']:.2f}%",
                            payoff_time,
                            interest,
                            f"${debt['paid_this_month']:,.2f}"
                        ]
                    })

                st.caption(
                    "Estimates assume the minimum payment and APR stay "
                    "the same, with no new charges or fees."
                )

                if st.button("Edit debts"):
                    st.session_state.editing_debts = True
                    st.rerun()

            else:

                debt_rows = [
                    {
                        "Delete": False,
                        "Name": debt["name"],
                        "Balance": float(debt["balance"]),
                        "APR": float(debt["apr"]),
                        "Minimum payment": float(debt["minimum_payment"]),
                        "Paid this month": float(debt["paid_this_month"])
                    }
                    for debt in st.session_state.debts
                ]

                with st.form("edit_debts_form"):
                    edited_debts = st.data_editor(
                        debt_rows,
                        num_rows="fixed",
                        hide_index=True,
                        key="debts_editor"
                    )

                    save_debts = st.form_submit_button("Save changes")
                    cancel_debts = st.form_submit_button("Cancel")

                if cancel_debts:
                    st.session_state.editing_debts = False
                    st.rerun()

                if save_debts:
                    edited_debts = [
                        row for row in edited_debts if not row["Delete"]
                    ]
                    valid = all(
                        isinstance(row["Name"], str)
                        and row["Name"].strip()
                        and row["Balance"] is not None
                        and row["Balance"] > 0
                        and row["APR"] is not None
                        and row["APR"] >= 0
                        and row["Minimum payment"] is not None
                        and row["Minimum payment"] > 0
                        and row["Paid this month"] is not None
                        and row["Paid this month"] >= 0
                        for row in edited_debts
                    )

                    if not valid:
                        st.warning(
                            "Each debt needs a name, a positive balance "
                            "and minimum payment, and nonnegative APR "
                            "and amount paid."
                        )
                    else:
                        st.session_state.debts = [
                            {
                                "name": row["Name"].strip(),
                                "balance": float(row["Balance"]),
                                "apr": float(row["APR"]),
                                "minimum_payment": float(
                                    row["Minimum payment"]
                                ),
                                "paid_this_month": float(
                                    row["Paid this month"]
                                )
                            }
                            for row in edited_debts
                        ]
                        st.session_state.editing_debts = False
                        st.rerun()

    if page == "Summary":
        st.subheader("Summary")
        current_summary = calculate_budget(
            income,
            st.session_state.expenses,
            st.session_state.debts
        )

        remaining = current_summary["remaining_balance"]

        income_card, expense_card, debt_card, remaining_card = st.columns(4)

        with income_card:
            st.metric("Income", f"${income:,.2f}", border=True)

        with expense_card:
            st.metric("Expenses", f"${current_summary['expenses']:,.2f}", border=True)

        with debt_card:
            st.metric("Debt payments", f"${current_summary['debt_payments']:,.2f}", border=True)

        with remaining_card:
            st.metric("Remaining", f"${remaining:,.2f}", border=True)

        if True:
            st.subheader("Income remaining")

            if income > 0:
                bar_amount = max(0.0, min(remaining / income, 1.0))
                st.progress(bar_amount)

                if remaining > 0:
                    st.write(f"You stayed within budget by ${remaining:,.2f}.")
                elif remaining < 0:
                    st.write(f"You went over budget by ${abs(remaining):,.2f}.")
                else:
                    st.write("You are exactly on budget.")
            else:
                st.progress(0.0)

                if remaining < 0:
                    st.write(f"You went over budget by ${abs(remaining):,.2f}.")
                else:
                    st.write("Enter your income to see your remaining balance.")

        st.subheader(f"Budget summary for {month_name} {year}")
        st.write(f"**Monthly income:** ${income:,.2f}")

        summary_rows = []

        for name, amount in st.session_state.expenses:
            summary_rows.append({
                "Category": name,
                "Type": "Expense",
                "Amount": f"${amount:,.2f}"
            })

        for debt in st.session_state.debts:
            summary_rows.append({
                "Category": debt["name"],
                "Type": "Debt payment",
                "Amount": f"${debt['paid_this_month']:,.2f}"
            })

        if summary_rows:
            st.table(summary_rows)
        else:
            st.write("No expenses or debt payments added yet.")

        st.write(
            f"**Total spending: ${current_summary['total_expenses']:,.2f}**"
        )

        st.subheader("Where your money goes")

        chart_data = [
            {
                "Category": "Regular expenses",
                "Amount": current_summary["expenses"]
            },
            {
                "Category": "Debt payments",
                "Amount": current_summary["debt_payments"]
            },
            {
                "Category": "Remaining",
                "Amount": max(remaining, 0.0)
            }
        ]

        if sum(item["Amount"] for item in chart_data) > 0:
            chart = (
                alt.Chart(alt.Data(values=chart_data))
                .mark_arc()
                .encode(
                    theta=alt.Theta("Amount:Q"),
                    color=alt.Color("Category:N"),
                    tooltip=["Category:N", "Amount:Q"]
                )
            )

            st.altair_chart(chart, width="stretch")

            if remaining < 0:
                st.caption(
                    "You are over budget, so the chart shows spending only."
                )
        else:
            st.write("Enter income or spending to see your chart.")

        if st.button("Save budget"):
            month_number = datetime.strptime(month_name, "%B").month
            month = f"{year}-{month_number:02d}"

            setup_database()

            saved = save_budget(
                month,
                income,
                st.session_state.expenses,
                st.session_state.debts
            )

            if saved:
                st.success(f"Budget for {month_name} {year} saved!")
            else:
                st.warning(f"A budget for {month_name} {year} already exists.")

    if page == "Past budgets":
        st.subheader("Past budgets")
        setup_database()
        database_path = Path(__file__).resolve().with_name("budget.db")

        with sqlite3.connect(database_path) as connection:

            budgets = connection.execute(
                "SELECT id, month, income FROM budget ORDER BY month DESC"
            ).fetchall()

            if not budgets:
                st.write("No saved budgets yet.")
            else:
                selected_budget = st.selectbox(
                    "Choose a saved budget",
                    budgets,
                    format_func=lambda budget: datetime.strptime(
                        budget[1], "%Y-%m"
                    ).strftime("%B %Y")
                )

                budget_id, saved_month, saved_income = selected_budget

                saved_expenses = connection.execute(
                    "SELECT name, amount FROM expenses WHERE budget_id = ? ORDER BY id",
                    (budget_id,)
                ).fetchall()

                debt_rows = connection.execute(
                    """
                    SELECT name, balance, apr, minimum_payment, paid_this_month
                    FROM debts
                    WHERE budget_id = ?
                    ORDER BY id
                    """,
                    (budget_id,)
                ).fetchall()

                saved_debts = []
                for name, balance, apr, minimum, paid in debt_rows:
                    saved_debts.append({
                        "name": name,
                        "balance": balance,
                        "apr": apr,
                        "minimum_payment": minimum,
                        "paid_this_month": paid
                    })

                saved_summary = calculate_budget(
                    saved_income, saved_expenses, saved_debts
                )

                income_card, expense_card, debt_card, remaining_card = st.columns(4)

                with income_card:
                    st.metric("Income", f"${saved_income:,.2f}", border=True)

                with expense_card:
                    st.metric(
                        "Expenses",
                        f"${saved_summary['expenses']:,.2f}",
                        border=True
                    )

                with debt_card:
                    st.metric(
                        "Debt payments",
                        f"${saved_summary['debt_payments']:,.2f}",
                        border=True
                    )

                with remaining_card:
                    st.metric(
                        "Remaining",
                        f"${saved_summary['remaining_balance']:,.2f}",
                        border=True
                    )

                st.write("**Expenses**")
                if saved_expenses:
                    st.table([
                        {
                            "Category": name,
                            "Amount": f"${amount:,.2f}"
                        }
                        for name, amount in saved_expenses
                    ])
                else:
                    st.write("No expenses saved.")

                st.write("**Debts**")
                if saved_debts:
                    st.table([
                        {
                            "Debt": debt["name"],
                            "Balance": f"${debt['balance']:,.2f}",
                            "APR": f"{debt['apr']:.2f}%",
                            "Paid that month": f"${debt['paid_this_month']:,.2f}"
                        }
                        for debt in saved_debts
                    ])
                else:
                    st.write("No debts saved.")

                confirm_delete = st.checkbox(
                                    "I want to delete this saved budget",
                                    key=f"confirm_delete_{budget_id}"
                                )

                if st.button ("Delete saved budget", disabled=not confirm_delete):
                    connection.execute(
                                    "DELETE FROM expenses WHERE budget_id = ?", (budget_id,)
                                    )
                    connection.execute(
                                        "DELETE FROM debts WHERE budget_id = ?", (budget_id,)
                                    )
                    connection.execute(
                                        "DELETE FROM budget WHERE id = ?", (budget_id,)
                                    )
                    connection.commit()
                    st.rerun()

                st.divider()

                st.subheader("Compare saved budgets")

                def budget_label(budget):
                    return datetime.strptime(
                        budget[1], "%Y-%m"
                    ).strftime("%B %Y")

                def get_budget_totals(budget):
                    compare_id, _, compare_income = budget

                    expenses = connection.execute(
                        "SELECT name, amount FROM expenses WHERE budget_id = ?",
                        (compare_id,)
                    ).fetchall()

                    payments = connection.execute(
                        "SELECT paid_this_month FROM debts WHERE budget_id = ?",
                        (compare_id,)
                    ).fetchall()

                    debts = [
                        {"paid_this_month": payment[0]}
                        for payment in payments
                    ]

                    return calculate_budget(compare_income, expenses, debts)

                first_column, second_column = st.columns(2)

                with first_column:
                    first_budget = st.selectbox(
                        "First month",
                        budgets,
                        format_func=budget_label,
                        key="compare_first"
                    )

                with second_column:
                    second_budget = st.selectbox(
                        "Second month",
                        budgets,
                        index=1 if len(budgets) > 1 else 0,
                        format_func=budget_label,
                        key="compare_second"
                    )

                first_totals = get_budget_totals(first_budget)
                second_totals = get_budget_totals(second_budget)

                st.table({
                    "Category": [
                        "Income",
                        "Expenses",
                        "Debt payments",
                        "Remaining balance"
                    ],
                    f"First: {budget_label(first_budget)}": [
                        f"${first_budget[2]:,.2f}",
                        f"${first_totals['expenses']:,.2f}",
                        f"${first_totals['debt_payments']:,.2f}",
                        f"${first_totals['remaining_balance']:,.2f}"
                    ],
                    f"Second: {budget_label(second_budget)}": [
                        f"${second_budget[2]:,.2f}",
                        f"${second_totals['expenses']:,.2f}",
                        f"${second_totals['debt_payments']:,.2f}",
                        f"${second_totals['remaining_balance']:,.2f}"
                    ]
                })
