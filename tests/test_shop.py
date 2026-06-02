"""Tests for the shop module."""
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shop import Product, Cart, calculate_total


# ---------------------------------------------------------------------------
# Product tests
# ---------------------------------------------------------------------------

class TestProduct:
    def test_product_creation(self):
        p = Product("T-shirt", 19.99, stock=10)
        assert p.name == "T-shirt"
        assert p.price == 19.99
        assert p.stock == 10

    def test_product_is_available_when_in_stock(self):
        p = Product("Jeans", 49.99, stock=1)
        assert p.is_available() is True

    def test_product_not_available_when_out_of_stock(self):
        p = Product("Sold-out item", 9.99, stock=0)
        assert p.is_available() is False

    def test_negative_price_raises(self):
        with pytest.raises(ValueError, match="Price cannot be negative"):
            Product("Bad item", -5.0)

    def test_negative_stock_raises(self):
        with pytest.raises(ValueError, match="Stock cannot be negative"):
            Product("Bad item", 10.0, stock=-1)


# ---------------------------------------------------------------------------
# Cart tests
# ---------------------------------------------------------------------------

class TestCart:
    def setup_method(self):
        """Fresh cart and products before each test."""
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

    def test_total_with_discount(self):
        self.cart.add(self.jeans)  # $50
        assert self.cart.total(discount=10) == 45.00

    def test_total_100_percent_discount(self):
        self.cart.add(self.shirt)
        assert self.cart.total(discount=100) == 0.00

    def test_invalid_discount_raises(self):
        self.cart.add(self.shirt)
        with pytest.raises(ValueError, match="Discount must be between 0 and 100"):
            self.cart.total(discount=101)

    def test_add_zero_quantity_raises(self):
        with pytest.raises(ValueError, match="Quantity must be positive"):
            self.cart.add(self.shirt, 0)

    def test_add_out_of_stock_raises(self):
        out_of_stock = Product("Ghost item", 9.99, stock=0)
        with pytest.raises(ValueError, match="out of stock"):
            self.cart.add(out_of_stock)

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
# Legacy helper tests (backward compatibility)
# ---------------------------------------------------------------------------

class TestCalculateTotal:
    def test_no_discount(self):
        assert calculate_total([10, 20, 30]) == 60

    def test_with_discount(self):
        assert calculate_total([100], discount=10) == 90

    def test_empty_list(self):
        assert calculate_total([]) == 0
