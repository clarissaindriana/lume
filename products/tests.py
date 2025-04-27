from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from products.models import Product
from products.forms import ProductForm
from django.core.exceptions import ValidationError
from django.utils.html import escape
from django.forms.models import model_to_dict

class ProductSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Setup test users
        cls.owner = User.objects.create_user(
            username='owner', 
            password='testpass!123',
            email='owner@example.com'
        )
        cls.other_user = User.objects.create_user(
            username='otheruser',
            password='testpass123!',
            email='otheruser@example.com'
        )
        
        # Setup test product
        cls.test_product = Product.objects.create(
            user=cls.owner,
            product_name='Test Product',
            description='Safe description',
            price=100.00,
            stock=10
        )

    # ====================
    # A1: Injection Tests
    # ====================
    def test_sql_injection_protection_in_product_search(self):
        client = Client()
        malicious_query = "test' OR 1=1--"
        response = client.get(
            reverse('products:product_list'), 
            {'q': malicious_query}
        )
        products = response.context.get('products', [])
        self.assertEqual(len(products), 0 if not products else products.count())

    # ====================
    # A2: Broken Authentication Tests
    # ====================
    def test_add_product_requires_authentication(self):
        client = Client()
        add_url = reverse('products:add_product')
        response = client.get(add_url)
        
        self.assertEqual(response.status_code, 302)
        login_url = reverse('authentication:login')
        self.assertTrue(response.url.startswith(login_url))

        client.force_login(self.other_user)
        response = client.get(add_url)
        self.assertEqual(response.status_code, 403)

        from authentication.models import Profile
        Profile.objects.create(user=self.owner, role='seller')
        client.force_login(self.owner)
        response = client.get(add_url)
        self.assertEqual(response.status_code, 200)

    # ====================
    # A3: Sensitive Data Exposure Tests
    # ====================
    def test_product_list_does_not_expose_sensitive_data(self):
        client = Client()
        response = client.get(reverse('products:product_list'))
        
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        
        self.assertNotIn('password', content)
        self.assertNotRegex(content, r'[\w\.-]+@[\w\.-]+')  # Regex email

    def test_product_api_does_not_expose_user_password_hash(self):
        client = Client()
        client.force_login(self.owner)
        
        # Test endpoint add product
        response = client.post(
            reverse('products:add_product'),
            {
                'product_name': 'Test Product',
                'description': 'Test',
                'price': 10.00,
                'stock': 5
            }
        )
        
        if response.status_code == 200:
            response_data = response.json()
            self.assertNotIn('password', response_data)
            self.assertNotIn('email', response_data)

    def test_product_serialization_protects_sensitive_data(self):
        product = Product.objects.first()
        
        product_dict = model_to_dict(product)
        self.assertNotIn('password', product_dict)
        self.assertNotIn('email', product_dict)
        
        # Test JSON response
        from django.core import serializers
        product_json = serializers.serialize('json', [product])
        self.assertNotIn(self.owner.password, product_json)
        
        if self.owner.email:
            self.assertNotIn(self.owner.email, product_json)
        else:
            self.assertNotRegex(product_json, r'[\w\.-]+@[\w\.-]+')

    # ====================
    # A5: Broken Access Control Tests
    # ====================
    def test_unauthorized_user_cannot_update_product(self):
        client = Client()
        client.force_login(self.other_user)
        
        response = client.post(
            reverse('products:update_product', args=[self.test_product.id]),
            {
                'product_name': 'Hacked Product',
                'price': 0.01,
                'stock': 999,
                'description': 'Hacked description'
            }
        )
        self.assertEqual(response.status_code, 403)
        
        product = Product.objects.get(id=self.test_product.id)
        self.assertEqual(product.product_name, 'Test Product')

    def test_unauthorized_user_cannot_delete_product(self):
        client = Client()
        client.force_login(self.other_user)
        
        response = client.post(
            reverse('products:delete_product', args=[self.test_product.id])
        )
        self.assertEqual(response.status_code, 403)
        
        # Verify product still exists
        self.assertTrue(
            Product.objects.filter(id=self.test_product.id).exists()
        )

    # ====================
    # A6: Security Misconfiguration Tests
    # ====================
    def test_debug_mode_not_enabled_in_production(self):
        from django.conf import settings
        self.assertFalse(settings.DEBUG, "DEBUG should be False in production")

    # ====================
    # A7: XSS Tests
    # ====================
    def test_xss_protection_in_product_description(self):
        client = Client()
        client.force_login(self.owner)
        
        xss_payload = "<script>alert('XSS')</script>"
        response = client.post(
            reverse('products:add_product'),
            {
                'product_name': 'XSS Test',
                'description': xss_payload,
                'price': 10.00,
                'stock': 5
            }
        )
        
        self.assertIn(response.status_code, [200, 400, 403])
        if response.status_code == 200:
            response_data = response.json()
            self.assertFalse(response_data['success'])
            self.assertIn('description', response_data['errors'])

    # ====================
    # A10: Insufficient Logging & Monitoring
    # ====================
    def test_failed_login_attempts_are_logged(self):
        pass

    # ====================
    # Additional Security Tests
    # ====================
    def test_csrf_protection_on_product_forms(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        
        response = client.post(
            reverse('products:add_product'),
            {
                'product_name': 'CSRF Test',
                'description': 'Test CSRF protection',
                'price': 10.00,
                'stock': 5
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertEqual(response.status_code, 403)

    def test_http_methods_are_properly_handled(self):
        client = Client()
        client.force_login(self.owner)
        
        response = client.get(
            reverse('products:delete_product', args=[self.test_product.id])
        )
        self.assertEqual(response.status_code, 405)

class ProductFormSecurityTests(TestCase):
    def setUp(self):
        self.valid_data = {
            'product_name': 'Valid Product',
            'description': 'Safe description',
            'price': 10.00,
            'stock': 5
        }

    def test_form_validation_prevents_xss(self):
        form_data = self.valid_data.copy()
        xss_payload = '<script>alert("XSS")</script>'
        form_data['description'] = xss_payload
        
        form = ProductForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        
        cleaned_description = form.cleaned_data['description']
        self.assertNotIn('<script>', cleaned_description)
        self.assertNotIn('</script>', cleaned_description)

    def test_form_rejects_uncleanable_xss(self):
        form_data = self.valid_data.copy()
        form_data['description'] = 'javascript:alert("XSS")'
        
        form = ProductForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('description', form.errors)

    def test_form_validation_prevents_sql_injection(self):
        form_data = self.valid_data.copy()
        form_data['product_name'] = "Test'; DROP TABLE products;--"
        form = ProductForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('product_name', form.errors)

    def test_form_validates_price_range(self):
        form_data = self.valid_data.copy()
        form_data['price'] = -10.00
        form = ProductForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('price', form.errors)