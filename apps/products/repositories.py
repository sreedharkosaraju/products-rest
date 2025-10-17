"""
Repository layer for Product model.
Handles all database operations and queries.
This layer abstracts database access from business logic.
"""

from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
from .models import Product
from core.exceptions import ProductNotFoundException, DatabaseException
from core.utils.logger import get_logger

logger = get_logger(__name__)


class ProductRepository:
    """
    Repository class for Product model.
    Provides methods for CRUD operations and complex queries.
    """
    
    @staticmethod
    def get_all_products(filters=None, order_by='-created_at'):
        """
        Get all products with optional filtering and ordering.
        
        Args:
            filters (dict): Dictionary of filter parameters
            order_by (str): Field to order by
            
        Returns:
            QuerySet: Filtered and ordered product queryset
        """
        try:
            queryset = Product.objects.all()
            
            # Apply filters if provided
            if filters:
                if 'category' in filters:
                    queryset = queryset.filter(category=filters['category'])
                
                if 'is_active' in filters:
                    queryset = queryset.filter(is_active=filters['is_active'])
                
                if 'in_stock' in filters:
                    queryset = queryset.filter(in_stock=filters['in_stock'])
                
                if 'is_featured' in filters:
                    queryset = queryset.filter(is_featured=filters['is_featured'])
                
                if 'min_price' in filters:
                    queryset = queryset.filter(price__gte=filters['min_price'])
                
                if 'max_price' in filters:
                    queryset = queryset.filter(price__lte=filters['max_price'])
                
                if 'brand' in filters:
                    queryset = queryset.filter(brand__icontains=filters['brand'])
            
            # Apply ordering
            queryset = queryset.order_by(order_by)
            
            logger.debug(f"Retrieved {queryset.count()} products with filters: {filters}")
            return queryset
            
        except Exception as e:
            logger.error(f"Error getting products: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to retrieve products: {str(e)}")
    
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
        try:
            product = Product.objects.get(id=product_id)
            logger.debug(f"Retrieved product: {product.id}")
            return product
            
        except ObjectDoesNotExist:
            logger.warning(f"Product not found with ID: {product_id}")
            raise ProductNotFoundException(f"Product with ID {product_id} not found")
        except Exception as e:
            logger.error(f"Error getting product {product_id}: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to retrieve product: {str(e)}")
    
    @staticmethod
    def get_product_by_name(name):
        """
        Get a product by its name.
        
        Args:
            name (str): Product name
            
        Returns:
            Product: Product instance or None
        """
        try:
            return Product.objects.filter(name=name).first()
        except Exception as e:
            logger.error(f"Error getting product by name: {str(e)}", exc_info=True)
            return None
    
    @staticmethod
    def get_product_by_sku(sku):
        """
        Get a product by its SKU.
        
        Args:
            sku (str): Product SKU
            
        Returns:
            Product: Product instance or None
        """
        try:
            return Product.objects.filter(sku=sku).first()
        except Exception as e:
            logger.error(f"Error getting product by SKU: {str(e)}", exc_info=True)
            return None
    
    @staticmethod
    @transaction.atomic
    def create_product(product_data):
        """
        Create a new product.
        
        Args:
            product_data (dict): Product data
            
        Returns:
            Product: Created product instance
            
        Raises:
            DatabaseException: If creation fails
        """
        try:
            product = Product.objects.create(**product_data)
            logger.info(f"Product created: {product.id} - {product.name}")
            return product
            
        except Exception as e:
            logger.error(f"Error creating product: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to create product: {str(e)}")
    
    @staticmethod
    @transaction.atomic
    def update_product(product_id, update_data):
        """
        Update an existing product.
        
        Args:
            product_id (UUID): Product ID
            update_data (dict): Data to update
            
        Returns:
            Product: Updated product instance
            
        Raises:
            ProductNotFoundException: If product not found
            DatabaseException: If update fails
        """
        try:
            product = ProductRepository.get_product_by_id(product_id)
            
            # Update fields
            for field, value in update_data.items():
                setattr(product, field, value)
            
            product.save()
            logger.info(f"Product updated: {product.id} - {product.name}")
            return product
            
        except ProductNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error updating product {product_id}: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to update product: {str(e)}")
    
    @staticmethod
    @transaction.atomic
    def delete_product(product_id):
        """
        Delete a product.
        
        Args:
            product_id (UUID): Product ID
            
        Returns:
            bool: True if deleted successfully
            
        Raises:
            ProductNotFoundException: If product not found
            DatabaseException: If deletion fails
        """
        try:
            product = ProductRepository.get_product_by_id(product_id)
            product_name = product.name
            product.delete()
            logger.info(f"Product deleted: {product_id} - {product_name}")
            return True
            
        except ProductNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error deleting product {product_id}: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to delete product: {str(e)}")
    
    @staticmethod
    def get_products_by_category(category):
        """
        Get all products in a specific category.
        
        Args:
            category (str): Product category
            
        Returns:
            QuerySet: Products in the category
        """
        try:
            return Product.objects.filter(category=category, is_active=True)
        except Exception as e:
            logger.error(f"Error getting products by category: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_featured_products():
        """
        Get all featured products.
        
        Returns:
            QuerySet: Featured products
        """
        try:
            return Product.objects.filter(is_featured=True, is_active=True)
        except Exception as e:
            logger.error(f"Error getting featured products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_low_stock_products(threshold=10):
        """
        Get products with low stock.
        
        Args:
            threshold (int): Stock threshold
            
        Returns:
            QuerySet: Products with low stock
        """
        try:
            return Product.objects.filter(
                stock_quantity__gt=0,
                stock_quantity__lt=threshold,
                is_active=True
            )
        except Exception as e:
            logger.error(f"Error getting low stock products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def search_products(query):
        """
        Search products by name or description.
        
        Args:
            query (str): Search query
            
        Returns:
            QuerySet: Matching products
        """
        try:
            return Product.objects.filter(
                name__icontains=query
            ) | Product.objects.filter(
                description__icontains=query
            )
        except Exception as e:
            logger.error(f"Error searching products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def bulk_create_products(products_data):
        """
        Create multiple products at once (bulk operation).
        
        Args:
            products_data (list): List of product data dictionaries
            
        Returns:
            list: List of created Product instances
        """
        try:
            products = [Product(**data) for data in products_data]
            created_products = Product.objects.bulk_create(products)
            logger.info(f"Bulk created {len(created_products)} products")
            return created_products
        except Exception as e:
            logger.error(f"Error in bulk create: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to bulk create products: {str(e)}")
    
    @staticmethod
    def bulk_update_products(products, fields):
        """
        Update multiple products at once (bulk operation).
        
        Args:
            products (list): List of Product instances to update
            fields (list): List of field names to update
            
        Returns:
            int: Number of products updated
        """
        try:
            count = Product.objects.bulk_update(products, fields)
            logger.info(f"Bulk updated {count} products")
            return count
        except Exception as e:
            logger.error(f"Error in bulk update: {str(e)}", exc_info=True)
            raise DatabaseException(f"Failed to bulk update products: {str(e)}")
    
    @staticmethod
    def get_products_count():
        """
        Get total count of products.
        
        Returns:
            int: Total number of products
        """
        try:
            return Product.objects.count()
        except Exception as e:
            logger.error(f"Error getting products count: {str(e)}", exc_info=True)
            return 0
    
    @staticmethod
    def get_active_products_count():
        """
        Get count of active products.
        
        Returns:
            int: Number of active products
        """
        try:
            return Product.objects.filter(is_active=True).count()
        except Exception as e:
            logger.error(f"Error getting active products count: {str(e)}", exc_info=True)
            return 0
    
    @staticmethod
    def get_out_of_stock_products():
        """
        Get all products that are out of stock.
        
        Returns:
            QuerySet: Out of stock products
        """
        try:
            return Product.objects.filter(stock_quantity=0, is_active=True)
        except Exception as e:
            logger.error(f"Error getting out of stock products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_products_by_price_range(min_price, max_price):
        """
        Get products within a specific price range.
        
        Args:
            min_price (Decimal): Minimum price
            max_price (Decimal): Maximum price
            
        Returns:
            QuerySet: Products within price range
        """
        try:
            return Product.objects.filter(
                price__gte=min_price,
                price__lte=max_price,
                is_active=True
            )
        except Exception as e:
            logger.error(f"Error getting products by price range: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_expensive_products(threshold=1000):
        """
        Get products above a certain price threshold.
        
        Args:
            threshold (Decimal): Price threshold
            
        Returns:
            QuerySet: Expensive products
        """
        try:
            return Product.objects.filter(price__gte=threshold, is_active=True)
        except Exception as e:
            logger.error(f"Error getting expensive products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_recent_products(days=7):
        """
        Get products created within the last N days.
        
        Args:
            days (int): Number of days to look back
            
        Returns:
            QuerySet: Recent products
        """
        try:
            from django.utils import timezone
            from datetime import timedelta
            
            cutoff_date = timezone.now() - timedelta(days=days)
            return Product.objects.filter(created_at__gte=cutoff_date, is_active=True)
        except Exception as e:
            logger.error(f"Error getting recent products: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_products_with_related(queryset=None):
        """
        Optimize query by using select_related for foreign keys.
        Prevents N+1 query problem.
        
        Args:
            queryset (QuerySet): Optional queryset to optimize
            
        Returns:
            QuerySet: Optimized queryset
        """
        try:
            if queryset is None:
                queryset = Product.objects.all()
            
            return queryset.select_related('created_by')
        except Exception as e:
            logger.error(f"Error optimizing query: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def get_product_statistics():
        """
        Get various statistics about products.
        
        Returns:
            dict: Dictionary containing statistics
        """
        try:
            from django.db.models import Count, Avg, Sum, Max, Min
            
            stats = Product.objects.aggregate(
                total_products=Count('id'),
                active_products=Count('id', filter=Product.objects.filter(is_active=True).query),
                average_price=Avg('price'),
                total_stock=Sum('stock_quantity'),
                max_price=Max('price'),
                min_price=Min('price'),
            )
            
            logger.debug(f"Product statistics: {stats}")
            return stats
        except Exception as e:
            logger.error(f"Error getting product statistics: {str(e)}", exc_info=True)
            return {}
    
    @staticmethod
    def get_products_by_brand(brand):
        """
        Get all products of a specific brand.
        
        Args:
            brand (str): Brand name
            
        Returns:
            QuerySet: Products of the brand
        """
        try:
            return Product.objects.filter(brand__iexact=brand, is_active=True)
        except Exception as e:
            logger.error(f"Error getting products by brand: {str(e)}", exc_info=True)
            return Product.objects.none()
    
    @staticmethod
    def exists_by_name(name):
        """
        Check if a product exists with the given name.
        
        Args:
            name (str): Product name
            
        Returns:
            bool: True if exists, False otherwise
        """
        try:
            return Product.objects.filter(name=name).exists()
        except Exception as e:
            logger.error(f"Error checking product existence: {str(e)}", exc_info=True)
            return False
    
    @staticmethod
    def exists_by_sku(sku):
        """
        Check if a product exists with the given SKU.
        
        Args:
            sku (str): Product SKU
            
        Returns:
            bool: True if exists, False otherwise
        """
        try:
            return Product.objects.filter(sku=sku).exists()
        except Exception as e:
            logger.error(f"Error checking SKU existence: {str(e)}", exc_info=True)
            return False