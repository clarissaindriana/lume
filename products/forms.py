from django.forms import ModelForm
from products.models import Product
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from urllib.parse import urlparse
import re
import bleach

class ProductForm(ModelForm):
    class Meta:
        model = Product
        fields = ["product_name", "product_image", "price", "description", "stock"]
    
    def clean_product_name(self):
        product_name = self.cleaned_data['product_name']
        if not re.match(r'^[a-zA-Z0-9\s\-]+$', product_name):
            raise ValidationError("Nama produk hanya boleh mengandung huruf, angka, spasi, dan tanda hubung.")
        return product_name
    
    def clean_description(self):
        description = self.cleaned_data['description']
        allowed_tags = ['p', 'br', 'b', 'i', 'ul', 'li', 'ol']  # Hanya izinkan tag aman
        cleaned_description = bleach.clean(
            description,
            tags=allowed_tags,
            strip=True
        )

        max_length = 2000
        if len(cleaned_description) > max_length:
            raise ValidationError(f"Deskripsi tidak boleh lebih dari {max_length} karakter.")

        forbidden_keywords = ['<script>', 'javascript:', 'onload=']
        for keyword in forbidden_keywords:
            if keyword in cleaned_description.lower():
                raise ValidationError("Deskripsi mengandung konten berbahaya.")

        return cleaned_description
    
    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise ValidationError("Harga harus lebih besar dari 0")
        return price

    def clean_stock(self):
        stock = self.cleaned_data['stock']
        if stock < 0:
            raise ValidationError("Stok tidak boleh negatif.")
        return stock
    
    def clean_product_image(self):
        image_url = self.cleaned_data.get('product_image')
        
        if image_url is None:
            return ''

        url_validator = URLValidator()
        try:
            url_validator(image_url)
        except ValidationError:
            raise ValidationError("URL gambar tidak valid.")

        ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
        parsed_url = urlparse(image_url)
        file_extension = parsed_url.path.lower()[-4:]
        
        if not any(file_extension.endswith(ext) for ext in ALLOWED_EXTENSIONS):
            raise ValidationError(
                f"URL harus mengarah ke file gambar dengan ekstensi: {', '.join(ALLOWED_EXTENSIONS)}"
            )

        if self._check_image_url:
            try:
                import requests
                response = requests.head(image_url, timeout=5)
                if not response.ok or 'image/' not in response.headers.get('Content-Type', ''):
                    raise ValidationError("URL tidak mengarah ke file gambar yang valid.")
            except requests.RequestException:
                raise ValidationError("Tidak dapat memverifikasi URL gambar.")

        return image_url

    _check_image_url = False