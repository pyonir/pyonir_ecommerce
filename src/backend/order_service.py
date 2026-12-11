import os
from typing import Optional, Dict, Any, List

from .gateways import PayPalClient, SquareClient
from .models import Order, Customer
from .. import PyonirEcommerce

class OrderStatus(str):
    OPEN = 'open'
    SHIPPED = 'shipped'
    DELIVERED = 'delivered'
    CANCELLED = 'cancelled'


class OrderService:
    """Ordering services"""

    def __init__(self, ecommerce_app: PyonirEcommerce):
        paypal_configs = getattr(ecommerce_app.env.paypal, 'sandbox' if ecommerce_app.pyonir_app.is_dev else 'prod')
        square_configs = getattr(ecommerce_app.env.square, 'sandbox' if ecommerce_app.pyonir_app.is_dev else 'prod')
        self.ecommerce_app = ecommerce_app
        self.paypal_client: PayPalClient = PayPalClient(client_secret=paypal_configs.secret, client_id=paypal_configs.client_id, sandbox=ecommerce_app.pyonir_app.is_dev)
        self.square_client: SquareClient = SquareClient(env_configs=square_configs, sandbox=ecommerce_app.pyonir_app.is_dev)

    # def _orders(self, gateway: str) -> object:
    #     from pyonir.utils import process_contents
    #     return process_contents(os.path.join(self.ecommerce_app.orders_dirpath, gateway), app_ctx=self.ecommerce_app.app_ctx, file_model=Order)

    def _save_order(self, order_response: dict) -> str:
        """Save an order"""
        order = Order(
            order_id = order_response.get('order_id'),
            status = order_response.get('status'),  # e.g., 'pending', 'shipped', 'delivered', 'cancelled'
            gateway = self.ecommerce_app.gateway,  # e.g, 'paypal', 'stripe', 'square'
            order_items = order_response.get('order_items') or order_response.get('line_items')
        )
        order_saved = order.save(self.ecommerce_app.orders_dirpath)
        return order.order_id if order_saved else f"Error saving {self.ecommerce_app.gateway} order"

    def find_order(self, order_id: str) -> Order | None:
        """Find an order by its order_id"""
        orders = self._orders(self.ecommerce_app.gateway)
        order = getattr(orders, order_id, None)
        return order

    def create_order(self, order_id: str) -> Order:
        """
        Creates an official order confirmed from gateway and user.
        """

        paypal_order = self.paypal_client.capture_order(order_id)
        # open existing capture
        current_order = self.find_order(order_id)
        # update order status
        if current_order:
            paypal_shipping = paypal_order.get('purchase_units')[0].get('shipping')
            paypal_customer = paypal_order.get('payer')
            customer = Customer(email=paypal_customer['email_address'], first_name=paypal_customer['name']['given_name'], last_name=paypal_customer['name']['surname'])
            current_order.status = paypal_order.get('status')
            current_order.shipping = paypal_shipping
            current_order.customer = customer
            current_order.save(self.ecommerce_app.orders_dirpath)
        return current_order

    def checkout(self, order: dict, gateway: str) -> dict[str, Any]:
        """
        Process the user's cart for checkout.

        Returns:
            dict: A generated order ID upon successful checkout.
        """
        if gateway == 'paypal':
            self.ecommerce_app.gateway = 'paypal'
            order_created, order_response = self.paypal_client.create_checkout(**order)
        if gateway == 'square':
            self.ecommerce_app.gateway = 'square'
            order_created, order_response = self.square_client.create_checkout_link(**order)
        if order_created:
            order_response['status'] = OrderStatus.OPEN
            self._save_order(order_response)
        return order_response

    def view_order_history(self, user_id: str) -> List[str]:
        """
        Display a list of past order IDs made by the user.

        Returns:
            List[str]: A list of order identifiers.
        """
        pass

    def cancel_order(self, user_id: str, order_id: str) -> None:
        """
        Cancel an existing order and restock the items.
        """
        pass