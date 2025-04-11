from django.test import TestCase, Client
from django.urls import reverse, NoReverseMatch
from django.contrib.auth.models import User
from products.models import Product
from cart.models import CartItem
import uuid
import json
from django.test.client import RequestFactory
from django.http import HttpRequest
from cart.views import show_cart, add_to_cart, delete_product
import re
from django.db import connection

class CartOWASPTests(TestCase):
    def setUp(self):
        # Create test users
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.other_user = User.objects.create_user(username="otheruser", password="testpass456")
        self.admin_user = User.objects.create_user(username="adminuser", password="adminpass789", is_staff=True, is_superuser=True)
        
        # Create test products
        self.product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="Test Product",
            description="A test product",
            price=10000,
            stock=5,
            product_image="https://example.com/test.jpg",
            user=self.other_user
        )
        
        self.low_stock_product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="Low Stock Product",
            description="A product with low stock",
            price=15000,
            stock=1,
            product_image="https://example.com/low-stock.jpg",
            user=self.other_user
        )
        
        # Set up URLs
        self.show_cart_url = reverse('cart:show_cart')
        self.add_to_cart_url = reverse('cart:add_to_cart', args=[self.product.id])
        self.delete_product_url = reverse('cart:delete_product', args=[self.product.id])
        
        # Set up client
        self.client = Client()
        self.factory = RequestFactory()

    def test_a01_broken_access_control(self):
        # Test 1: Unauthenticated access attempts
        response = self.client.get(self.show_cart_url)
        self.assertEqual(response.status_code, 302)  
        
        # Test 2: Accessing another user's cart data
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        
        # Create a fake request with other_user trying to access user's cart
        self.client.login(username="otheruser", password="testpass456")
        
        # Try to directly modify another user's cart item
        cart_item = CartItem.objects.get(user=self.user, product=self.product)
        response = self.client.post(
            reverse('cart:delete_product', args=[self.product.id]),
            HTTP_REFERER=self.show_cart_url
        )
        
        # Should not affect the original user's cart
        self.assertEqual(CartItem.objects.get(id=cart_item.id).quantity, 2)

    def test_a02_cryptographic_failures(self):
        # Test sensitive data exposure in responses
        self.client.login(username="testuser", password="testpass123")
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        
        response = self.client.get(self.show_cart_url)
        response_text = response.content.decode('utf-8')
        
        # Ensure password hashes are not exposed
        self.assertNotIn(self.user.password, response_text)
        
        # Check that the response doesn't contain sensitive data patterns
        credit_card_pattern = re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b')
        self.assertFalse(credit_card_pattern.search(response_text))

    def test_a03_injection(self):
        # Test SQL Injection protection
        self.client.login(username="testuser", password="testpass123")
        
        # Attempt SQL injection in product_id
        malicious_id = "1; DROP TABLE auth_user; --"
        
        # This should raise an exception due to UUID validation, not execute SQL
        with self.assertRaises(NoReverseMatch):
            bad_url = reverse('cart:add_to_cart', args=[malicious_id])
        
        # Direct attempt at the URL should fail safely
        response = self.client.post(f"/cart/add/{malicious_id}/")
        self.assertIn(response.status_code, [404, 400, 500])
        
        # Verify users table still exists
        self.assertTrue(User.objects.filter(username="testuser").exists())
        
        # Test XSS in product name
        xss_product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="<script>alert('XSS')</script>",
            description="XSS test product",
            price=5000,
            stock=10,
            product_image="https://example.com/xss.jpg",
            user=self.other_user
        )
        
        CartItem.objects.create(user=self.user, product=xss_product, quantity=1)
        response = self.client.get(self.show_cart_url)
        
        # Script tags should be escaped in the response
        self.assertNotIn("<script>alert('XSS')</script>", response.content.decode('utf-8'))
        self.assertIn("&lt;script&gt;alert(&#x27;XSS&#x27;)&lt;/script&gt;", response.content.decode('utf-8'))

    def test_a04_insecure_design(self):
        self.client.login(username="testuser", password="testpass123")
        
        # Test 1: First add a valid quantity to create the cart item
        response = self.client.post(
            self.add_to_cart_url,
            data={'quantity': 3},  # Valid quantity
        )
        self.assertEqual(response.status_code, 200)
        
        # Then try to add more than available stock
        response = self.client.post(
            self.add_to_cart_url,
            data={'quantity': 3},  # This would exceed the stock of 5
        )
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'out_of_stock')
        
        # Test with zero quantity 
        response = self.client.post(
            self.add_to_cart_url,
            data={'quantity': 0},  
        )
        self.assertNotEqual(response.status_code, 500)  #
        
        # Test that the model has proper validation
        with self.assertRaises(Exception):
            # This should raise an exception due to the CHECK constraint
            cart_item = CartItem.objects.get(user=self.user, product=self.product)
            cart_item.quantity = -1
            cart_item.save()



    def test_a05_security_misconfiguration(self):
        # Test CSRF protection is enabled
        client = Client(enforce_csrf_checks=True)
        client.login(username="testuser", password="testpass123")
        
        # Attempt to add to cart without CSRF token
        response = client.post(self.add_to_cart_url)
        self.assertEqual(response.status_code, 403)  
        
        # Test error handling doesn't reveal sensitive information
        response = self.client.post("/cart/add/invalid-uuid/")
        self.assertNotIn("Traceback", response.content.decode('utf-8'))
        self.assertNotIn("Django Version", response.content.decode('utf-8'))

    def test_a06_vulnerable_components(self):
        # Test for eval() usage which can be dangerous
        with open('cart/views.py', 'r') as file:
            code = file.read()
            self.assertNotIn("eval(", code)
            self.assertNotIn("exec(", code)
        
        # Check for safe JSON parsing (using json module instead of eval)
        self.assertIn("import json", code) if "json" in code else True

    def test_a07_identification_authentication_failures(self):
        # Test login requirements
        for url in [self.show_cart_url, self.add_to_cart_url, self.delete_product_url]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)  # Should redirect to login
            self.assertIn('login', response.url)
        
        # Test session fixation protection
        session_key_before = self.client.session.session_key
        self.client.login(username="testuser", password="testpass123")
        session_key_after = self.client.session.session_key
        
        # Session should be regenerated after login
        self.assertNotEqual(session_key_before, session_key_after)

    def test_a08_software_data_integrity_failures(self):
        # Test data integrity in cart operations
        self.client.login(username="testuser", password="testpass123")
        
        # Add item to cart using POST parameters instead of JSON
        response = self.client.post(
            self.add_to_cart_url,
            data={'quantity': 2},  # Use form data instead of JSON
        )
        self.assertEqual(response.status_code, 200)
        
        # Verify data integrity
        cart_item = CartItem.objects.get(user=self.user, product=self.product)
        self.assertEqual(cart_item.quantity, 2)
        
        # Test integrity of price calculations
        response = self.client.get(self.show_cart_url)
        self.assertContains(response, str(self.product.price * 2))


    def test_a09_security_logging_monitoring_failures(self):
        # Test handling of suspicious operations
        self.client.login(username="testuser", password="testpass123")
        
        # Attempt to add a very large quantity
        response = self.client.post(
            self.add_to_cart_url,
            data=json.dumps({'quantity': 999999}),
            content_type='application/json'
        )
        
        # Should be handled gracefully
        self.assertNotEqual(response.status_code, 500)

    def test_a10_server_side_request_forgery(self):
        # Test protection against SSRF in image URLs
        self.client.login(username="testuser", password="testpass123")
        
        # Create product with potentially dangerous URL
        ssrf_product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="SSRF Test Product",
            description="Testing SSRF protection",
            price=5000,
            stock=10,
            product_image="file:///etc/passwd",  # Local file URL that could be used for SSRF
            user=self.other_user
        )
        
        # Add to cart and view cart
        CartItem.objects.create(user=self.user, product=ssrf_product, quantity=1)
        response = self.client.get(self.show_cart_url)
        
        # Check if the dangerous URL is properly handled
        content = response.content.decode('utf-8')
        self.assertIn('onerror="this.src=', content)  # Should have fallback mechanism
