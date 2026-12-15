import unittest
import bank


class BankTests(unittest.TestCase):
    def setUp(self):
        self.db = bank.connect(":memory:")
        self.a = bank.open_account(self.db, "Asha")
        self.b = bank.open_account(self.db, "Ravi")

    def test_deposit_withdraw(self):
        bank.deposit(self.db, self.a, "100.50")
        bank.withdraw(self.db, self.a, 40)
        self.assertEqual(bank.balance(self.db, self.a), 60.50)

    def test_overdraft_rejected(self):
        with self.assertRaises(bank.BankError):
            bank.withdraw(self.db, self.a, 1)

    def test_transfer(self):
        bank.deposit(self.db, self.a, 100)
        bank.transfer(self.db, self.a, self.b, 30)
        self.assertEqual(bank.balance(self.db, self.a), 70)
        self.assertEqual(bank.balance(self.db, self.b), 30)

    def test_failed_transfer_rolls_back(self):
        bank.deposit(self.db, self.a, 100)
        with self.assertRaises(bank.BankError):
            bank.transfer(self.db, self.a, 999, 30)  # destination missing
        self.assertEqual(bank.balance(self.db, self.a), 100)
        self.assertEqual(len(bank.statement(self.db, self.a)), 1)

    def test_bad_amount(self):
        with self.assertRaises(bank.BankError):
            bank.deposit(self.db, self.a, -5)

    def test_summary(self):
        bank.deposit(self.db, self.a, 100)
        bank.transfer(self.db, self.a, self.b, 25)
        rows = {r["owner"]: r for r in bank.summary(self.db)}
        self.assertEqual(rows["Asha"]["money_out"], 25)
        self.assertEqual(rows["Ravi"]["money_in"], 25)


if __name__ == "__main__":
    unittest.main()
