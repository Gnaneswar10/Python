"""Banking System: Python + SQLite. Run `python bank.py` for the menu, `python test_bank.py` for tests."""
import sqlite3
from datetime import datetime

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS accounts (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    owner   TEXT NOT NULL,
    balance INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0)  -- cents, never negative
);
CREATE TABLE IF NOT EXISTS transactions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    kind       TEXT NOT NULL CHECK (kind IN ('deposit','withdraw','transfer_in','transfer_out')),
    amount     INTEGER NOT NULL CHECK (amount > 0),
    created_at TEXT NOT NULL
);
"""


class BankError(Exception):
    pass


def connect(path="bank.db"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def _cents(amount):
    cents = round(float(amount) * 100)
    if cents <= 0:
        raise BankError("Amount must be positive.")
    return cents


def _log(db, acc, kind, cents):
    db.execute("INSERT INTO transactions (account_id, kind, amount, created_at) VALUES (?,?,?,?)",
               (acc, kind, cents, datetime.now().isoformat(timespec="seconds")))


def _adjust(db, acc, delta):
    # CHECK(balance >= 0) rejects overdrafts; rowcount 0 means no such account.
    try:
        cur = db.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (delta, acc))
    except sqlite3.IntegrityError:
        raise BankError("Insufficient funds.")
    if cur.rowcount == 0:
        raise BankError(f"Account {acc} not found.")


def open_account(db, owner):
    if not owner.strip():
        raise BankError("Owner name required.")
    with db:
        return db.execute("INSERT INTO accounts (owner) VALUES (?)", (owner.strip(),)).lastrowid


def deposit(db, acc, amount):
    c = _cents(amount)
    with db:
        _adjust(db, acc, c)
        _log(db, acc, "deposit", c)


def withdraw(db, acc, amount):
    c = _cents(amount)
    with db:
        _adjust(db, acc, -c)
        _log(db, acc, "withdraw", c)


def transfer(db, src, dst, amount):
    if src == dst:
        raise BankError("Cannot transfer to the same account.")
    c = _cents(amount)
    with db:  # one transaction: any error rolls back both sides
        _adjust(db, src, -c)
        _adjust(db, dst, c)
        _log(db, src, "transfer_out", c)
        _log(db, dst, "transfer_in", c)


def balance(db, acc):
    row = db.execute("SELECT balance FROM accounts WHERE id = ?", (acc,)).fetchone()
    if not row:
        raise BankError(f"Account {acc} not found.")
    return row["balance"] / 100


def statement(db, acc):
    return db.execute("SELECT created_at, kind, amount / 100.0 AS amount FROM transactions "
                      "WHERE account_id = ? ORDER BY id", (acc,)).fetchall()


def summary(db):
    """Per-account deposits, withdrawals and balance: a JOIN + GROUP BY report."""
    return db.execute("""
        SELECT a.id, a.owner, a.balance / 100.0 AS balance,
               COUNT(t.id) AS txn_count,
               COALESCE(SUM(CASE WHEN t.kind IN ('deposit','transfer_in') THEN t.amount END), 0) / 100.0 AS money_in,
               COALESCE(SUM(CASE WHEN t.kind IN ('withdraw','transfer_out') THEN t.amount END), 0) / 100.0 AS money_out
        FROM accounts a LEFT JOIN transactions t ON t.account_id = a.id
        GROUP BY a.id ORDER BY a.id""").fetchall()


MENU = """
1) Open account   2) Deposit   3) Withdraw   4) Transfer
5) Balance        6) Statement 7) Summary report   0) Exit"""


def main():
    db = connect()
    while True:
        print(MENU)
        choice = input("> ").strip()
        try:
            if choice == "1":
                print("Account number:", open_account(db, input("Owner: ")))
            elif choice == "2":
                deposit(db, int(input("Account: ")), input("Amount: "))
            elif choice == "3":
                withdraw(db, int(input("Account: ")), input("Amount: "))
            elif choice == "4":
                transfer(db, int(input("From: ")), int(input("To: ")), input("Amount: "))
            elif choice == "5":
                print(f"Balance: {balance(db, int(input('Account: '))):.2f}")
            elif choice == "6":
                for r in statement(db, int(input("Account: "))):
                    print(f"{r['created_at']}  {r['kind']:<13} {r['amount']:>10.2f}")
            elif choice == "7":
                for r in summary(db):
                    print(dict(r))
            elif choice == "0":
                break
            else:
                print("Unknown option.")
        except (BankError, ValueError) as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
