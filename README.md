# AutoHub Afghanistan — Complete ERP v1.0

Car dealership management system for the Afghan market.
Django + SQLite, offline-first, packaged as a native desktop app via Electron.

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Visit http://127.0.0.1:8000/
Login: admin / admin12345  ← CHANGE THIS IMMEDIATELY

## Modules

| Module        | Features |
|---------------|----------|
| Dashboard     | Live stats: inventory, revenue, profit, overdue installments, recent sales/customers |
| Vehicles      | Full inventory — VIN, costs, photos, documents, service history, status workflow, soft-delete |
| Sales / POS   | Live-calculating POS, cash/bank/installment/trade-in, auto-invoice, vehicle status flip |
| Purchases     | Purchase invoices, supplier linking, document upload |
| Installments  | Schedule generation, payment recording, overdue tracking |
| Customers     | Full CRM — Tazkira/passport, province/district, documents, purchase history |
| Suppliers     | Company contacts, outstanding balance, vehicle history |
| Employees     | HR profiles, departments, salary, attendance records |
| Expenses      | Categorized expenses, PDF/Excel export |
| Reports       | Sales/profit/inventory/expense reports, PDF + Excel exports, income statement |
| Accounting    | P&L statement, COGS, gross/net profit, monthly trend chart |
| Notifications | Overdue installments, low inventory alerts, vehicles in service |
| Settings      | Company name, logo, stamp, currency, tax rate, invoice footer, theme |
| Accounts      | 6 role groups (Admin/Manager/Salesman/Receptionist/Accountant/Viewer), full RBAC |

## Desktop App (Electron)

See `desktop/README.md` for build instructions.
Short version:
```bash
cd desktop/
npm install
npm start          # dev mode
npm run build      # produces installer in desktop/dist/
```

## Afghanistan-specific features
- AFN currency with optional USD conversion
- 34 provinces seeded (English / Dari / Pashto)
- Tazkira national ID support on customer records
- Dari (fa) and Pashto (ps) language switching with RTL layout
- A4 printable invoices with company stamp support
- Light / Dark theme toggle

## Notes
- **Change the admin password** before real use: Profile → Change Password
- **Email** defaults to console backend (offline install). Password resets
  print to terminal. Use Staff Accounts to reset passwords directly.
- **Moving to another PC**: copy the whole folder — db.sqlite3 and media/
  must travel together.
- **Pashto translations**: run `django-admin makemessages -l ps` then
  `compilemessages` (requires gettext on your machine) to add real
  Pashto strings. The locale mechanism is fully wired; only the .po
  files need filling in.
