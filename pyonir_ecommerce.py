from pathlib import Path

from pyonir import PyonirASGIRequest, PyonirPlugin
from pyonir.types.common import AppCoT


class PyonirEcommerce(PyonirPlugin[AppCoT]):

    def __init__(self, app: AppCoT):
        super().__init__(app)
        from .jinja_filters.babelmoney import babelmoney
        from .services.product_service import ProductService
        from .services.cart_service import CartService
        # from .services.order_service import OrderService

        self._name = 'pyonir_ecommerce'
        self._endpoint = '/shop'
        self._plugin_dirpath = app.plugins_dirpath / Path(__file__).parent.name

        # Setup services
        self.session_key = f'{self.name}_cart'
        self.cartService = CartService(self)
        self.productService = ProductService(self)
        # self.orderService = OrderService(self)

        # Setup templates
        app.template_environment.load_template_path(self.templates_dirpath)
        app.template_environment.add_filter(babelmoney)
        self.__post_init__()

    @property
    def templates_dirpath(self) -> Path:
        """Definitions for the actual, sellable item created by combining specific variation options."""
        return Path(self.plugin_dirpath, 'templates')

    @property
    def orders_dirpath(self) -> Path:
        """Directory path for captured orders"""
        return Path(self.pyonir_app.datastore_dirpath, 'orders')

    @property
    def products_dirpath(self) -> Path:
        return Path(self.contents_dirpath, 'products')

    @property
    def variations_dirpath(self) -> Path:
        """Definitions for the attributes or options a product can come in"""
        return Path(self.contents_dirpath, 'variations')

    @property
    def variant_dirpath(self) -> Path:
        """Definitions for the actual, sellable item created by combining specific variation options."""
        return Path(self.contents_dirpath, 'variants')

    @property
    def gateway(self):
        return getattr(self.configs, 'gateway') if hasattr(self.configs, 'gateway') else None

    async def before_response(self, request: PyonirASGIRequest):
        if request.method != 'GET' or not hasattr(self, 'cartService'): return
        cart_items = self.cartService.view_cart(request)
        self.pyonir_app.template_environment.globals['cart_items'] = cart_items
        pass