# Docker Deploy Yo'riqnomasi

## Stack

- Django + Gunicorn
- PostgreSQL
- Redis
- Celery worker
- Nginx

## Serverga tayyorlash

1. Serverga Docker va Docker Compose plugin o'rnating.
2. Loyihani serverga ko'chiring.
3. `.env.example` dan `.env` yarating.
4. Domain, secretlar va database parollarini to'ldiring.
5. `docker compose up --build -d` ni ishga tushiring.

## Asosiy buyruqlar

Build va start:

```bash
docker compose up --build -d
```

Loglar:

```bash
docker compose logs -f web
docker compose logs -f worker
docker compose logs -f nginx
docker compose logs -f postgres
```

Migration:

```bash
docker compose exec web python manage.py migrate
```

Test:

```bash
docker compose exec web python manage.py test
```

Superuser yaratish:

```bash
docker compose exec web python manage.py createsuperuser
```

To'xtatish:

```bash
docker compose down
```

Volume'larni ham tozalash:

```bash
docker compose down -v
```

## Portlar

- `80` -> Nginx
- `8000` -> faqat internal Django container
- `5432` -> externalga ochilmagan PostgreSQL
- `6379` -> externalga ochilmagan Redis

## Muhim envlar

- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DJANGO_SECRET_KEY`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `SKUD_CLIENT_SECRET`
- `SKUD_INTERNAL_API_KEY`

## SSL haqida

Bu stack hozir HTTP bilan keladi.
Productionda quyidagilardan birini qiling:

1. Server oldida Cloudflare yoki boshqa reverse proxy ishlating.
2. Nginx ga SSL sertifikat qo'shing.
3. SSL tayyor bo'lgach `.env` ichida quyidagilarni yoqing:

```env
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SESSION_COOKIE_SECURE=true
DJANGO_CSRF_COOKIE_SECURE=true
DJANGO_SECURE_HSTS_SECONDS=31536000
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=true
DJANGO_SECURE_HSTS_PRELOAD=true
```

## Media fayllar

Compose ichida media bind mount bilan ulangan:

```env
APP_MEDIA_PATH=./media
```

Agar face rasm fayllari boshqa joyda saqlansa, shu pathni o'sha katalogga moslang.

