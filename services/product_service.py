import os
from typing import Optional, List

from .models import Product
from .. import PyonirEcommerce


class ProductService:

    def __init__(self, ecommerce_app: PyonirEcommerce):
        # build alternate path for contents and templates
        self.ecommerce_app = ecommerce_app
        self.all_products = None

    def list_products(self) -> List[Product]:
        """
        Return a list of all products available in the catalog.

        Returns:
            List[Product]: A list of product instances.
        """
        self.all_products = self.ecommerce_app.pyonir_app.query_files(
            self.ecommerce_app.products_dirpath,
            self.ecommerce_app.app_ctx,
            model_type=Product
        )
        products = list(self.all_products.__dict__.values())
        return products

    def get_product(self, product_id: str) -> Optional[Product]:
        """
        Retrieve a specific product by its ID.

        Returns:
            Product or None: The product instance if found, else None.
        """
        product_path = os.path.join(self.ecommerce_app.products_dirpath, product_id+'.md')
        product_file = self.ecommerce_app.parse_file(product_path, model=Product)
        product: Product = product_file.to_schema()

        self.add_product_variant(product)
        return product

    def _generate_product_variants(self, product: Product):
        """Generates product variants based on variations available"""
        if product and not product.variations:
            variant_id, variant_data, skus = product.generate_variants()
            self.add_product_variant(variant_id, variant_data)
            return skus
        pass

    def _generate_product_variant(self, product_id: str) -> Optional[Product]:
        product = getattr(self.all_products, product_id)
        if product and not product.variations:
            variant_id, variant_data, skus = product.generate_variants()
            self.add_product_variant(variant_id, variant_data)
            return skus

    def add_product(self, product_id: str, product_data: dict) -> str:
        """
        Add a new product to the product catalog.
        """
        new_product_path = os.path.join(self.ecommerce_app.products_dirpath, product_id)
        new_product = self.ecommerce_app.insert(new_product_path, product_data)
        print(f'New product created! {product_id}')
        return f'New product created! {product_id}'


    def add_product_variant(self, product: Product) -> str:
        """
        Add a new product variant into the inventory catalog.
        """
        from pyonir.core.parser import serializer
        from pyonir.utils import create_file
        if product.inventory: return f"{product.product_id} variants available."
        variant_id, variant_data, skus = product.generate_variants()
        if variant_data:
            new_product_variant_path = os.path.join(self.ecommerce_app.variant_dirpath, variant_id)+'.md'
            f = serializer(variant_data)
            created = create_file(new_product_variant_path, f)
        msg = f'New product variant created! {variant_id}'
        return msg


    def remove_product(self, product_id: str) -> None:
        """
        Remove a product from the catalog using its product ID.
        """
        pass

    def update_stock(self, product_id: str, new_stock: int) -> None:
        """
        Update the stock quantity of an existing product.
        """
        pass

    def add_stock(self, product_id: str, quantity: int) -> None:
        """
        Add new stock for a given product.

        Parameters:
        - product_id: The ID of the product.
        - quantity: Number of units to add.
        """
        pass

    def reduce_stock(self, product_id: str, quantity: int) -> None:
        """
        Deduct a specific quantity of stock for a product.

        Parameters:
        - product_id: The ID of the product.
        - quantity: Number of units to deduct.
        """
        pass

    def get_stock(self, product_id: str, variant_atr: str) -> dict:
        """
        Get the current stock level for a product.

        Returns:
        - int: Current quantity in stock.
        """
        product = getattr(self.shop_app.productService.all_products, product_id)
        variant = product.inventory.get(variant_atr, None)
        variant_cost = variant.get('cost') if variant else 0
        return {"price": product.price + variant_cost,
                "base_price": product.price,
                "product_id": product_id,
                **variant} if variant else {"stock": product.stock}

    def is_in_stock(self, product_id: str, required_quantity: int) -> bool:
        """
        Check whether the required quantity is available for a product.

        Returns:
        - bool: True if enough stock exists, False otherwise.
        """
        pass

    def list_stock_levels(self) -> dict:
        """
        Return a dictionary mapping product IDs to their current stock levels.

        Returns:
        - dict: {product_id: stock_quantity}
        """
        pass