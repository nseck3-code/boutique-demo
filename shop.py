"""Simple boutique shop module."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Product:
    """Represents a product in the boutique."""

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


class Cart:
    """Shopping cart that holds products and quantities."""

    def __init__(self):
        self._items: dict[Product, int] = {}

    def add(self, product: Product, quantity: int = 1):
        """Add a product to the cart.

        Raises ValueError if quantity is invalid or product is out of stock.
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
        """Remove a product entirely from the cart."""
        if product not in self._items:
            raise ValueError(f"'{product.name}' is not in the cart")
        del self._items[product]

    def total(self, discount: float = 0) -> float:
        """Calculate the total price with an optional discount percentage.

        Raises ValueError if discount is not between 0 and 100.
        """
        if not (0 <= discount <= 100):
            raise ValueError(f"Discount must be between 0 and 100, got {discount}")
        subtotal = sum(p.price * qty for p, qty in self._items.items())
        return round(subtotal * (1 - discount / 100), 2)

    def is_empty(self) -> bool:
        """Return True if the cart has no items."""
        return len(self._items) == 0

    def display(self, discount: float = 0):
        """Print a formatted summary of the cart."""
        print("=== Shopping Cart ===")
        if self.is_empty():
            print("  (empty)")
        else:
            for product, qty in self._items.items():
                print(f"  {product.name} x{qty}: ${product.price * qty:.2f}")
            if discount:
                print(f"  Discount: -{discount}%")
            print(f"  TOTAL: ${self.total(discount):.2f}")
        print("====================")


# ---------------------------------------------------------------------------
# Legacy helpers — kept for backward compatibility
# ---------------------------------------------------------------------------

def calculate_total(prices, discount=0):
    """Calculate total price after applying a discount percentage."""
    subtotal = sum(prices)
    discount_amount = subtotal * (discount / 100)
    return subtotal - discount_amount


def display_cart(items):
    """Display the shopping cart contents (legacy dict-based interface)."""
    print("=== Shopping Cart ===")
    for item, price in items.items():
        print(f"  {item}: ${price:.2f}")
    total = calculate_total(list(items.values()))
    print(f"  TOTAL: ${total:.2f}")
    print("====================")


if __name__ == "__main__":
    shirt = Product("T-shirt", 19.99, stock=10)
    jeans = Product("Jeans", 49.99, stock=5)
    sneakers = Product("Sneakers", 79.99, stock=3)

    cart = Cart()
    cart.add(shirt, 2)
    cart.add(jeans)
    cart.add(sneakers)
    cart.display(discount=10)
