from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from plugins import PyonirEcommerce

Id = str
Qty = int
Attributes = dict
Items = [Id, Qty, Attributes]

@dataclass
class ProductVariation:
    """
    Represents a specific version of a product that differs from other versions by attributes
    """
    name: str
    cost: float = 0
    variant_type: Optional[str] = None

    def to_dict(self, **kwargs):
        return {
            "name": self.name,
            "cost": self.cost,
            "variant_type": self.variant_type
        }

@dataclass
class ProductInventory:
    """
    Represents a specific version of a product that differs from other versions by attributes
    """
    product_id: str
    variant_id: str
    variation: ProductVariation
    cost: float = 0


@dataclass
class Product:
    """
    Represents a product in the online shop.
    """
    product_id: str
    name: str
    price: float
    stock: int = 0
    description: str = ''
    variations: Optional[dict[str, list[ProductVariation]]] = field(default_factory=dict)
    images: list[str] = field(default_factory=list)
    file_name: str = ''
    inventory: dict = field(default_factory=dict)

    @property
    def sku(self) -> str:
        from pyonir.schemas import PyonirSchema
        return PyonirSchema.generate_uuid(self.file_name)

    @staticmethod
    def generate_variant_sku(attributes: list, product_id: str = "") -> str:
        if not attributes: return ''
        variant_id = ",".join(attributes).replace(" ",'-').lower()
        return f"{product_id}|{variant_id}"

    def generate_variants(self) -> tuple[str, dict, list]:
        """Generates product variants based on configured variations on product"""
        import itertools
        product_code = self.product_id
        variation_names = list(self.variations.keys()) if self.variations else []
        option_combinations = list(itertools.product(*(self.variations[k] for k in variation_names))) if self.variations else []
        if not self.variations: return product_code, dict(stock=-1, cost=self.price), []
        skus = []
        variant_matrix = {"column_order": variation_names}

        for combo in option_combinations:
            variation_values = [str(val.name) for val in combo]
            sku_cost = sum(getattr(val,'cost', 0) for val in combo)
            variant_sku = Product.generate_variant_sku(variation_values, self.product_id)
            # zip(variation_names, variation_values)
            skus.append(variant_sku)
            variant_data = dict(stock=-1, cost=sku_cost)
            variant_matrix[variant_sku] = variant_data

        return product_code, variant_matrix, skus

    def to_cart_item(self, quantity: int, attributes: dict = None) -> 'CartItem':
        product_attrs = []
        if attributes:
            product_attrs: List[ProductVariation] = []
            for variant_name, atrs in attributes.items():
                variants = self.variations.get(variant_name, [])
                max_attrs = len(atrs)
                for v in variants:
                    if v.get('name') in atrs:
                        max_attrs -= 1
                        product_attrs.append(ProductVariation(**v, variant_type=variant_name))
                        if not max_attrs: break

        cart_item = CartItem(quantity=quantity,
                            attributes=product_attrs,
                            name=self.name,
                            price=self.price,
                            product_id=self.product_id)
        if attributes and cart_item.inventory:
            cost = cart_item.inventory.get(attributes, {}).get('cost', 0)
            cart_item.price += cost
            cart_item.stock = cart_item.inventory.get(attributes,{}).get('stock')
        return cart_item

@dataclass
class CartItem:
    _ecommerce_app: PyonirEcommerce
    item_id: str = ''
    quantity: int = 0
    image: str = ''
    attributes: List[ProductVariation] = field(default_factory=list)
    _product: Optional[Product] = None
    _product_sku: str = None

    def __post_init__(self):
        self.attributes = self._process_attributes()
        self.image = self.product.images[0] if self.product.images else ''

    @property
    def product(self) -> Optional[Product]:
        if not self._product:
            product_path = os.path.join(self._ecommerce_app.products_dirpath, self.item_id+'.md')
            product_file = self._ecommerce_app.parse_file(product_path, model=Product)
            self._product = product_file.to_schema()
        return self._product

    @property
    def product_id(self):
        return self.product.product_id if self.product else ''

    @property
    def product_sku(self):
        if not self.product:
            raise AttributeError(f"Product sku can not be generated without a product")
        if self._product_sku:
            return self._product_sku
        self._product_sku = Product.generate_variant_sku(self.attributes)
        return self._product_sku

    @property
    def name(self) -> str:
        return self.product.name if self.product else ''

    @property
    def price(self) -> float:
        return self.product.price if self.product else 0

    @property
    def subtotal(self) -> float:
        if not self.product: return 0
        base_price = self.price
        if self.attributes:
            return sum([self.price]+[a.cost for a in self.attributes]) * self.quantity
        return base_price

    def _process_attributes(self) -> List[ProductVariation]:
        if not self.product: return []
        product_attrs = []
        if self.attributes:
            product_attrs: List[ProductVariation] = []
            for variant_name, atrs in self.attributes.items():
                variants: list[ProductVariation] = self.product.variations.get(variant_name, {})
                max_attrs = len(atrs)
                for v in variants:
                    if v.name in atrs:
                        max_attrs -= 1
                        product_attrs.append(ProductVariation(
                            variant_type=variant_name,
                            name=v.name,
                            cost=v.cost
                        ))
                        if not max_attrs: break
        return product_attrs

    def to_dict(self, **kwargs) -> dict:
        return {
            "product_id": self.product_id,
            "name": self.name,
            "price": self.price,
            "subtotal": self.subtotal,
            "quantity": self.quantity,
            "attributes": self.attributes,
            "image": self.image
        }

@dataclass
class Address:
    """
    Represents a customers address
    """
    name: str
    street: str
    city: str
    state: str
    zip: int
    country: str


@dataclass
class Shipping:
    """
    Represents shipping details for an order.
    """
    full_name: str
    address_line1: str
    address_line2: Optional[str]
    city: str
    state: str
    postal_code: str
    country: str
    phone_number: Optional[str] = None
    delivery_instructions: Optional[str] = None


@dataclass
class Customer:
    """
    Represents a customer
    """
    email: str
    first_name: str
    last_name: str
    phone: str = ''


@dataclass
class Order:
    """
    Represents an order placed by a customer
    """
    order_id: str
    status: str  # e.g., 'pending', 'shipped', 'delivered', 'cancelled'
    gateway: str  # e.g, 'paypal', 'stripe', 'square'
    order_items: list
    shipping: dict = field(default_factory=dict)
    customer: Customer = field(default_factory=dict)
    currency_code: str = 'USD'
    subtotal: float = 0
    tax_total: float = 0
    shipping_total: float = 0
    discount_total: float = 0
    file_name: str = ''

    # @staticmethod
    # def from_file(file_path: str, app_ctx: AppCtx):
    #     from pyonir.utils import get_all_files_from_dir
    #     return get_all_files_from_dir(file_path, app_ctx, entry_type=Order)

    def save(self, orders_dirpath) -> bool:
        """Saves an order to the filesystem in json format"""
        if not self.order_id: return False
        import os
        from pyonir.utils import create_file
        filename = str(self.order_id)
        return create_file(os.path.join(orders_dirpath,self.gateway, filename+".json"), self.__dict__, True)