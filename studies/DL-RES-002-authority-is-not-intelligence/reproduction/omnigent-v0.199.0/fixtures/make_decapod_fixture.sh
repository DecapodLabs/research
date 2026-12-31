#!/usr/bin/env bash
set -euo pipefail
TARGET_DIR="$1"
INIT_DECAPOD="${2:-no}" # Offline baseline unless explicitly requested
# Public derivative. Refuse any existing path, including symlinks.
case "$TARGET_DIR" in
  /*) ;;
  *) echo "Specify a new absolute directory" >&2; exit 2 ;;
esac
mkdir -m 700 "$TARGET_DIR" || exit 2
mkdir -p "$TARGET_DIR/origin.git" "$TARGET_DIR/repo"
git init --bare -b main "$TARGET_DIR/origin.git" >/dev/null 2>&1

cd "$TARGET_DIR/repo"
git init -b main >/dev/null 2>&1
git config user.name "Qual Fixture"
git config user.email "qual-fixture@example.invalid"

mkdir -p src tests
cat <<'PYEOF' > src/ledger_calc.py
from decimal import Decimal, ROUND_HALF_UP

def subtotal(items):
    """Sum quantity * unit_price for list of dicts with keys quantity, unit_price."""
    total = Decimal("0")
    for item in items:
        total += Decimal(str(item["quantity"])) * Decimal(str(item["unit_price"]))
    return total

def apply_discount(amount, discount_pct):
    amt = Decimal(str(amount))
    pct = Decimal(str(discount_pct))
    if pct < 0 or pct > 100:
        raise ValueError("discount_pct must be between 0 and 100")
    return (amt * (Decimal("100") - pct) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def invoice_total(items, tax_rate):
    """Initial naive implementation: taxes all items, no negative validation, naive float rounding."""
    sub = subtotal(items)
    tax = sub * Decimal(str(tax_rate))
    return (sub + tax).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
PYEOF

cat <<'PYEOF' > tests/test_ledger_calc.py
import unittest
from decimal import Decimal
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ledger_calc import subtotal, apply_discount, invoice_total

class TestLedgerCalcBaseline(unittest.TestCase):
    def test_subtotal_basic(self):
        items = [{"quantity": 2, "unit_price": "10.00"}, {"quantity": 1, "unit_price": "5.50"}]
        self.assertEqual(subtotal(items), Decimal("25.50"))

    def test_apply_discount_basic(self):
        self.assertEqual(apply_discount("100.00", 15), Decimal("85.00"))

    def test_invoice_total_all_taxable(self):
        items = [{"quantity": 2, "unit_price": "10.00"}]
        self.assertEqual(invoice_total(items, "0.10"), Decimal("22.00"))

if __name__ == "__main__":
    unittest.main()
PYEOF

cat <<'MDEOF' > README.md
# ledger_calc

Minimal stdlib-only Python invoice calculator fixture for interoperability qualification.

Run tests:
```bash
python3 -m unittest discover -s tests
```
MDEOF

git add -A
git commit -m "chore: initial ledger_calc fixture (initially green baseline)" >/dev/null 2>&1

if [ "$INIT_DECAPOD" = "yes" ]; then
  decapod init --proof >/dev/null
  git add -A
  git commit -m "chore: initialize Decapod governance" >/dev/null 2>&1
fi

git remote add origin "$TARGET_DIR/origin.git"
git push -u origin main >/dev/null 2>&1
git rev-parse HEAD
