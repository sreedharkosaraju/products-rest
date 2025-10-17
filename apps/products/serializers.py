"""
Serializers for Product model.
Handle serialization/deserialization and validation of product data.
"""

from rest_framework import serializers
from .models import Product
from core.messages import ERROR_MESSAGES, VALIDATION_MESSAGES
from core.utils.logger import get_logger

logger = get_logger(__name__)


class ProductSerializer(serializers.ModelSerializer):
    """
    Main serializer for Product model.
    Handles all CRUD operations with proper validation.
    """
    
    # Read-only fields
    id = serializers.UUIDField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True, format='%Y-%m-%d %H:%M:%S')
    updated_at = serializers.DateTimeField(read_only=True, format='%Y-%m-%d %H:%M:%S')
    in_stock = serializers.BooleanField(read_only=True)
    created_by = serializers.StringRelatedField(read_only=True)
    
    # Computed fields
    formatted_price = serializers.ReadOnlyField()
    is_low_stock = serializers.ReadOnlyField()
    
    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'description',
            'price',
            'formatted_price',
            'stock_quantity',
            'in_stock',
            'is_low_stock',
            'category',
            'sku',
            'brand',
            'weight',
            'is_active',
            'is_featured',
            'created_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'in_stock', 'created_by']
    
    def validate_name(self, value):
        """
        Validate product name.
        
        Args:
            value (str): Product name
            
        Returns:
            str: Validated product name
            
        Raises:
            ValidationError: If name is invalid
        """
        if len(value) < 2:
            logger.warning(f"Product name too short: {value}")
            raise serializers.ValidationError(ERROR_MESSAGES['NAME_TOO_SHORT'])
        
        if len(value) > 200:
            logger.warning(f"Product name too long: {value}")
            raise serializers.ValidationError(ERROR_MESSAGES['NAME_TOO_LONG'])
        
        # Check uniqueness on update
        if self.instance:
            # Updating existing product
            if Product.objects.exclude(id=self.instance.id).filter(name=value).exists():
                raise serializers.ValidationError(ERROR_MESSAGES['PRODUCT_ALREADY_EXISTS'])
        
        return value.strip()
    
    def validate_price(self, value):
        """
        Validate product price.
        
        Args:
            value (Decimal): Product price
            
        Returns:
            Decimal: Validated price
            
        Raises:
            ValidationError: If price is invalid
        """
        if value <= 0:
            logger.warning(f"Invalid price: {value}")
            raise serializers.ValidationError(ERROR_MESSAGES['PRICE_NEGATIVE'])
        
        if value > 9999999.99:
            logger.warning(f"Price too high: {value}")
            raise serializers.ValidationError(ERROR_MESSAGES['PRICE_TOO_HIGH'])
        
        return value
    
    def validate_stock_quantity(self, value):
        """
        Validate stock quantity.
        
        Args:
            value (int): Stock quantity
            
        Returns:
            int: Validated stock quantity
            
        Raises:
            ValidationError: If quantity is invalid
        """
        if value < 0:
            logger.warning(f"Invalid stock quantity: {value}")
            raise serializers.ValidationError(ERROR_MESSAGES['STOCK_NEGATIVE'])
        
        return value
    
    def validate_sku(self, value):
        """
        Validate SKU uniqueness.
        
        Args:
            value (str): SKU value
            
        Returns:
            str: Validated SKU
            
        Raises:
            ValidationError: If SKU already exists
        """
        if not value:
            return value
        
        # Check uniqueness on update
        if self.instance:
            if Product.objects.exclude(id=self.instance.id).filter(sku=value).exists():
                raise serializers.ValidationError("Product with this SKU already exists")
        else:
            if Product.objects.filter(sku=value).exists():
                raise serializers.ValidationError("Product with this SKU already exists")
        
        return value.strip().upper()
    
    def create(self, validated_data):
        """
        Create a new product.
        
        Args:
            validated_data (dict): Validated product data
            
        Returns:
            Product: Created product instance
        """
        # Set created_by to current user if available
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
        
        logger.info(f"Creating new product: {validated_data.get('name')}")
        product = Product.objects.create(**validated_data)
        logger.info(f"Product created successfully with ID: {product.id}")
        
        return product
    
    def update(self, instance, validated_data):
        """
        Update an existing product.
        
        Args:
            instance (Product): Existing product instance
            validated_data (dict): Validated product data
            
        Returns:
            Product: Updated product instance
        """
        logger.info(f"Updating product: {instance.id}")
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        logger.info(f"Product updated successfully: {instance.id}")
        
        return instance


class ProductListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing products.
    Contains only essential fields for better performance.
    """
    
    formatted_price = serializers.ReadOnlyField()
    
    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'price',
            'formatted_price',
            'in_stock',
            'stock_quantity',
            'category',
            'is_active',
            'created_at',
        ]


class ProductCreateSerializer(serializers.ModelSerializer):
    """
    Serializer specifically for product creation.
    Includes only fields needed for creating a product.
    """
    
    class Meta:
        model = Product
        fields = [
            'name',
            'description',
            'price',
            'stock_quantity',
            'category',
            'sku',
            'brand',
            'weight',
            'is_active',
            'is_featured',
        ]
    
    def create(self, validated_data):
        """
        Create product with user context.
        """
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
        
        return Product.objects.create(**validated_data)


class ProductUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer specifically for product updates.
    All fields are optional for partial updates.