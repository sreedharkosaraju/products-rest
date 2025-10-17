"""
Product model representing the products table in the database.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.models import User
import uuid


class Product(models.Model):
    """
    Product model with all necessary fields and validations.
    """
    
    # Category choices
    CATEGORY_CHOICES = [
        ('ELECTRONICS', 'Electronics'),
        ('CLOTHING', 'Clothing'),
        ('FOOD', 'Food'),
        ('BOOKS', 'Books'),
        ('SPORTS', 'Sports'),
        ('HOME', 'Home & Garden'),
        ('TOYS', 'Toys'),
        ('BEAUTY', 'Beauty'),
        ('OTHER', 'Other'),
    ]
    
    # Primary key - using UUID for better security
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the product"
    )
    
    # Basic product information
    name = models.CharField(
        max_length=200,
        unique=True,
        db_index=True,
        help_text="Product name (must be unique)"
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed product description"
    )
    
    # Pricing information
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(0.01, message="Price must be greater than 0"),
            MaxValueValidator(9999999.99, message="Price exceeds maximum value")
        ],
        help_text="Product price in USD"
    )
    
    # Inventory information
    stock_quantity = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0, message="Stock quantity cannot be negative")],
        help_text="Available stock quantity"
    )
    
    in_stock = models.BooleanField(
        default=True,
        help_text="Whether the product is currently in stock"
    )
    
    # Categorization
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='OTHER',
        db_index=True,
        help_text="Product category"
    )
    
    sku = models.CharField(
        max_length=100,
        unique=True,
        blank=True,
        null=True,
        help_text="Stock Keeping Unit (SKU)"
    )
    
    # Additional attributes
    brand = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Product brand"
    )
    
    weight = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0, message="Weight cannot be negative")],
        help_text="Product weight in kg"
    )
    
    # Status flags
    is_active = models.BooleanField(
        default=True,
        help_text="Whether the product is active"
    )
    
    is_featured = models.BooleanField(
        default=False,
        help_text="Whether the product is featured"
    )
    
    # Audit fields
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_products',
        help_text="User who created this product"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when the product was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when the product was last updated"
    )
    
    class Meta:
        """
        Meta options for the Product model.
        """
        db_table = 'products'
        ordering = ['-created_at']
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['category']),
            models.Index(fields=['created_at']),
            models.Index(fields=['price']),
        ]
    
    def __str__(self):
        """
        String representation of the product.
        
        Returns:
            str: Product name
        """
        return self.name
    
    def save(self, *args, **kwargs):
        """
        Override save method to add custom logic.
        Updates in_stock based on stock_quantity.
        """
        # Automatically set in_stock based on stock_quantity
        self.in_stock = self.stock_quantity > 0
        
        super().save(*args, **kwargs)
    
    @property
    def is_low_stock(self):
        """
        Check if product has low stock (less than 10 units).
        
        Returns:
            bool: True if stock is low, False otherwise
        """
        return 0 < self.stock_quantity < 10
    
    @property
    def formatted_price(self):
        """
        Get formatted price string.
        
        Returns:
            str: Formatted price with currency symbol
        """
        return f"${self.price:.2f}"