# Lume: Security-First E-Commerce Marketplace

A production-ready Django-based e-commerce platform designed with security-driven principles, featuring role-based access control, encrypted communications, and secure authentication mechanisms.

## 🔒 Security Architecture

### Authentication & Authorization
- **Multi-Factor Authentication (MFA)**: Email-based OTP verification (6-digit codes, 5-minute expiry)
- **Password Security**: Django password validators enforce minimum length, complexity, and prevent common/dictionary attacks
- **Session Management**: Secure session handling with Django middleware and authentication decorators
- **Role-Based Access Control (RBAC)**: User and Seller roles with enforced permission boundaries
- **Login Protection**: CAPTCHA enforcement after 5 failed login attempts; attempt tracking via secure sessions
- **Brute Force Mitigation**: Rate limiting and attempt counters prevent unauthorized access

### Data Protection
- **Database Security**: PostgreSQL with mandatory SSL/TLS (`sslmode='require'`)
- **PCI DSS Compliance**: Bank card numbers masked for display (`**** **** **** XXXX`); sensitive data never logged
- **Input Validation**: Form validation, SQL injection prevention through Django ORM
- **CSRF Protection**: Django CSRF middleware prevents cross-site request forgery
- **XFrame Protection**: Clickjacking defense via Django security headers

### Network Security
- **Transport Layer**: HTTPS enforcement in production
- **Secure Headers**: SecurityMiddleware provides X-Frame-Options, X-Content-Type-Options
- **Static File Security**: WhiteNoise middleware securely serves compressed static files
- **Email Verification**: SendGrid integration for authenticated email delivery

## 📋 Core Features

| Module | Functionality | Security Controls |
|--------|---------------|-------------------|
| **Authentication** | Registration, login, OTP verification, profile management, password change | MFA, password validation, session security |
| **Products** | Seller product listing, inventory management | User ownership validation, decimal precision |
| **Cart** | Add/remove items, quantity tracking | Session-based, user-specific carts |
| **Purchase** | Order processing, payment status tracking, shipping management | Transaction safety, order history auditing |
| **Review** | User ratings and reviews | User ownership validation, rating boundaries |
| **Message** | Seller-buyer communication | User authentication required, message threading |
| **Favorite** | Wishlist management | User-specific data isolation |

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL with SSL support
- SendGrid API key

### Installation
```bash
git clone <repository>
cd lume
pip install -r requirements.txt
```

### Environment Setup
```bash
export DB_NAME=your_db_name
export DB_USERNAME=postgres_user
export DB_PASSWORD=secure_password
export DB_HOST=your_host
export DB_PORT=5432
export SENDGRID_API_KEY=your_sendgrid_key
```

### Database Migration
```bash
python manage.py migrate
```

### Run Development Server
```bash
python manage.py runserver
```

### Production Deployment (Docker)
```bash
docker-compose up
```

## 🔐 Security Best Practices Implemented

✅ **Secrets Management**: Environment variables for all sensitive configuration  
✅ **Password Hashing**: Django's PBKDF2 with SHA256  
✅ **OWASP Compliance**: Protection against SQL injection, XSS, CSRF, clickjacking  
✅ **Secure Transactions**: Database transaction safety for payment/order operations  
✅ **Audit Logging**: User action tracking and error logging  
✅ **Data Isolation**: Query filtering ensures users only access their own data  
✅ **SSL/TLS**: Encrypted database connections and HTTPS support  
✅ **Email Security**: Verified email domain registration and SendGrid authentication  

## 📁 Project Structure
```
lume/
├── authentication/    # User registration, login, OTP, profiles, bank cards
├── products/          # Product management and inventory
├── cart/              # Shopping cart functionality
├── purchase/          # Orders, payments, and shipments
├── review/            # Product ratings and reviews
├── message/           # User messaging system
├── favorite/          # Wishlist/favorites
├── lume/              # Project settings and configuration
├── templates/         # Base HTML templates
└── static/            # CSS, JavaScript, images
```

## 🛠 Tech Stack
- **Framework**: Django 5.1.3
- **Database**: PostgreSQL (SSL-enabled)
- **Server**: Gunicorn
- **Static Files**: WhiteNoise
- **Email**: SendGrid
- **Security**: Django built-in security modules, CAPTCHA generation (Pillow)

## 📊 API Endpoints
Protected endpoints require user authentication via Django session middleware. All forms validate CSRF tokens. Payment and sensitive data operations wrapped in database transactions.

## 🎓 Course Context
**Course**: Security-Driven Software Development  
**Group Project**: Implements comprehensive security measures throughout the entire application lifecycle, from authentication to data persistence.

## 📝 License
Internal Project - Group Assignment

---

**Last Updated**: 2025 | **Version**: 1.0 (Secure Edition)
