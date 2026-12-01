# Budget Tracker

A Python application for creating and managing monthly budgets. The app
uses Streamlit for its interface and SQLite to save budgets locally.

## Features

- Enter and edit income, expenses, and debts.
- View a budget summary and spending chart.
- See estimated debt payoff times and interest.
- Save, view, compare, and delete monthly budgets.
- Copy expenses from an earlier saved budget.

## Run the app

Open a terminal in the project folder and install the required packages:

```powershell
py -m pip install streamlit altair
```

Then start the app:

```powershell
py -m streamlit run website.py
```

Open the local URL shown in the terminal if the app doesn't open automatically.

## Files

- `website.py` — the Streamlit interface.
- `app.py` — calculations, database functions, and the command-line app.
- `budget.db` — the local database, created when the app runs.

Saved budgets stay in the local database and are not included in GitHub.
Debt payoff estimates assume a fixed minimum payment and APR, with no new
charges or fees.
