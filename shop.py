"""Simple boutique shop module."""

from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Product:
    """Represents a product in the boutique.

    Immutable (frozen=True) so it can be used as a dictionary key in Cart.
    """

    name: str
    price: float
    stock: int = 0

    def __post_init__(self):
        if self.price < 0:
            raise ValueError(f"Price cannot be negative, got {self.price}")
        if self.stock < 0:
            raise ValueError(f"Stock cannot be negative, got {self.stock}")

    def is_available(self):
        """Return True if the product is in stock."""
        return self.stock > 0


# ---------------------------------------------------------------------------
# Coupon
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Coupon:
    """A discount coupon with a code and a percentage off.

    Example:
        coupon = Coupon("SUMMER10", 10)   # 10% off
    """

    code: str
    discount_pct: float

    def __post_init__(self):
        if not self.code or not self.code.strip():
            raise ValueError("Coupon code cannot be empty")
        if not (0 < self.discount_pct <= 100):
            raise ValueError(
                f"Coupon discount must be between 0 (exclusive) and 100, "
                f"got {self.discount_pct}"
            )


class CouponStore:
    """Registry of available coupons, looked up by code (case-insensitive)."""

    def __init__(self):
        self._coupons: dict[str, Coupon] = {}

    def register(self, coupon: Coupon):
        """Add a coupon to the store."""
        self._coupons[coupon.code.upper()] = coupon

    def get(self, code: str) -> Coupon:
        """Return the coupon for *code* (case-insensitive).

        Raises KeyError if the code is not found.
        """
        key = code.upper()
        if key not in self._coupons:
            raise KeyError(f"Unknown coupon code: '{code}'")
        return self._coupons[key]


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------

class Cart:
    """Shopping cart that holds products and quantities."""

    def __init__(self):
        self._items: dict[Product, int] = {}
        self._coupon: Coupon | None = None

    # --- item management ---------------------------------------------------

    def add(self, product: Product, quantity: int = 1):
        """Add a product to the cart.

        Raises ValueError if quantity is invalid or stock is insufficient.
        """
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive, got {quantity}")
        if not product.is_available():
            raise ValueError(f"'{product.name}' is out of stock")
        current = self._items.get(product, 0)
        if current + quantity > product.stock:
            raise ValueError(
                f"Not enough stock for '{product.name}': "
                f"requested {current + quantity}, available {product.stock}"
            )
        self._items[product] = current + quantity

    def remove(self, product: Product):
        """Remove a product entirely from the cart.

        Raises ValueError if the product is not in the cart.
        """
        if product not in self._items:
            raise ValueError(f"'{product.name}' is not in the cart")
        del self._items[product]

    def is_empty(self) -> bool:
        """Return True if the cart has no items."""
        return len(self._items) == 0

    # --- coupon ------------------------------------------------------------

    def apply_coupon(self, coupon: Coupon):
        """Attach a coupon to this cart. Replaces any previously applied coupon."""
        self._coupon = coupon

    def remove_coupon(self):
        """Remove the active coupon from the cart."""
        self._coupon = None

    @property
    def active_coupon(self) -> Coupon | None:
        """Return the currently applied coupon, or None."""
        return self._coupon

    # --- pricing -----------------------------------------------------------

    def total(self, discount: float = 0) -> float:
        """Calculate the total price after applying a discount percentage.

        If a coupon is applied, its discount is added on top of *discount*.
        Raises ValueError if the combined discount is not between 0 and 100.
        """
        combined = discount + (self._coupon.discount_pct if self._coupon else 0)
        if not (0 <= combined <= 100):
            raise ValueError(
                f"Combined discount must be between 0 and 100, got {combined}"
            )
        subtotal = sum(p.price * qty for p, qty in self._items.items())
        return round(subtotal * (1 - combined / 100), 2)

    # --- display -----------------------------------------------------------

    def display(self, discount: float = 0):
        """Print a formatted summary of the cart."""
        print("=== Shopping Cart ===")
        if self.is_empty():
            print("  (empty)")
        else:
            for product, qty in self._items.items():
                print(f"  {product.name} x{qty}: ${product.price * qty:.2f}")
            combined = discount + (self._coupon.discount_pct if self._coupon else 0)
            if self._coupon:
                print(f"  Coupon '{self._coupon.code}': -{self._coupon.discount_pct}%")
            if discount:
                print(f"  Extra discount: -{discount}%")
            if combined:
                print(f"  TOTAL (after {combined}% off): ${self.total(discount):.2f}")
            else:
                print(f"  TOTAL: ${self.total():.2f}")
        print("====================")


# ---------------------------------------------------------------------------
# Legacy helpers — kept for backward compatibility
# ---------------------------------------------------------------------------

def calculate_total(prices, discount=0):
    """Calculate total price after applying a discount percentage.

    The result is rounded to 2 decimal places so it represents a valid
    currency amount, consistent with ``Cart.total``. This avoids returning
    binary floating-point artifacts such as ``0.30000000000000004``.

    Raises ValueError if discount is not between 0 and 100.
    """
    if not (0 <= discount <= 100):
        raise ValueError(f"Discount must be between 0 and 100, got {discount}")
    subtotal = sum(prices)
    return round(subtotal * (1 - discount / 100), 2)


def display_cart(items):
    """Display the shopping cart contents (legacy dict-based interface)."""
    print("=== Shopping Cart ===")
    for item, price in items.items():
        print(f"  {item}: ${price:.2f}")
    total = calculate_total(list(items.values()))
    print(f"  TOTAL: ${total:.2f}")
    print("====================")


if __name__ == "__main__":
    store = CouponStore()
    store.register(Coupon("SUMMER10", 10))
    store.register(Coupon("VIP20", 20))

    shirt = Product("T-shirt", 19.99, stock=10)
    jeans = Product("Jeans", 49.99, stock=5)
    sneakers = Product("Sneakers", 79.99, stock=3)

    cart = Cart()
    cart.add(shirt, 2)
    cart.add(jeans)
    cart.add(sneakers)
    cart.apply_coupon(store.get("SUMMER10"))
    cart.display()
