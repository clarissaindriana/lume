import uuid
import time
from django.test import TestCase
from django.contrib.auth import get_user_model
from products.models import Product
from review.models import Rating

User = get_user_model()

class ReviewModelTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )

        # Create a test product with all required fields including user
        self.product = Product.objects.create(
            id=uuid.uuid4(),
            user=self.user,
            product_name='Professional Camera Tripod',
            description='Sturdy tripod for professional photography',
            price=300.0,
            stock=10,
            brand='Camera Tripod'
        )

        # Create a test review using the Rating model
        self.review = Rating.objects.create(
            user=self.user,
            product=self.product,
            score=5,
            review="Excellent product, highly recommended!"
        )

    def test_review_creation(self):
        """Test that a review can be created with all fields"""
        self.assertEqual(self.review.user, self.user)
        self.assertEqual(self.review.product, self.product)
        self.assertEqual(self.review.review, "Excellent product, highly recommended!")

    def test_review_without_content(self):
        """Test that a rating can be created without review content"""
        empty_review = Rating.objects.create(
            user=self.user,
            product=self.product,
            score=4,
            review=""
        )
        self.assertEqual(empty_review.review, "")

    def test_reviews_ordering(self):
        """Test that reviews are ordered by created_at in descending order"""
        # Add a small delay to ensure different timestamps
        time.sleep(0.1)
        
        # Create a second review
        newer_review = Rating.objects.create(
            user=self.user,
            product=self.product,
            score=3,
            review="Good but could be better"
        )

        # Get all reviews ordered by created_at in descending order
        reviews = list(Rating.objects.order_by('-created_at'))

        # The newer review should come first due to the ordering
        self.assertEqual(reviews[0], newer_review)
        self.assertEqual(reviews[1], self.review)

    def test_review_related_name(self):
        """Test that the related_name for reviews works"""
        # Check that the product has the review in its ratings
        self.assertEqual(self.product.ratings.count(), 1)
        self.assertEqual(self.product.ratings.first(), self.review)

