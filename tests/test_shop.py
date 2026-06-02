"""Tests for the shop module."""
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shop import Product, Cart, Coupon, CouponStore, calculate_total


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------

class TestProduct:
    def test_product_creation(self):
        p = Product("T-shirt", 19.99, stock=10)
        assert p.name == "T-shirt"
        assert p.price == 19.99
        assert p.stock == 10

    def test_product_is_available_when_in_stock(self):
        assert Product("Jeans", 49.99, stock=1).is_available() is True

    def test_product_not_available_when_out_of_stock(self):
        assert Product("Ghost", 9.99, stock=0).is_available() is False

    def test_negative_price_raises(self):
        with pytest.raises(ValueError, match="Price cannot be negative"):
            Product("Bad", -5.0)

    def test_negative_stock_raises(self):
        with pytest.raises(ValueError, match="Stock cannot be negative"):
            Product("Bad", 10.0, stock=-1)

    def test_product_is_hashable(self):
        """Product must be usable as a dict key (frozen=True)."""
        p = Product("Hat", 15.0, stock=3)
        d = {p: 2}
        assert d[p] == 2


# ---------------------------------------------------------------------------
# Coupon
# ---------------------------------------------------------------------------

class TestCoupon:
    def test_coupon_creation(self):
        c = Coupon("SUMMER10", 10)
        assert c.code == "SUMMER10"
        assert c.discount_pct == 10

    def test_empty_code_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            Coupon("", 10)

    def test_blank_code_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            Coupon("   ", 10)

    def test_zero_discount_raises(self):
        with pytest.raises(ValueError, match="between 0"):
            Coupon("ZERO", 0)

    def test_over_100_discount_raises(self):
        with pytest.raises(ValueError, match="between 0"):
            Coupon("MEGA", 101)

    def test_100_percent_discount_is_valid(self):
        c = Coupon("FREE", 100)
        assert c.discount_pct == 100


# ---------------------------------------------------------------------------
# CouponStore
# ---------------------------------------------------------------------------

class TestCouponStore:
    def setup_method(self):
        self.store = CouponStore()
        self.store.register(Coupon("SUMMER10", 10))

    def test_get_coupon_exact_case(self):
        c = self.store.get("SUMMER10")
        assert c.discount_pct == 10

    def test_get_coupon_case_insensitive(self):
        c = self.store.get("summer10")
        assert c.discount_pct == 10

    def test_get_unknown_code_raises(self):
        with pytest.raises(KeyError, match="UNKNOWN"):
            self.store.get("UNKNOWN")

    def test_register_overwrites_same_code(self):
        self.store.register(Coupon("SUMMER10", 50))
        assert self.store.get("SUMMER10").discount_pct == 50


# ---------------------------------------------------------------------------
# Cart — item management
# ---------------------------------------------------------------------------

class TestCartItems:
    def setup_method(self):
        self.shirt = Product("T-shirt", 20.00, stock=5)
        self.jeans = Product("Jeans", 50.00, stock=3)
        self.cart = Cart()

    def test_cart_starts_empty(self):
        assert self.cart.is_empty() is True

    def test_add_product(self):
        self.cart.add(self.shirt)
        assert not self.cart.is_empty()

    def test_add_multiple_quantities(self):
        self.cart.add(self.shirt, 3)
        assert self.cart.total() == 60.00

    def test_total_no_discount(self):
        self.cart.add(self.shirt)
        self.cart.add(self.jeans)
        assert self.cart.total() == 70.00

    def test_add_zero_quantity_raises(self):
        with pytest.raises(ValueError, match="Quantity must be positive"):
            self.cart.add(self.shirt, 0)

    def test_add_out_of_stock_raises(self):
        no_stock = Product("Ghost", 9.99, stock=0)
        with pytest.raises(ValueError, match="out of stock"):
            self.cart.add(no_stock)

    def test_exceeding_stock_raises(self):
        with pytest.raises(ValueError, match="Not enough stock"):
            self.cart.add(self.shirt, 999)

    def test_remove_product(self):
        self.cart.add(self.shirt)
        self.cart.remove(self.shirt)
        assert self.cart.is_empty()

    def test_remove_absent_product_raises(self):
        with pytest.raises(ValueError, match="not in the cart"):
            self.cart.remove(self.shirt)

    def test_empty_cart_total(self):
        assert self.cart.total() == 0.00


# ---------------------------------------------------------------------------
# Cart — coupon
# ---------------------------------------------------------------------------

class TestCartCoupon:
    def setup_method(self):
        self.shirt = Product("T-shirt", 100.00, stock=5)
        self.cart = Cart()
        self.cart.add(self.shirt)
        self.coupon10 = Coupon("SAVE10", 10)
        self.coupon20 = Coupon("SAVE20", 20)

    def test_no_coupon_by_default(self):
        assert self.cart.active_coupon is None

    def test_apply_coupon_reduces_total(self):
        self.cart.apply_coupon(self.coupon10)
        assert self.cart.total() == 90.00

    def test_apply_second_coupon_replaces_first(self):
        self.cart.apply_coupon(self.coupon10)
        self.cart.apply_coupon(self.coupon20)
        assert self.cart.total() == 80.00

    def test_remove_coupon(self):
        self.cart.apply_coupon(self.coupon10)
        self.cart.remove_coupon()
        assert self.cart.active_coupon is None
        assert self.cart.total() == 100.00

    def test_coupon_and_extra_discount_stack(self):
        self.cart.apply_coupon(self.coupon10)   # 10%
        assert self.cart.total(discount=5) == 85.00  # 10+5 = 15% off

    def test_combined_discount_over_100_raises(self):
        self.cart.apply_coupon(Coupon("BIG", 90))
        with pytest.raises(ValueError, match="Combined discount"):
            self.cart.total(discount=20)


# ---------------------------------------------------------------------------
# Cart — display (smoke test: no crash, correct output)
# ---------------------------------------------------------------------------

class TestCartDisplay:
    def test_display_empty_cart(self, capsys):
        cart = Cart()
        cart.display()
        out = capsys.readouterr().out
        assert "(empty)" in out

    def test_display_with_items(self, capsys):
        cart = Cart()
        cart.add(Product("Hat", 15.00, stock=3))
        cart.display()
        out = capsys.readouterr().out
        assert "Hat" in out
        assert "15.00" in out

    def test_display_with_coupon(self, capsys):
        cart = Cart()
        cart.add(Product("Hat", 100.00, stock=3))
        cart.apply_coupon(Coupon("HALF", 50))
        cart.display()
        out = capsys.readouterr().out
        assert "HALF" in out
        assert "50.00" in out


# ---------------------------------------------------------------------------
# Legacy calculate_total — including the bug fix (negative discount)
# ---------------------------------------------------------------------------

class TestCalculateTotal:
    def test_no_discount(self):
        assert calculate_total([10, 20, 30]) == 60

    def test_with_discount(self):
        assert calculate_total([100], discount=10) == 90

    def test_empty_list(self):
        assert calculate_total([]) == 0

    def test_negative_discount_now_raises(self):
        """Previously silently accepted; now consistent with Cart.total()."""
        with pytest.raises(ValueError, match="Discount must be between 0 and 100"):
            calculate_total([100], discount=-5)

    def test_over_100_discount_raises(self):
        with pytest.raises(ValueError, match="Discount must be between 0 and 100"):
            calculate_total([100], discount=101)

    def test_result_rounded_to_cents(self):
        """A discount that yields a fractional cent is rounded to 2 dp,
        matching Cart.total()."""
        # 39.98 * 0.9 = 35.982 -> must round to 35.98
        assert calculate_total([19.99, 19.99], discount=10) == 35.98

    def test_no_floating_point_artifacts(self):
        """Summing floats must not leak binary representation noise
        (e.g. 0.1 + 0.2 == 0.30000000000000004)."""
        assert calculate_total([0.1, 0.2]) == 0.30
