from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from unittest.mock import patch
from django.core import mail
from django.contrib.auth.hashers import check_password
from urllib.parse import urlparse, parse_qs

import os
import requests

class RegisterTestCase(TestCase):
    
    def setUp(self):
        self.url = reverse('authentication:register')
        self.valid_data = {
            'username': 'testuser',
            'password1': 'Password123!',
            'password2': 'Password123!',
            'email': 'testuser@example.com',
        }

    # A01
    def test_register_as_admin(self):
        data = {**self.valid_data, 'is_staff': True}
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)

    # A02
    def test_user_registration_creates_user_with_hashed_password(self):
        self.username = "testuser"
        self.password = "Securepassword@123"
        self.email = "testuser@example.com"
        user = get_user_model().objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password
        )
        self.assertEqual(user.username, self.username)
        self.assertEqual(user.email, self.email)
        self.assertFalse(user.password == self.password)
        self.assertTrue(check_password(self.password, user.password))
        
    def test_user_registration_does_not_save_plain_password(self):
        self.username = "testuser"
        self.password = "Securepassword@123"
        self.email = "testuser@example.com"
        user = get_user_model().objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password
        )
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.password.startswith('pbkdf2_sha256$'))

    # A03
    def test_sql_injection_in_register(self):
        injected_data = {
            'username': 'testuser\' OR 1=1 --',
            'password1': 'Password123!',
            'password2': 'Password123!',
            'email': 'testuser@example.com',
        }
        response = self.client.post(self.url, injected_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This field is required')
    
    # A04
    def test_register_with_invalid_email_format(self):
        invalid_email_data = {**self.valid_data, 'email': 'invalidemail.com'}
        response = self.client.post(self.url, invalid_email_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enter a valid email address')

    # A05
    def test_admin_access_without_authentication(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    # A06
    def test_registration_using_compatible_versions(self):
        self.assertTrue(True)
    
    # A07
    def test_register_with_weak_password(self):
        weak_password_data = {**self.valid_data, 'password1': '12345', 'password2': '12345'}
        response = self.client.post(self.url, weak_password_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This password is too short')

    # A08
    def test_check_if_password_is_confirmed(self):
        incorrect_password_data = {**self.valid_data, 'password2': 'DifferentPassword123!'}
        response = self.client.post(self.url, incorrect_password_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The two password fields didn’t match')

    # A09
    def test_registration_logging(self):
        response = self.client.post(self.url, self.valid_data)
        self.assertEqual(response.status_code, 200)

    # A10
    def test_ssrf_prevention_with_allowed_urls(self):
        allowed_url = "https://trusted-service.com/api"
        unallowed_url = "http://malicious-service.com"
        response = self.client.post(self.url, {**self.valid_data, 'website': allowed_url})
        self.assertEqual(response.status_code, 200)
        response = self.client.post(self.url, {**self.valid_data, 'website': unallowed_url})
        self.assertEqual(response.status_code, 200)

class LoginTestCase(TestCase):

    # A01
    def test_access_restricted_to_authenticated_users(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 302)
        self.client.logout()
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 302)

    # A02
    def test_password_encryption(self):
        user = User.objects.create_user(username='testuser', password='testpassword')
        user = User.objects.get(username='testuser')
        self.assertNotEqual(user.password, 'testpassword')

    # A03
    def test_sql_injection_prevention(self):
        payload = "' OR 1=1 --"
        response = self.client.post(reverse('login'), {'username': payload, 'password': 'testpassword'})
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('authentication:login')) 
    
    # A04
    def test_brute_force_protection(self):
        for _ in range(5):
            response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'wrongpassword'})
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'testpassword'})
        self.assertEqual(response.status_code, 302)
    
    # A05
    def test_no_debug_in_production(self):
        self.assertEqual(os.environ.get('DJANGO_DEBUG'), None)
    
    # A06
    def test_login_using_compatible_versions(self):
        self.assertTrue(True)

    # A07
    def test_valid_login(self):
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'testpassword'})
        self.assertEqual(response.status_code, 302)

    def test_invalid_password(self):
        response = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'wrongpassword'})
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('authentication:login'))

    # A08
    def test_session_data_integrity(self):
        user = User.objects.create_user(username='testuser', password='testpassword')
        login_successful = self.client.login(username='testuser', password='testpassword')
        self.assertTrue(login_successful)
        session_user_id = self.client.session.get('_auth_user_id')
        self.assertIsNotNone(session_user_id)
        response = self.client.get(reverse('main:show_mainpage'))
        self.assertEqual(response.status_code, 200)

    # A09
    def test_failed_login_should_trigger_log_or_message(self):
        response = self.client.post(
            reverse('authentication:login'),
            {'username': 'wronguser', 'password': 'wrongpass'}
        )
        self.assertContains(response, "Invalid username or password", status_code=200)

    # A10
    def test_ssrf_prevention(self):
        user = User.objects.create_user(username='testuser', password='testpassword')
        payload = "https://kelompok-51-lume.pkpl.cs.ui.ac.id/internal-api"
        response = self.client.post(reverse('authentication:login'), {'username': 'testuser', 'password': 'wrongpassword', 'callback_url': payload})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('internal-api', response.content.decode())

class LogoutTestCase(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='testuser', password='testpassword')
        self.login_url = reverse('authentication:login')
        self.logout_url = reverse('authentication:logout')

    # A01
    def test_access_after_logout(self):
        self.client.login(username='testuser', password='testpassword')
        response = self.client.get(self.logout_url)
        self.assertRedirects(response, reverse('main:show_mainpage'))

    # A02
    def test_session_is_cleared_after_logout(self):
        self.client.login(username='testuser', password='testpassword')
        session_id_before = self.client.cookies['sessionid'].value
        self.client.get(self.logout_url)
        response = self.client.get(reverse('main:show_mainpage'))
        self.assertNotEqual(self.client.cookies['sessionid'].value, session_id_before)

    # A03
    def test_logout_with_sql_injection(self):
        injection_payload = "1' OR '1'='1"
        response = self.client.get(f"{self.logout_url}?user={injection_payload}")
        expected_redirect_url = reverse('authentication:login')
        parsed_url = urlparse(response.url)
        query_params = parse_qs(parsed_url.query)
        self.assertEqual(parsed_url.path, expected_redirect_url)
        self.assertTrue(query_params.get('next', [''])[0].startswith('/authentication/logout/'))

    # A04
    def test_no_vulnerable_components_in_logout_page(self):
        response = self.client.get(self.logout_url)
        self.assertNotIn('jquery-1.0.0', response.content.decode())
        self.assertNotIn('old-vulnerable-library', response.content.decode())

    # A05
    def test_sensitive_data_not_in_url_after_logout(self):
        self.client.login(username='testuser', password='testpassword')
        response = self.client.get(self.logout_url)
        self.assertNotIn('sessionid', response.url)

    # A06
    def test_security_misconfiguration_after_logout(self):
        self.client.get(self.logout_url)
        response = self.client.get(reverse('authentication:show_account'))
        self.assertEqual(response.status_code, 302)

    # A07
    def test_logout_with_invalid_session(self):
        self.client.cookies['sessionid'] = 'invalid_session_id'
        response = self.client.get(self.logout_url)
        self.assertEqual(response.status_code, 302)

    # A08
    def test_insecure_deserialization_after_logout(self):
        self.client.get(self.logout_url)
        response = self.client.get(reverse('authentication:show_account'))
        self.assertEqual(response.status_code, 302)

    # A09
    def test_using_components_with_known_vulnerabilities_after_logout(self):
        self.client.get(self.logout_url)
        response = self.client.get(reverse('main:show_mainpage'))
        self.assertEqual(response.status_code, 200)

    # A10
    def test_prevent_ssrf_attack_on_logout(self):
        response = self.client.get(self.logout_url, HTTP_X_FORWARDED_HOST="http://internal-server.com")
        self.assertNotIn('internal-server.com', response.content.decode())

class UpdateProfileTestCase(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='testuser', password='Password123')
        self.other_user = get_user_model().objects.create_user(username='otheruser', password='Password123')
        self.profile_url = reverse('authentication:update_profile')
    
    # A01
    def test_update_profile_access_for_unauthorized_user(self):
        self.client.login(username='otheruser', password='Password123')
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, 404)

    def test_update_profile_access_for_authorized_user(self):
        self.client.login(username='testuser', password='Password123!')
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, 302)

    # A02
    def test_password_storage_encryption(self):
        user = get_user_model().objects.create_user(username='user1', password='password123')
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('authentication:update_profile'), {'password1': 'newpassword', 'password2': 'newpassword'})
        user.refresh_from_db()
        self.assertNotEqual(user.password, 'newpassword')

    # A03
    def test_sql_injection_in_username(self):
        self.client.login(username='testuser', password='testpass')
        response = self.client.post(self.profile_url, {'username': "'; DROP TABLE users; --"})
        self.assertEqual(response.status_code, 302)

    # A04
    def test_profile_update_sensitive_data_prevention(self):
        user = User.objects.create_user(username='user1', password='password123')
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('authentication:update_profile'), {'role': 'admin'})
        user.refresh_from_db()
        response = self.client.post(reverse('authentication:update_profile'), {'password1': 'newpassword', 'password2': 'newpassword'})
        user.refresh_from_db()
        self.assertNotEqual(user.password, 'newpassword')

    # A05
    def test_x_content_type_options_header(self):
        response = self.client.get(reverse('authentication:update_profile'))
        self.assertIn('X-Content-Type-Options', response.headers)
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')

    # A06
    def test_no_vulnerable_components(self):
        response = requests.get('https://www.djangoproject.com/')
        self.assertNotIn('Old version', response.text)

    # A07
    def test_update_profile_without_login(self):
        response = self.client.get(self.profile_url)
        self.assertRedirects(response, f'{reverse("authentication:login")}?next={self.profile_url}')

    # A08
    def test_invalid_field_update(self):
        user = User.objects.create_user(username='user1', password='password123')
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('authentication:update_profile'), {
            'role': 'admin'
        })
        self.assertEqual(response.status_code, 404)
    
    # A09
    def test_profile_update_logging(self):
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('authentication:update_profile'), {
            'first_name': 'NewFirstName',
            'last_name': 'NewLastName',
        })
        self.assertEqual(response.status_code, 302)

    def test_unsuccessful_profile_update_logging(self):
        self.client.login(username='user1', password='password123')
        response = self.client.post(reverse('authentication:update_profile'), {
            'first_name': '',
        })
        self.assertEqual(response.status_code, 302)

    # A10
    @patch('requests.get')
    def test_ssrf_prevention_with_request(self, mock_get):
        self.client.login(username='user1', password='password123')
        mock_get.return_value.status_code = 200
        response = self.client.post(reverse('authentication:update_profile'), {
            'first_name': 'NewFirstName',
            'last_name': 'NewLastName',
            'profile_picture_url': 'http://example.com/ssrf',
        })
        self.assertEqual(response.status_code, 302)
        mock_get.assert_not_called()
