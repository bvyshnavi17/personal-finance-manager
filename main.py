# main.py
from db import initialize_db
from user import register_user, login_user
from finance import add_transaction, view_transactions, filter_transactions
from budget import set_budget, check_budget_status, update_budget, delete_budget
from export import export_transactions_csv, export_budgets_csv
from report import monthly_report, yearly_report
from visuals import monthly_income_vs_expense_chart, category_expense_pie_chart
from notifications import set_notification_settings

def finance_menu(user_id):
    print("\n===== Finance Menu =====")
    print("1. Add Income")
    print("2. Add Expense")
    print("3. View All Transactions")
    print("4. Filter Transactions")
    print("5. Monthly Report")
    print("6. Yearly Report")
    print("7. Set Monthly Budget")
    print("8. Check Budget Status")
    print("9. Update Budget")
    print("10. Delete Budget")
    print("11. Export Transactions to CSV")
    print("12. Export Budgets to CSV")
    print("13. Logout")
    print("14. Visualize Reports (Charts)")
    print("15. Notification Settings (email alerts)")


    return input("Enter your choice: ").strip()

def safe_input_month_year():
    m_raw = input("Enter month (1-12): ").strip()
    y_raw = input("Enter year (YYYY): ").strip()
    try:
        m = int(m_raw)
        y = int(y_raw)
        if not (1 <= m <= 12):
            raise ValueError
        return m, y
    except Exception:
        print("⚠ Invalid month/year. Use numbers: month 1-12, year e.g., 2025.")
        return None, None

def main():
    initialize_db()
    print("Welcome to Personal Finance Manager!")

    while True:
        print("\n===== Main Menu =====")
        print("1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("Enter your choice: ").strip()

        if choice == '1':
            register_user()
        elif choice == '2':
            user_id = login_user()
            if user_id:
                print(f"✅ Logged in as user id: {user_id}")
                # --- Finance menu loop ---
                while True:
                    f_choice = finance_menu(user_id)

                    if f_choice == '1':
                        add_transaction(user_id, "income")

                    elif f_choice == '2':
                        add_transaction(user_id, "expense")

                    elif f_choice == '3':
                        sub = input("Show (a)ll or (r)ange? (a/r): ").strip().lower()
                        if sub == 'r':
                            sd = input("Start date (YYYY-MM-DD): ").strip()
                            ed = input("End date (YYYY-MM-DD): ").strip()
                            view_transactions(user_id, start_date=sd, end_date=ed)
                        else:
                            view_transactions(user_id)

                    elif f_choice == '4':
                        filter_transactions(user_id)

                    elif f_choice == '5':
                        month, year = safe_input_month_year()
                        if month and year:
                            # monthly_report expects month maybe as 'MM' string; we pass ints and function handles formatting
                            monthly_report(user_id, month, year)

                    elif f_choice == '6':
                        y = input("Enter year (YYYY): ").strip()
                        if y.isdigit() and len(y) == 4:
                            yearly_report(user_id, y)
                        else:
                            print("⚠ Invalid year input.")

                    elif f_choice == '7':
                        set_budget(user_id)

                    elif f_choice == '8':
                        check_budget_status(user_id)

                    elif f_choice == '9':
                        update_budget(user_id)

                    elif f_choice == '10':
                        delete_budget(user_id)

                    elif f_choice == '11':
                        sd = input("Start date (YYYY-MM-DD) [optional]: ").strip() or None
                        ed = input("End date (YYYY-MM-DD) [optional]: ").strip() or None
                        export_transactions_csv(user_id, start_date=sd, end_date=ed)

                    elif f_choice == '12':
                        month = input("Enter month (MM) [optional]: ").strip() or None
                        year = input("Enter year (YYYY) [optional]: ").strip() or None
                        export_budgets_csv(user_id, month=month, year=year)

                    elif f_choice == '13':
                        print("Logging out...")
                        break

                    elif f_choice == '14':
                        # Ask which chart
                        print("\n1. Income vs Expense (bar)")
                        print("2. Category-wise Expense (pie)")
                        ch = input("Choose chart (1/2): ").strip()
                        if ch not in ('1','2'):
                            print("⚠ Invalid choice.")
                        else:
                            # get month/year
                            month, year = safe_input_month_year()
                            if not (month and year):
                                continue
                            if ch == '1':
                                monthly_income_vs_expense_chart(user_id, month, year)
                            else:
                                category_expense_pie_chart(user_id, month, year)
                    elif f_choice == '15':
                        set_notification_settings(user_id)
                    else:
                        print("⚠ Invalid choice. Try again.")
        elif choice == '3':
            print("Goodbye!")
            break
        else:
            print("⚠ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
