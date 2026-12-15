# Banking System (Python + SQLite)

Command-line bank: open accounts, deposit, withdraw, transfer, view statements and a summary report.

- **Atomic transfers:** both sides are applied in one SQL transaction, or neither is.
- **No overdrafts:** enforced by a `CHECK (balance >= 0)` constraint in the database.
- **Money in cents:** stored as integers to avoid float rounding errors.
- **Report:** `JOIN` + `GROUP BY` summary of money in/out per account.

```
python bank.py          # interactive menu (creates bank.db)
python test_bank.py     # run tests
```

Needs only Python 3 (SQLite is built in).
