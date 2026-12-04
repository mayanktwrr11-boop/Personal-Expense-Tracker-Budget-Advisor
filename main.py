"""
Personal Expense Tracker & Budget Advisor
Beginner-friendly Python project.

Install required libraries:
    pip install pandas matplotlib

Run:
    python main.py
"""

import csv
import json
import os
from datetime import datetime

import pandas as pd
import matplotlib.pyplot as plt


TRANSACTIONS_FILE = "transactions.csv"
BUDGETS_FILE = "budgets.json"
CHARTS_DIR = "charts"


class Transaction:
    """Parent class for all money transactions."""

    def __init__(self, date, amount, category, note=""):
        self.date = date
        self.amount = float(amount)
        self.category = category.strip().title()
        self.note = note.strip()

    def transaction_type(self):
        """This method is overridden by child classes (polymorphism)."""
        return "Transaction"

    def to_row(self):
        return {
            "date": self.date,
            "type": self.transaction_type(),
            "category": self.category,
            "amount": f"{self.amount:.2f}",
            "note": self.note
        }


class Expense(Transaction):
    """Child class representing money spent."""

    def transaction_type(self):
        return "Expense"


class Income(Transaction):
    """Child class representing money received."""

    def transaction_type(self):
        return "Income"


class ExpenseTracker:
    """Stores transactions and creates summaries and charts."""

    def __init__(self):
        self.transactions = []
        self.load_transactions()

    def load_transactions(self):
        """Read saved transactions from the CSV file."""
        self.transactions = []
        if not os.path.exists(TRANSACTIONS_FILE):
            return

        with open(TRANSACTIONS_FILE, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    if row["type"] == "Expense":
                        item = Expense(row["date"], row["amount"],
                                       row["category"], row.get("note", ""))
                    else:
                        item = Income(row["date"], row["amount"],
                                      row["category"], row.get("note", ""))
                    self.transactions.append(item)
                except (ValueError, KeyError):
                    print("Warning: one invalid row was skipped.")

    def save_transactions(self):
        """Save all transactions to CSV."""
        fields = ["date", "type", "category", "amount", "note"]
        with open(TRANSACTIONS_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for transaction in self.transactions:
                writer.writerow(transaction.to_row())

    def add_transaction(self, transaction):
        self.transactions.append(transaction)
        self.save_transactions()

    def show_transactions(self):
        if not self.transactions:
            print("\nNo transactions have been recorded yet.")
            return

        print("\nDATE        TYPE       CATEGORY         AMOUNT       NOTE")
        print("-" * 75)
        for item in self.transactions:
            print(f"{item.date:<11}{item.transaction_type():<11}"
                  f"{item.category:<17}Rs. {item.amount:>8.2f}   {item.note}")

    def get_dataframe(self):
        """Convert transaction objects into a Pandas DataFrame."""
        rows = [item.to_row() for item in self.transactions]
        columns = ["date", "type", "category", "amount", "note"]
        df = pd.DataFrame(rows, columns=columns)

        if not df.empty:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
            df = df.dropna(subset=["date", "amount"])
            df["month"] = df["date"].dt.to_period("M").astype(str)

        return df

    def financial_summary(self, month=None):
        df = self.get_dataframe()

        if month:
            df = df[df["month"] == month]

        if df.empty:
            income = 0
            expenses = 0
        else:
            income = df.loc[df["type"] == "Income", "amount"].sum()
            expenses = df.loc[df["type"] == "Expense", "amount"].sum()

        print("\n========== FINANCIAL SUMMARY ==========")
        if month:
            print("Month:", month)
        print(f"Total income:       Rs. {income:,.2f}")
        print(f"Total expenses:     Rs. {expenses:,.2f}")
        print(f"Remaining balance:  Rs. {income - expenses:,.2f}")
        print("=======================================")

    def search_by_category(self):
        wanted = input("Enter category to search: ").strip().title()
        found = [item for item in self.transactions
                 if item.category.lower() == wanted.lower()]

        if not found:
            print("No transactions found in that category.")
            return

        print(f"\nTransactions in {wanted}:")
        for item in found:
            print(f"{item.date} | {item.transaction_type()} | "
                  f"Rs. {item.amount:.2f} | {item.note}")

    def generate_charts(self):
        df = self.get_dataframe()
        if df.empty:
            print("There is no data to plot. Add transactions first.")
            return

        os.makedirs(CHARTS_DIR, exist_ok=True)
        expense_df = df[df["type"] == "Expense"].copy()
        income_df = df[df["type"] == "Income"].copy()

        # Chart 1: Expense total for each category
        if not expense_df.empty:
            category_totals = expense_df.groupby("category")["amount"].sum()
            plt.figure(figsize=(8, 6))
            category_totals.plot(kind="pie", autopct="%1.1f%%")
            plt.title("Expenses by Category")
            plt.ylabel("")
            plt.tight_layout()
            plt.savefig(os.path.join(CHARTS_DIR, "category_expenses.png"))
            plt.close()

        # Chart 2: Monthly income and expense line chart
        monthly_income = income_df.groupby("month")["amount"].sum()
        monthly_expense = expense_df.groupby("month")["amount"].sum()
        monthly = pd.concat(
            [monthly_income.rename("Income"),
             monthly_expense.rename("Expenses")], axis=1
        ).fillna(0).sort_index()

        if not monthly.empty:
            plt.figure(figsize=(9, 5))
            monthly.plot(marker="o")
            plt.title("Monthly Income vs Expenses")
            plt.xlabel("Month")
            plt.ylabel("Amount (Rs.)")
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(os.path.join(CHARTS_DIR, "income_vs_expenses.png"))
            plt.close()

        # Chart 3: Distribution of expense transaction sizes
        if not expense_df.empty:
            plt.figure(figsize=(8, 5))
            plt.hist(expense_df["amount"], bins=8, edgecolor="black")
            plt.title("Distribution of Expense Amounts")
            plt.xlabel("Expense amount (Rs.)")
            plt.ylabel("Number of transactions")
            plt.tight_layout()
            plt.savefig(os.path.join(CHARTS_DIR, "transaction_histogram.png"))
            plt.close()

        print(f"Charts have been saved in the '{CHARTS_DIR}' folder.")
        print("Some charts are created only when matching data exists.")


class BudgetAdvisor:
    """Stores category budgets and checks expense totals."""

    def __init__(self):
        self.budgets = {}
        self.load_budgets()

    def load_budgets(self):
        if os.path.exists(BUDGETS_FILE):
            try:
                with open(BUDGETS_FILE, "r", encoding="utf-8") as file:
                    self.budgets = json.load(file)
            except (json.JSONDecodeError, OSError):
                self.budgets = {}

    def save_budgets(self):
        with open(BUDGETS_FILE, "w", encoding="utf-8") as file:
            json.dump(self.budgets, file, indent=4)

    def set_budget(self):
        category = input("Enter category: ").strip().title()
        if not category:
            print("Category cannot be empty.")
            return

        try:
            amount = float(input("Enter monthly budget (Rs.): "))
            if amount <= 0:
                print("Budget must be greater than zero.")
                return
        except ValueError:
            print("Please enter a valid number.")
            return

        self.budgets[category] = amount
        self.save_budgets()
        print(f"Monthly budget for {category} set to Rs. {amount:.2f}")

    def check_budgets(self, tracker, month=None):
        df = tracker.get_dataframe()
        if month:
            df = df[df["month"] == month]

        if not self.budgets:
            print("No budgets have been set.")
            return

        print("\n========== BUDGET STATUS ==========")
        for category, limit in self.budgets.items():
            spent = 0
            if not df.empty:
                spent = df.loc[
                    (df["type"] == "Expense") &
                    (df["category"].str.lower() == category.lower()),
                    "amount"
                ].sum()

            remaining = float(limit) - spent
            print(f"{category}: spent Rs. {spent:.2f} / budget Rs. {float(limit):.2f}")
            if remaining < 0:
                print(f"  ALERT: Budget exceeded by Rs. {abs(remaining):.2f}!")
            elif remaining == 0:
                print("  Alert: You have reached your budget limit.")
            else:
                print(f"  Remaining: Rs. {remaining:.2f}")
        print("===================================")


def ask_date():
    """Ask for a date and validate it."""
    while True:
        value = input("Date (YYYY-MM-DD, blank for today): ").strip()
        if value == "":
            return datetime.today().strftime("%Y-%m-%d")
        try:
            return datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            print("Invalid date. Please use YYYY-MM-DD.")


def add_income(tracker):
    date = ask_date()
    category = input("Income source (e.g. Salary, Scholarship): ").strip()
    if not category:
        print("Income source cannot be empty.")
        return
    try:
        amount = float(input("Amount (Rs.): "))
        if amount <= 0:
            print("Amount must be greater than zero.")
            return
    except ValueError:
        print("Please enter a valid amount.")
        return
    note = input("Note (optional): ")
    tracker.add_transaction(Income(date, amount, category, note))
    print("Income added successfully.")


def add_expense(tracker, advisor):
    date = ask_date()
    category = input("Expense category (e.g. Food, Travel): ").strip()
    if not category:
        print("Category cannot be empty.")
        return
    try:
        amount = float(input("Amount (Rs.): "))
        if amount <= 0:
            print("Amount must be greater than zero.")
            return
    except ValueError:
        print("Please enter a valid amount.")
        return
    note = input("Note (optional): ")
    tracker.add_transaction(Expense(date, amount, category, note))
    print("Expense added successfully.")
    advisor.check_budgets(tracker, date[:7])


def choose_month():
    month = input("Enter month (YYYY-MM), or press Enter for all months: ").strip()
    if month == "":
        return None
    try:
        datetime.strptime(month, "%Y-%m")
        return month
    except ValueError:
        print("Invalid month. Use YYYY-MM.")
        return None


def main():
    tracker = ExpenseTracker()
    advisor = BudgetAdvisor()

    while True:
        print("\n========================================")
        print("     PERSONAL EXPENSE TRACKER")
        print("========================================")
        print("1. Add income")
        print("2. Add expense")
        print("3. View all transactions")
        print("4. Search transactions by category")
        print("5. Set monthly category budget")
        print("6. View financial summary")
        print("7. Check budget status")
        print("8. Generate charts")
        print("9. Exit")
        print("----------------------------------------")

        choice = input("Enter your choice (1-9): ").strip()

        if choice == "1":
            add_income(tracker)
        elif choice == "2":
            add_expense(tracker, advisor)
        elif choice == "3":
            tracker.show_transactions()
        elif choice == "4":
            tracker.search_by_category()
        elif choice == "5":
            advisor.set_budget()
        elif choice == "6":
            month = choose_month()
            tracker.financial_summary(month)
        elif choice == "7":
            month = choose_month()
            advisor.check_budgets(tracker, month)
        elif choice == "8":
            tracker.generate_charts()
        elif choice == "9":
            print("Thank you for using Personal Expense Tracker!")
            break
        else:
            print("Invalid choice. Please select a number from 1 to 9.")


if __name__ == "__main__":
    main()
