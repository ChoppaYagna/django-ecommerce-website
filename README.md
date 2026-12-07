# Django E-Commerce Website

A full-stack e-commerce web application built with Python and Django using the MVT architecture.

![Django e-commerce storefront preview](assets/storefront-preview.svg)

## Features

- Product catalogue with category filtering and search
- User registration, login and logout
- Authentication and access control for cart, checkout and orders
- Permission-based order-status updates for authorised staff
- Cart management with stock checks
- Transactional checkout that creates orders and reduces stock
- Order history restricted to the signed-in customer
- Django admin for categories, products, carts and orders
- Relational database schema using Django ORM
- MySQL support through environment variables, with SQLite for a quick local demo

## Database design

```mermaid
erDiagram
    CATEGORY ||--o{ PRODUCT : contains
    USER ||--o{ CART_ITEM : owns
    PRODUCT ||--o{ CART_ITEM : appears_in
    USER ||--o{ ORDER : places
    ORDER ||--o{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : appears_in
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Use MySQL

Create a database first, then set the variables shown in `.env.example` in your shell:

```sql
CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4;
```

```bash
export MYSQL_DATABASE=ecommerce_db
export MYSQL_USER=root
export MYSQL_PASSWORD='your-password'
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Do not commit a real `.env` file or database password.

## Tests

```bash
python manage.py test
```

The tests cover product search, login protection, cart and checkout flow, stock reduction, customer order privacy and staff permission checks.

## Project structure

```text
config/                 Django project settings and root URLs
store/                  Models, views, forms, admin, URLs and tests
templates/              MVT templates
static/css/             Application styling
```
