"""
API views for Product CRUD operations.
Controllers that handle HTTP requests and responses.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Product
from .serializers import (
    ProductSerializer,
    ProductListSerializer,
    ProductCreateSerializer,
    ProductUpdateSerializer
)
from .services import ProductService
from .filters import ProductFilter
from .permissions import IsAdminOrReadOnly
from core.exceptions import (
    ProductNotFoundException,
    ProductAlreadyExistsException,
    ValidationException
)
from core.messages import SUCCESS_MESSAGES
from core.utils.logger import get_logger

logger = get_logger(__name__)


class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Product CRUD operations.
    
    Endpoints:
    - GET    /api/v1/products/          - List all products
    - POST   /api/v1/products/          - Create a new product
    - GET    /api/v1/products/{id}/     - Retrieve a product
    - PUT    /api/v1/products/{id}/     - Update a product (full)
    - PATCH  /api/v1/products/{id}/     - Update a product (partial)
    - DELETE /api/v1/products/{id}/     - Delete a product
    """
    
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ['name', 'description', 'brand', 'sku']
    ordering_fields = ['name', 'price', 'created_at', 'stock_quantity']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        """
        Return appropriate serializer class based on action.
        
        Returns:
            Serializer class
        """
        if self.action == 'list':
            return ProductListSerializer
        elif self.action == 'create':
            return ProductCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ProductUpdateSerializer
        return ProductSerializer
    
    def list(self, request, *args, **kwargs):
        """
        List all products with filtering, searching, and pagination.
        
        Query Parameters:
            - page: Page number (default: 1)
            - page_size: Number of items per page (default: 10)
            - category: Filter by category
            - in_stock: Filter by stock status (true/false)
            - is_active: Filter by active status (true/false)
            - min_price: Minimum price filter
            - max_price: Maximum price filter
            - search: Search in name, description, brand, sku
            - ordering: Order by field (prefix with - for descending)
        
        Returns:
            Response: Paginated list of products
        """
        logger.info(f"Listing products - User: {request.user.username}")
        
        try:
            # Get filtered queryset
            queryset = self.filter_queryset(self.get_queryset())
            
            # Paginate queryset
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = self.get_serializer(queryset, many=True)
            return Response({
                'message': SUCCESS_MESSAGES['PRODUCTS_RETRIEVED'],
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"Error listing products: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def retrieve(self, request, pk=None, *args, **kwargs):
        """
        Retrieve a single product by ID.
        
        Args:
            pk: Product ID (UUID)
            
        Returns:
            Response: Product details
        """
        logger.info(f"Retrieving product {pk} - User: {request.user.username}")
        
        try:
            product = ProductService.get_product_by_id(pk)
            serializer = self.get_serializer(product)
            
            return Response({
                'message': SUCCESS_MESSAGES['PRODUCT_RETRIEVED'],
                'data': serializer.data
            })
            
        except ProductNotFoundException as e:
            logger.warning(f"Product not found: {pk}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error retrieving product {pk}: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def create(self, request, *args, **kwargs):
        """
        Create a new product.
        
        Request Body:
            {
                "name": "Product Name",
                "description": "Product description",
                "price": 99.99,
                "stock_quantity": 100,
                "category": "ELECTRONICS",
                "sku": "PROD-001",
                "brand": "Brand Name",
                "weight": 1.5,
                "is_active": true,
                "is_featured": false
            }
        
        Returns:
            Response: Created product details
        """
        logger.info(f"Creating product - User: {request.user.username}")
        
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            # Create product through service layer
            product = ProductService.create_product(
                serializer.validated_data,
                user=request.user
            )
            
            # Serialize the created product
            response_serializer = ProductSerializer(product)
            
            return Response(
                {
                    'message': SUCCESS_MESSAGES['PRODUCT_CREATED'],
                    'data': response_serializer.data
                },
                status=status.HTTP_201_CREATED
            )
            
        except ProductAlreadyExistsException as e:
            logger.warning(f"Product already exists: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_409_CONFLICT
            )
        except ValidationException as e:
            logger.warning(f"Validation error: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error creating product: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def update(self, request, pk=None, *args, **kwargs):
        """
        Update a product (full update - all fields required).
        
        Args:
            pk: Product ID (UUID)
        
        Returns:
            Response: Updated product details
        """
        logger.info(f"Updating product {pk} - User: {request.user.username}")
        
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            # Update product through service layer
            product = ProductService.update_product(pk, serializer.validated_data)
            
            # Serialize the updated product
            response_serializer = ProductSerializer(product)
            
            return Response({
                'message': SUCCESS_MESSAGES['PRODUCT_UPDATED'],
                'data': response_serializer.data
            })
            
        except ProductNotFoundException as e:
            logger.warning(f"Product not found: {pk}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValidationException as e:
            logger.warning(f"Validation error: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error updating product {pk}: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def partial_update(self, request, pk=None, *args, **kwargs):
        """
        Update a product (partial update - only provided fields are updated).
        
        Args:
            pk: Product ID (UUID)
        
        Returns:
            Response: Updated product details
        """
        logger.info(f"Partially updating product {pk} - User: {request.user.username}")
        
        try:
            serializer = self.get_serializer(data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            
            # Update product through service layer
            product = ProductService.update_product(pk, serializer.validated_data)
            
            # Serialize the updated product
            response_serializer = ProductSerializer(product)
            
            return Response({
                'message': SUCCESS_MESSAGES['PRODUCT_UPDATED'],
                'data': response_serializer.data
            })
            
        except ProductNotFoundException as e:
            logger.warning(f"Product not found: {pk}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValidationException as e:
            logger.warning(f"Validation error: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error updating product {pk}: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def destroy(self, request, pk=None, *args, **kwargs):
        """
        Delete a product.
        
        Args:
            pk: Product ID (UUID)
        
        Returns:
            Response: Success message
        """
        logger.info(f"Deleting product {pk} - User: {request.user.username}")
        
        try:
            result = ProductService.delete_product(pk)
            
            return Response(
                result,
                status=status.HTTP_200_OK
            )
            
        except ProductNotFoundException as e:
            logger.warning(f"Product not found: {pk}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error deleting product {pk}: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """
        Get all featured products.
        
        Returns:
            Response: List of featured products
        """
        logger.info(f"Fetching featured products - User: {request.user.username}")
        
        try:
            products = ProductService.get_featured_products()
            serializer = ProductListSerializer(products, many=True)
            
            return Response({
                'message': 'Featured products retrieved successfully',
                'data': serializer.data
            })
            
        except Exception as e:
            logger.error(f"Error fetching featured products: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """
        Get products with low stock.
        
        Query Parameters:
            - threshold: Stock threshold (default: 10)
        
        Returns:
            Response: List of low stock products
        """
        logger.info(f"Fetching low stock products - User: {request.user.username}")
        
        try:
            threshold = int(request.query_params.get('threshold', 10))
            products = ProductService.get_low_stock_products(threshold)
            serializer = ProductListSerializer(products, many=True)
            
            return Response({
                'message': 'Low stock products retrieved successfully',
                'data': serializer.data,
                'threshold': threshold
            })
            
        except Exception as e:
            logger.error(f"Error fetching low stock products: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )