# Django School SKUD Starter

Bu loyiha `edu.devel.uz` SKUD attendance integratsiyasi uchun tayyorlangan DRF starter hisoblanadi.

Asosiy komponentlar:

- JWT token olish
- attendance evidence yuborish
- 45 minutlik dars ichida 2 slotli idempotency
- retry-safe Celery task
- admin orqali yuborish loglarini ko'rish
- ichki endpointni `X-Internal-API-Key` bilan himoyalash
- Docker + PostgreSQL + Redis + Nginx deploy stack

Boshlash:

1. `.env.example` ni `.env` ga ko'chiring va qiymatlarni to'ldiring.
2. `python3 -m pip install -r requirements.txt`
3. `python3 manage.py migrate`
4. `python3 manage.py runserver`
5. Alohida oynada `celery -A config worker -l info`
6. Testlar uchun `python3 manage.py test`

To'liq tushuntirish:

- [SKUD implementation guide](./docs/SKUD_IMPLEMENTATION_UZ.md)
- [Docker deploy guide](./docs/DEPLOY_DOCKER_UZ.md)
- [App README](./skud_integration/README.md)

Foydali buyruqlar:

- `./.venv/bin/python manage.py check`
- `./.venv/bin/python manage.py migrate`
- `./.venv/bin/python manage.py test`
- `./.venv/bin/python manage.py retry_due_skud_dispatches`

Docker orqali ishga tushirish:

1. `.env.example` ni `.env` ga ko'chiring.
2. Secret va domainlarni to'ldiring.
3. `docker compose up --build -d`
4. `http://server-ip/health/` ni tekshiring.
