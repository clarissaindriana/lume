from django.forms import ModelForm
from products.models import Product
from django.core.exceptions import ValidationError
import re

class ProductForm(ModelForm):
    class Meta:
        model = Product
        fields = ["product_name", "product_image", "price", "description", "stock"]
    
    def clean_product_name(self):
        product_name = self.cleaned_data['product_name']
        if re.search(r'[\'";]', product_name):
            raise ValidationError("Nama produk mengandung karakter yang tidak diizinkan")
        return product_name
    
    def clean_description(self):
        description = self.cleaned_data['description']
        if '<script>' in description.lower():
            raise ValidationError("Deskripsi mengandung kode script yang tidak diizinkan")
        return description
    
    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise ValidationError("Harga harus lebih besar dari 0")
        return price