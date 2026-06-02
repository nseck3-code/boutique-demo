"""Simple boutique shop module."""


def calculate_total(prices, discount=0):
    """Calculate total price after applying a discount percentage."""
    subtotal = sum(prices)
    discount_amount = subtotal * (discount / 100)
    return subtotal - discount_amount


def display_cart(items):
    """Display the shopping cart contents."""
    print("=== Shopping Cart ===")
    for item, price in items.items():
        print(f"  {item}: ${price:.2f}")
    total = calculate_total(list(items.values()))
    print(f"  TOTAL: ${total:.2f}")
    print("====================")


if __name__ == "__main__":
    cart = {
        "T-shirt": 19.99,
        "Jeans": 49.99,
        "Sneakers": 79.99,
    }
    display_cart(cart)
