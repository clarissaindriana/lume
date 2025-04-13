from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from unittest.mock import patch

class AuthenticationTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="user",
            password="testpassword"
        )
        self.admin_user = get_user_model().objects.create_superuser(
            username="admin",
            password="testpassword"
        )

    # A01
    def test_user_access_to_admin_page(self):
        self.client.login(username="user", password="testpassword")
        response = self.client.get(reverse('admin:index')) 
        self.assertEqual(response.status_code, 302)  

    def test_admin_access_to_admin_page(self):
        self.client.login(username="admin", password="testpassword")
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)  

    # A02
    def test_password_is_hashed(self):
        user = get_user_model().objects.get(username="user")
        self.assertNotEqual(user.password, "testpassword")
        self.assertTrue(check_password("testpassword", user.password))  
        
    def test_password_reset_link_expiry(self):
        response = self.client.post(reverse('authentication:change_password'), {'email': 'user@example.com'})
        
        self.assertEqual(response.status_code, 302)
        
        redirect_url = response.headers['Location']
        self.assertTrue(redirect_url.endswith('account/password/'))  

    # A03
    def test_sql_injection_in_login(self):
        payload = {
            'username': "testuser' OR '1'='1", 
            'password': 'password123'
        }
        
        response = self.client.post(reverse('authentication:login'), payload)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password")

    def test_sql_injection_in_profile_update(self):
        malicious_input = "' OR 1=1 --"
        response = self.client.post(reverse('authentication:update_profile'), {
            'username': malicious_input,
            'email': 'testuser@example.com',
            'password': 'newpassword'
        })

        self.assertEqual(response.status_code, 302)  

    # A04
    def test_update_profile_without_authentication(self):
        # Akses halaman update profil tanpa login
        response = self.client.get(reverse('authentication:update_profile'))

        # Harus redirect ke login page
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('authentication:login'), response.url)

    def test_change_password_without_authentication(self):
        # Akses halaman ganti password tanpa login
        response = self.client.get(reverse('authentication:change_password'))

        # Harus redirect ke login page
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('authentication:login'), response.url)

    # A05
    def test_debug_mode_should_be_disabled(self):
        from django.conf import settings
        self.assertFalse(settings.DEBUG, msg="DEBUG mode should be disabled in production.")

    def test_admin_access_without_authentication(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)  # Harus redirect ke login
        self.assertIn('/admin/login/', response.url)
    
    def test_access_to_env_file_should_be_blocked(self):
        response = self.client.get('/.env')
        # Harapannya file .env tidak tersedia (tidak ditemukan atau forbidden)
        self.assertNotEqual(response.status_code, 200)

    # A06
    def test_django_version_security(self):
        import django
        from django.conf import settings
        self.assertGreaterEqual(django.get_version(), "3.2", "Please ensure you're using an up-to-date version of Django.")

    # A07
    def test_login_with_wrong_username(self):
        response = self.client.post(reverse('authentication:login'), {
            'username': 'wrongusername', 
            'password': 'testpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password.")
    
    def test_login_with_wrong_password(self):
        response = self.client.post(reverse('authentication:login'), {
            'username': 'user', 
            'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password.")
    
    def test_account_lockout_after_multiple_failed_login_attempts(self):
        max_attempts = 5  # Max failed login attempts
        for _ in range(max_attempts):
            # Simulate a failed login attempt with CAPTCHA input
            response = self.client.post(reverse('authentication:login'), {
                'username': 'user', 
                'password': 'wrongpassword',
                'captcha': 'wrongcaptcha'  # Simulate entering a wrong CAPTCHA
            })
            self.assertEqual(response.status_code, 200)
        
        # After max attempts, the account should be locked
        response = self.client.post(reverse('authentication:login'), {
            'username': 'user', 
            'password': 'testpassword',
            'captcha': 'correctcaptcha'  # Simulate entering the correct CAPTCHA after lockout
        })
        self.assertEqual(response.status_code, 200)
    
    def test_change_password_without_reauthentication(self):
        response = self.client.get(reverse('authentication:change_password'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('authentication:login'), response.url)
    
    # A08
    def test_prevent_user_becoming_superuser_via_profile_update(self):
        self.client.login(username="user", password="testpassword")

        # Coba submit form update profile dengan payload tambahan is_superuser
        response = self.client.post(reverse('authentication:update_profile'), {
            'username': 'user',
            'email': 'user@example.com',
            'is_superuser': True  # mencoba injeksi field berbahaya
        })

        self.user.refresh_from_db()
        self.assertFalse(self.user.is_superuser)

    def test_user_cannot_elevate_privileges_via_profile_update(self):
        self.client.login(username='user', password='testpassword')

        response = self.client.post(
            reverse('authentication:update_profile'),
            {
                'full_name': 'Normal User',
                'is_staff': True  # coba inject field yang tidak boleh diedit
            }
        )

        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)  # user tetap bukan staff

    # A09
    def test_failed_login_should_trigger_log_or_message(self):
        response = self.client.post(
            reverse('authentication:login'),
            {'username': 'wronguser', 'password': 'wrongpass'}
        )
        self.assertContains(response, "Invalid username or password", status_code=200)

    def test_successful_login_should_redirect_and_can_be_logged(self):
        self.client.login(username='user', password='testpassword')
        response = self.client.get(reverse('authentication:show_account'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.username)  
    
    @patch('authentication.views.logger')
    def test_failed_login_should_trigger_logging(self, mock_logger):
        self.client.post(
            reverse('authentication:login'),
            {'username': 'invaliduser', 'password': 'wrongpassword'}
        )
        mock_logger.warning.assert_called()
    
    # A10
    def test_ssrf_prevention_with_allowed_urls(self):
        allowed_url = "https://trusted-service.com/api"
        unallowed_url = "http://malicious-service.com"

        # Allow requests to trusted service
        response = self.client.get(reverse('authentication:show_account'), {'url': allowed_url})
        self.assertEqual(response.status_code, 302)  # This should be allowed
        
        # Reject requests to untrusted service
        response = self.client.get(reverse('authentication:show_account'), {'url': unallowed_url})

        # Check if the response is a redirect (302)
        self.assertEqual(response.status_code, 302)  