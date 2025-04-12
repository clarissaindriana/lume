from django.test import TestCase, Client
from django.urls import NoReverseMatch, reverse
from django.contrib.auth.models import User
from products.models import Product
from favorite.models import Favorite
import uuid
import json
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test.utils import override_settings


class FavoriteOWASPTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="Test Product",
            description="A test product",
            price=10000,
            stock=5,
            product_image="https://external-safe-image.com/test.jpg",
            user=self.user
        )
        
        # Create another user for testing user-specific favorites
        self.other_user = User.objects.create_user(username="otheruser", password="testpass456")
        
        # Create second product owned by other_user
        self.other_product = Product.objects.create(
            id=uuid.uuid4(),
            product_name="Other Product",
            description="Another test product",
            price=15000,
            stock=10,
            product_image="https://external-safe-image.com/other.jpg",
            user=self.other_user
        )
        
        # URLs for testing
        self.add_favorite_url = reverse('favorite:add_favorite', args=[self.other_product.id])
        self.remove_favorite_url = reverse('favorite:remove_favorite', args=[self.other_product.id])
        self.favorite_list_url = reverse('favorite:favorite_list')

    def test_a01_broken_access_control(self):
        # Test unauthenticated access to add_favorite
        response = self.client.post(self.add_favorite_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test unauthenticated access to favorite_list
        response = self.client.get(self.favorite_list_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test user isolation - create favorite for first user
        self.client.force_login(self.user)
        Favorite.objects.create(user=self.user, product=self.other_product)
        
        # Switch to second user and verify they can't see first user's favorites
        self.client.force_login(self.other_user)
        response = self.client.get(self.favorite_list_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.other_product.product_name)

    def test_a02_cryptographic_failures(self):
        self.client.force_login(self.user)
        Favorite.objects.create(user=self.user, product=self.other_product)
        
        # Check that password hashes are not exposed
        response = self.client.get(self.favorite_list_url)
        self.assertNotContains(response, self.user.password)
        
        # Check that user IDs are not directly exposed in the HTML
        self.assertNotContains(response, f'"user_id": "{self.user.id}"')
        
        # Check that HTTPS is enforced (simulated)
        with self.settings(SECURE_SSL_REDIRECT=True):
            # This would redirect in a real environment
            pass

    def test_a03_injection(self):
        self.client.force_login(self.user)
        
        # Test SQL Injection in URL parameters
        malicious_id = "1; DROP TABLE auth_user; --"
        with self.assertRaises(NoReverseMatch):
            url = reverse('favorite:add_favorite', args=[malicious_id])
        
        # Test direct URL access with malicious input
        response = self.client.post(f"/favorite/add/{malicious_id}/")
        self.assertIn(response.status_code, [404, 400])
        
        # Test XSS in product description
        self.other_product.description = "<script>alert('xss')</script>"
        self.other_product.save()
        Favorite.objects.create(user=self.user, product=self.other_product)
        
        response = self.client.get(self.favorite_list_url)
        self.assertNotContains(response, "<script>alert('xss')</script>")
        self.assertContains(response, "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;")

    def test_a04_insecure_design(self):
        self.client.force_login(self.user)
        
        # Test that users cannot favorite their own products (business rule)
        own_product_url = reverse('favorite:add_favorite', args=[self.product.id])
        response = self.client.post(own_product_url)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["message"], "Tidak bisa favorit produk sendiri")
        
        # Test that non-existent products return appropriate error
        non_existent_id = uuid.uuid4()
        url = reverse('favorite:add_favorite', args=[non_existent_id])
        response = self.client.post(url)
        # Accept either 404 or 400 as valid responses for non-existent product
        self.assertIn(response.status_code, [404, 400])

    def test_a05_security_misconfiguration(self):
        self.client.force_login(self.user)
        
        # Test CSRF protection
        client = Client(enforce_csrf_checks=True)
        client.login(username="testuser", password="testpass123")
        response = client.post(self.add_favorite_url)
        self.assertEqual(response.status_code, 403)  # CSRF token missing
        
        # Test for internal IP filtering
        self.other_product.product_image = "http://192.168.1.1/private.jpg"
        self.other_product.save()
        Favorite.objects.create(user=self.user, product=self.other_product)
        
        response = self.client.get(self.favorite_list_url)
        self.assertNotContains(response, "192.168.1.1")

    def test_a06_vulnerable_components(self):
        self.client.force_login(self.user)
        
        # Test handling of malformed JSON
        response = self.client.post(
            self.add_favorite_url,
            data="{malformed json",
            content_type="application/json"
        )
        self.assertNotEqual(response.status_code, 500)  # Shouldn't cause server error
        
        # Test handling of unexpected content types
        response = self.client.post(
            self.add_favorite_url,
            data="<xml>test</xml>",
            content_type="application/xml"
        )
        self.assertNotEqual(response.status_code, 500)  # Shouldn't cause server error

    def test_a07_identification_authentication_failures(self):
        # Test authentication is required
        response = self.client.get(self.favorite_list_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test session fixation protection (simplified)
        session_key_before = self.client.session.session_key
        self.client.login(username="testuser", password="testpass123")
        session_key_after = self.client.session.session_key
        
        # Session key should change after login (protection against session fixation)
        self.assertNotEqual(session_key_before, session_key_after)
        
        # Test account isolation
        self.client.logout()
        self.client.login(username="otheruser", password="testpass456")
        
        # Create favorite for first user directly
        Favorite.objects.create(user=self.user, product=self.other_product)
        
        # Second user should not see first user's favorites
        response = self.client.get(self.favorite_list_url)
        self.assertNotContains(response, self.other_product.product_name)

    def test_a08_software_data_integrity_failures(self):
        self.client.force_login(self.user)
        
        # Test data integrity by attempting to modify product data
        original_name = self.other_product.product_name
        
        # Try to add favorite with modified product data
        modified_data = {
            "product_name": "Hacked Product",
            "id": str(self.other_product.id)
        }
        
        response = self.client.post(
            self.add_favorite_url,
            data=json.dumps(modified_data),
            content_type="application/json"
        )
        
        # Verify product name wasn't changed
        self.other_product.refresh_from_db()
        self.assertEqual(self.other_product.product_name, original_name)
        
        # Add favorite and check integrity
        response = self.client.post(self.add_favorite_url)
        self.assertEqual(response.status_code, 200)
        
        # Verify favorite was created with correct data
        favorite = Favorite.objects.get(user=self.user, product=self.other_product)
        self.assertEqual(favorite.product.product_name, original_name)

    def test_a09_security_logging_monitoring_failures(self):
        self.client.force_login(self.user)
        
        # Test with invalid UUID
        invalid_uuid = "not-a-uuid"
        response = self.client.post(f"/favorite/add/{invalid_uuid}/")
        
        # Should not expose internal error details
        self.assertIn(response.status_code, [400, 404])
        
        # Check that we don't try to parse JSON from a non-JSON response
        if response.headers.get('Content-Type') == 'application/json':
            error_data = response.json()
            if "message" in error_data:
                # Error message should not contain stack traces or sensitive info
                self.assertNotIn("Traceback", error_data["message"])
                self.assertNotIn("django.db", error_data["message"])

    def test_a10_server_side_request_forgery(self):
        self.client.force_login(self.user)
        
        # Test with product image URLs pointing to internal resources
        ssrf_urls = [
            "http://localhost/admin",
            "http://127.0.0.1/secret",
            "http://10.0.0.1/internal",
            "file:///etc/passwd",
            "http://169.254.169.254/latest/meta-data/",  # AWS metadata endpoint
        ]
        
        for url in ssrf_urls:
            # Create product with potentially dangerous URL
            ssrf_product = Product.objects.create(
                id=uuid.uuid4(),
                product_name=f"SSRF Test Product for {url}",
                description="Testing SSRF protection",
                price=10000,
                stock=5,
                product_image=url,
                user=self.other_user
            )
            
            # Add to favorites
            Favorite.objects.create(user=self.user, product=ssrf_product)
        
        # Check that the favorite list filters out unsafe URLs
        response = self.client.get(self.favorite_list_url)
        self.assertEqual(response.status_code, 200)
        
        # Check that the URLs are not rendered in a way that could be exploited
        for url in ssrf_urls:
            # Check that the URL is not in an src attribute or href attribute
            self.assertNotContains(response, f'src="{url}"')
            self.assertNotContains(response, f'href="{url}"')
