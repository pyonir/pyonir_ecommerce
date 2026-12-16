from typing import List

from .. import PyonirEcommerce
from .models import Items, CartItem
from pyonir import PyonirASGIRequest


class CartService:

    def __init__(self, ecommerce_app: PyonirEcommerce):
        self.shop_app = ecommerce_app
        self.cart = []

    async def add_to_cart(self, request: PyonirASGIRequest, product_id: str, quantity: int = 1, attributes: dict = None) -> [CartItem]:
        """
        Add a specified quantity of a product to the user's shopping cart.
        """
        if quantity < 1: quantity = 1
        curr_cart: Items = request.session.get(self.shop_app.session_key, [])
        matched_item = None

        for item in curr_cart:
            pid, qty, attrs = item

            if pid == product_id and attrs == attributes:
                matched_item = item
                break

        if matched_item:
            matched_item[1] += quantity
        else:
            curr_cart.append([
                product_id,
                quantity,
                attributes
            ])

        request.session[self.shop_app.session_key] = curr_cart
        print('cartService', curr_cart)
        res = request.alert(message="Item added to cart")
        request.app.sse.publish(
            event="notification",
            data=res,
            )
        return curr_cart

    def remove_from_cart(self, product_id: str, request: PyonirASGIRequest):
        """
        Remove a product from the user's shopping cart.
        """
        curr_cart: [CartItem] = request.session.get(self.shop_app.session_key, [])
        has_item = [[id, qty, attrs] for id, qty, attrs in curr_cart if id == product_id]
        if has_item:
            curr_cart.remove(has_item.pop(0))
            request.session[self.shop_app.session_key] = curr_cart
            request.alert(message=f"{product_id} was removed from user cart.")

    def view_cart(self, request: PyonirASGIRequest) -> List[CartItem]:
        """
        Display the contents of a user's shopping cart.

        Returns:
            List[Product]: A list of product instances in the cart.
        """
        cart_products: list = request.session.get(self.shop_app.session_key, [])
        cart_items = []
        for pid, qty, attrs in cart_products:
            cart_item: CartItem = CartItem(self.shop_app, item_id=pid, quantity=qty, attributes=attrs)
            # TODO: verify inventory before returning cart items
            cart_items.append(cart_item)
        return cart_items