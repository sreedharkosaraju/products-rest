"""
Service layer for Product operations.
Contains business logic and orchestrates operations between repository and views.
"""

from .repositories import ProductRepository
from core.exceptions import (
    ProductNotFoundException,
    ProductAlreadyExistsException,
    ValidationException
)
from core.messages import SUCCESS_MESSAGES, ERROR_MESSAGES
from core.utils.logger import get_logger

logger = get_logger(__name__)


class ProductService:
    """
    Service class for Product business logic.
    Handles validation and business rules before delegating to repository.
    """
    
    @staticmethod
    def get_all_products(filters=None, order_by='-created_at'):
        """
        Get all products with filtering and ordering.
        
        Args:
            filters (dict): Filter parameters
            order_by (str): Field to order by
            
        Returns:
            QuerySet: Product queryset
        """
        logger.info(f"Fetching all products with filters: {filters}")
        try:
            products = ProductRepository.get_all_products(filters, order_by)
            logger.info(f"Successfully retrieved {products.count()} products")
            return products
        except Exception as e:
            logger.error(f"Error in get_all_products: {str(e)}", exc_info=True)
            raise
    
    @staticmethod
    def get_product_by_id(product_id):
        """
        Get a product by its ID.
        
        Args:
            product_id (UUID): Product ID
            
        Returns:
            Product: Product instance
            
        Raises:
            ProductNotFoundException: If product not found
        """
        logger.info(f"Fetching product with ID: {product_id}")
        try:
            product = ProductRepository.get_product_by_id(product_id)
            logger.info(f"Successfully retrieved product: {product.name}")
            return product
        except ProductNotFoundException:
            logger.warning(f"Product not found: {product_id}")
            raise
        except Exception as e:
            logger.error(f"Error in get_product_by_id: {str(e)}", exc_info=True)
            raise
    
    @staticmethod
    def create_product(product_data, user=None):
        """
        Create a new product with business validations.
        
        Args:
            product_data (dict): Product data
            user (User): User creating the product
            
        Returns:
            Product: Created product instance
            
        Raises:
            ProductAlreadyExistsException: If product name already exists
            ValidationException: If validation fails
        """
        logger.info(f"Creating new product: {product_data.get('name')}")
        
        try:
            # Check if product with same name already exists
            existing_product = ProductRepository.get_product_by_name(
                product_data.get('name')
            )
            if existing_product:
                logger.warning(f"Product already exists: {product_data.get('name')}")
                raise ProductAlreadyExistsException(
                    ERROR_MESSAGES['PRODUCT_ALREADY_EXISTS']
                )
            
            # Check if SKU already exists
            if product_data.get('sku'):
                existing_sku = ProductRepository.get_product_by_sku(
                    product_data.get('sku')
                )
                if existing_sku:
                    logger.warning(f"SKU already exists: {product_data.get('sku')}")
                    raise ValidationException("Product with this SKU already exists")
            
            # Add created_by if user is provided
            if user:
                product_data['created_by'] = user
            
            # Create product
            product = ProductRepository.create_product(product_data)
            logger.info(f"Product created successfully: {product.id}")
            return product
            
        except (ProductAlreadyExistsException, ValidationException):
            raise
        except Exception as e:
            logger.error(f"Error in create_product: {str(e)}", exc_info=True)
            raise ValidationException(ERROR_MESSAGES['PRODUCT_CREATION_FAILED'])
    
    @staticmethod
    def update_product(product_id, update_data):
        """
        Update an existing product with business validations.
        
        Args:
            product_id (UUID): Product ID
            update_data (dict): Data to update
            
        Returns:
            Product: Updated product instance
            
        Raises:
            ProductNotFoundException: If product not found
            ValidationException: If validation fails
        """
        logger.info(f"Updating product: {product_id}")
        
        try:
            # Check if product exists
            existing_product = ProductRepository.get_product_by_id(product_id)
            
            # If updating name, check for duplicates
            if 'name' in update_data:
                duplicate = ProductRepository.get_product_by_name(update_data['name'])
                if duplicate and duplicate.id != product_id:
                    logger.warning(f"Product name already exists: {update_data['name']}")
                    raise ProductAlreadyExistsException(
                        ERROR_MESSAGES['PRODUCT_ALREADY_EXISTS']
                    )
            
            # If updating SKU, check for duplicates
            if 'sku' in update_data and update_data['sku']:
                duplicate_sku = ProductRepository.get_product_by_sku(update_data['sku'])
                if duplicate_sku and duplicate_sku.id != product_id:
                    logger.warning(f"SKU already exists: {update_data['sku']}")
                    raise ValidationException("Product with this SKU already exists")
            
            # Update product
            product = ProductRepository.update_product(product_id, update_data)
            logger.info(f"Product updated successfully: {product.id}")
            return product
            
        except (ProductNotFoundException, ProductAlreadyExistsException, ValidationException):
            raise
        except Exception as e:
            logger.error(f"Error in update_product: {str(e)}", exc_info=True)
            raise ValidationException(ERROR_MESSAGES['PRODUCT_UPDATE_FAILED'])
    
    @staticmethod
    def delete_product(product_id):
        """
        Delete a product.
        
        Args:
            product_id (UUID): Product ID
            
        Returns:
            dict: Success message
            
        Raises:
            ProductNotFoundException: If product not found
        """
        logger.info(f"Deleting product: {product_id}")
        
        try:
            ProductRepository.delete_product(product_id)
            logger.info(f"Product deleted successfully: {product_id}")
            return {'message': SUCCESS_MESSAGES['PRODUCT_DELETED']}
            
        except ProductNotFoundException:
            logger.warning(f"Product not found for deletion: {product_id}")
            raise
        except Exception as e:
            logger.error(f"Error in delete_product: {str(e)}", exc_info=True)
            raise ValidationException(ERROR_MESSAGES['PRODUCT_DELETE_FAILED'])
    
    @staticmethod
    def get_products_by_category(category):
        """
        Get products by category.
        
        Args:
            category (str): Product category
            
        Returns:
            QuerySet: Products in the category
        """
        logger.info(f"Fetching products for category: {category}")
        return ProductRepository.get_products_by_category(category)
    
    @staticmethod
    def get_featured_products():
        """
        Get featured products.
        
        Returns:
            QuerySet: Featured products
        """
        logger.info("Fetching featured products")
        return ProductRepository.get_featured_products()
    
    @staticmethod
    def get_low_stock_products(threshold=10):
        """
        Get products with low stock.
        
        Args:
            threshold (int): Stock threshold
            
        Returns:
            QuerySet: Products with low stock
        """
        logger.info(f"Fetching low stock products (threshold: {threshold})")
        return ProductRepository.get_low_stock_products(threshold)
    
    @staticmethod
    def search_products(query):
        """
        Search products by name or description.
        
        Args:
            query (str): Search query
            
        Returns:
            QuerySet: Matching products
        """
        logger.info(f"Searching products with query: {query}")
        return ProductRepository.search_products(query)
