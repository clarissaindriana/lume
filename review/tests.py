from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from products.models import Product
from review.models import Rating
from django.urls import reverse
from django.core.exceptions import PermissionDenied
from django.db.utils import IntegrityError
import uuid
import time

User = get_user_model()

class ReviewModelTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        # Create a test product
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


class ReviewSystemSecurityTest(TestCase):
    def setUp(self):
        # Create test users
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='securepassword123'
        )
        self.other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='otherpassword123'
        )
        
        # Create test product
        self.product = Product.objects.create(
            id=uuid.uuid4(),
            user=self.user,
            product_name='Professional Camera Tripod',
            description='Sturdy tripod for professional photography',
            price=300.0,
            stock=10,
            brand='Camera Tripod'
        )
        
        # Create test rating
        self.rating = Rating.objects.create(
            user=self.user,
            product=self.product,
            score=4,
            review='This is a test review'
        )
        
        # URLs
        self.show_review_url = reverse('review:show_review', args=[self.product.id])
        self.give_rating_url = reverse('review:give_rating', args=[self.product.id])
        self.delete_review_url = reverse('review:delete_review', args=[self.rating.id])

    # 1. A1:2017 - Injection
    def test_sql_injection_protection(self):
        """Test protection against SQL injection in product_id parameter"""
        # Attempt SQL injection in the URL
        response = self.client.get('/review/1%27%20OR%20%271%27=%271/')
        self.assertNotEqual(response.status_code, 200)
        
        # Test with malicious review content
        self.client.login(username='testuser', password='securepassword123')
        malicious_data = {
            'score': 5,
            'review': "'; DROP TABLE review_rating; --"
        }
        response = self.client.post(self.give_rating_url, malicious_data)
        # Check that the database is still intact
        self.assertTrue(Rating.objects.filter(id=self.rating.id).exists())

    # 2. A2:2017 - Broken Authentication
    def test_authentication_required(self):
        """Test that authentication is required for protected actions"""
        # Try to access give_rating without logging in
        response = self.client.get(self.give_rating_url)
        self.assertEqual(response.status_code, 302)
        
        # Try to delete a review without logging in
        response = self.client.post(self.delete_review_url)
        self.assertEqual(response.status_code, 403)
        
        # Login and verify access is granted
        self.client.login(username='testuser', password='securepassword123')
        response = self.client.get(self.give_rating_url)
        self.assertEqual(response.status_code, 200)


    # 3. A3:2017 - Sensitive Data Exposure
    def test_no_sensitive_data_exposure(self):
        """Test that no sensitive user data is exposed in responses"""
        self.client.login(username='testuser', password='securepassword123')
        response = self.client.get(self.show_review_url)
        
        # Check that password or other sensitive data is not in the response
        self.assertNotContains(response, 'securepassword123')
        self.assertNotContains(response, self.user.email)

    # 4. A4:2017 - XML External Entities (XXE)
    def test_xxe_protection(self):
        """Test protection against XXE attacks"""
        # Django's default parsers protect against XXE
        # This is more of a framework test, but we can check content type handling
        self.client.login(username='testuser', password='securepassword123')
        headers = {'Content-Type': 'application/xml'}
        malicious_xml = """<?xml version="1.0" encoding="ISO-8859-1"?>
        <!DOCTYPE foo [
        <!ELEMENT foo ANY >
        <!ENTITY xxe SYSTEM "file:///etc/passwd" >]>
        <foo>&xxe;</foo>"""
        
        response = self.client.post(self.give_rating_url, data=malicious_xml, content_type='application/xml')
        
        self.assertNotContains(response, 'root:')
        self.assertNotContains(response, '/etc/passwd')


    # 5. A5:2017 - Broken Access Control
    def test_broken_access_control(self):
        """Test that users cannot access or modify other users' data"""
        # Login as other_user
        self.client.login(username='otheruser', password='otherpassword123')
        
        # Try to delete testuser's review
        response = self.client.post(self.delete_review_url)
        self.assertEqual(response.status_code, 403)  # Should be forbidden
        
        # Verify the review still exists
        self.assertTrue(Rating.objects.filter(id=self.rating.id).exists())
        
        # Create a rating for other_user
        other_rating = Rating.objects.create(
            user=self.other_user,
            product=self.product,
            score=2,
            review='Other user review'
        )
        
        # Login as testuser
        self.client.login(username='testuser', password='securepassword123')
        
        # Try to delete other_user's review
        other_delete_url = reverse('review:delete_review', args=[other_rating.id])
        response = self.client.post(other_delete_url)
        self.assertEqual(response.status_code, 403)
        
        # Verify other_user's review still exists
        self.assertTrue(Rating.objects.filter(id=other_rating.id).exists())

    # 6. A6:2017 - Security Misconfiguration
    def test_error_handling(self):
        """Test that error handling doesn't reveal system information"""
        # Try to access a non-existent review
        non_existent_id = uuid.uuid4()
        url = reverse('review:delete_review', args=[non_existent_id])
        
        self.client.login(username='testuser', password='securepassword123')
        response = self.client.get(url)
        
        self.assertNotEqual(response.status_code, 200)
        
        content = response.content.decode('utf-8')
        self.assertNotIn('Django', content)
        self.assertNotIn('Traceback', content)
        self.assertNotIn('SQL', content)

    # 7. A7:2017 - Cross-Site Scripting (XSS)
    def test_xss_protection(self):
        """Test protection against XSS attacks"""
        self.client.login(username='testuser', password='securepassword123')
        
        # Try to submit a review with a script tag
        xss_data = {
            'score': 5,
            'review': '<script>alert("XSS")</script>Malicious review'
        }
        response = self.client.post(self.give_rating_url, xss_data)
        
        # Get the updated review page
        response = self.client.get(self.show_review_url)
        
        # The script tag should be escaped in the response
        self.assertNotContains(response, '<script>alert("XSS")</script>')
        
        content = response.content.decode('utf-8')
        self.assertTrue('&lt;script&gt;' in content or '<script>' not in content)

    # 8. A8:2017 - Insecure Deserialization
    def test_insecure_deserialization(self):
        """Test protection against insecure deserialization"""
        # Django's form handling protects against this
        # We can test by attempting to manipulate the session
        self.client.login(username='testuser', password='securepassword123')
        
        # Try to manipulate cookies/session
        self.client.cookies['malicious_cookie'] = 'O:8:"stdClass":1:{s:4:"file";s:10:"/etc/passwd";}'
        response = self.client.get(self.show_review_url)
        
        # The application should continue to function normally
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'review.html')

    # 9. A9:2017 - Using Components with Known Vulnerabilities
    def test_csrf_protection(self):
        """Test CSRF protection (as an example of security component)"""
        self.client.login(username='testuser', password='securepassword123')
        
        # Try to submit a form without CSRF token
        self.client.handler.enforce_csrf_checks = True
        data = {
            'score': 1,
            'review': 'Attempt to bypass CSRF'
        }
        response = self.client.post(self.give_rating_url, data)
        
        # Should be rejected due to missing CSRF token
        self.assertEqual(response.status_code, 403)

    # 10. A10:2017 - Insufficient Logging & Monitoring
    def test_failed_login_attempts(self):
        """Test handling of failed login attempts"""
        login_url = '/authentication/login/'
        
        response = self.client.post(login_url, {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')
        
        response = self.client.post(login_url, {
            'username': 'testuser',
            'password': 'securepassword123'
        })
        self.assertEqual(response.status_code, 302)


    # Additional functional tests
    def test_show_review_functionality(self):
        """Test that show_review view displays correct information"""
        response = self.client.get(self.show_review_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'review.html')
        
        # Check product is in context
        self.assertEqual(response.context['product'], self.product)
        
        # Check user_rating is None for anonymous user
        self.assertIsNone(response.context['user_rating'])
        
        # Login and check user_rating is available
        self.client.login(username='testuser', password='securepassword123')
        response = self.client.get(self.show_review_url)
        self.assertEqual(response.context['user_rating'], self.rating)

    def test_give_rating_functionality(self):
        """Test that give_rating view allows users to create and update ratings"""
        self.client.login(username='testuser', password='securepassword123')
        
        # Test updating an existing rating
        update_data = {
            'score': 5,
            'review': 'Updated review content'
        }
        response = self.client.post(self.give_rating_url, update_data)
        self.assertRedirects(response, self.show_review_url)
        
        # Check that the rating was updated
        updated_rating = Rating.objects.get(id=self.rating.id)
        self.assertEqual(updated_rating.score, 5)
        self.assertEqual(updated_rating.review, 'Updated review content')
        
        # Test creating a new rating for other_user
        self.client.login(username='otheruser', password='otherpassword123')
        new_data = {
            'score': 3,
            'review': 'New review from other user'
        }
        response = self.client.post(self.give_rating_url, new_data)
        self.assertRedirects(response, self.show_review_url)
        
        # Check that a new rating was created
        new_rating = Rating.objects.get(user=self.other_user, product=self.product)
        self.assertEqual(new_rating.score, 3)
        self.assertEqual(new_rating.review, 'New review from other user')

    def test_delete_review_functionality(self):
        """Test that delete_review view allows users to delete their ratings"""
        self.client.login(username='testuser', password='securepassword123')
        
        # Delete the rating
        response = self.client.post(self.delete_review_url)
        self.assertRedirects(response, self.show_review_url)
        
        # Check that the rating was deleted
        self.assertFalse(Rating.objects.filter(id=self.rating.id).exists())
