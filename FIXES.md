# Fixes Applied

## 1. Missing ForeignKey constraints (root cause of the crash)

`backend/app/models/vendor.py` defined SQLAlchemy `relationship()`s between
`Vendor`, `VendorBusinessDetails`, and `VendorCommission`, but the `vendor_id`
columns on the child tables had no `ForeignKey("vendors.id")`. SQLAlchemy
can't infer a join without one, so the ORM mapper configuration crashed with
`NoForeignKeysError` the first time any code touched the `Vendor` model —
which includes every login, registration, and dashboard request. This is
why the server process started fine but every real request failed.

Fixed by adding `ForeignKey("vendors.id")` to both `vendor_id` columns in
`vendor.py`.

While in there, the same missing-FK pattern existed on nearly every other
`*_id` column across the model layer (it just hadn't crashed yet because no
`relationship()` referenced them). Added proper `ForeignKey(...)` constraints
to all of them for real referential integrity at the database level:

- `activity_log.py`: `vendor_id` → vendors.id, `admin_id` → admin_users.id
- `category.py`: `vendor_id` → vendors.id, `product_id` → vendor_products.id, `category_id` → product_categories.id
- `coupon.py`: `vendor_id` → vendors.id
- `notification.py`: `vendor_id` → vendors.id
- `order.py`: `vendor_id` → vendors.id, `order_id` → vendor_orders.id
- `payout.py`: `vendor_id` → vendors.id
- `product.py`: `vendor_id` → vendors.id, `product_id` → vendor_products.id, `variant_id` → product_variants.id
- `return_.py`: `vendor_id` → vendors.id, `order_id` → vendor_orders.id
- `settlement.py`: `vendor_id` → vendors.id
- `shipping.py`: `zone_id` → shipping_zones.id
- `support.py`: `vendor_id` → vendors.id, `ticket_id` → support_tickets.id, `admin_id` → admin_users.id
- `withdrawal.py`: `vendor_id` → vendors.id

## 2. Alembic migrations were never generated

`backend/alembic/versions/` was empty, so there was no schema to apply —
the database tables never existed unless someone manually called
`Base.metadata.create_all()`. Generated a real initial migration
(`be4f198b45ee_initial_schema.py`) covering all 25 tables and their foreign
keys.

## 3. `alembic/env.py` used the wrong database URL

`env.py` set `sqlalchemy.url` from `settings.SYNC_DATABASE_URL` (a plain
`sqlite:///` URL), but `run_async_migrations()` builds an **async** SQLAlchemy
engine from that same config. Async engines require an async driver
(`sqlite+aiosqlite://`), so any Alembic command failed with
`InvalidRequestError: The asyncio extension requires an async driver`.
Fixed by pointing it at `settings.DATABASE_URL` (the async URL) instead.

## How to run it

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head      # creates vendor_portal.db with the full schema
python seed.py             # creates admin user (admin / admin123) + default settings/categories
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Then open `http://localhost:8000` — the FastAPI app serves both the API and
the static frontend from the same port. Register a vendor via
`register.html`, then log in via `login.html`.

## Verified working end-to-end

- `GET /api/health` → 200
- `POST /api/vendor/auth/register` → 201
- `POST /api/vendor/auth/login` → 200, returns JWT
- `GET /api/vendor/profile/me` (authenticated) → 200
- `GET /api/vendor/dashboard/stats` (authenticated) → 200
- `POST /api/vendor/products/` (authenticated) → 201
- `POST /api/admin/auth/login` → 200, returns JWT (note: this endpoint takes
  `username`/`password` as query params, not a JSON body — worth changing to
  a request body for consistency with the vendor login endpoint, but not a
  bug as currently written)

## Not fixed (flagging, not blocking)

- The frontend hardcodes `API_BASE = 'http://localhost:8000'` in
  `assets/app.js`. Fine for local dev; will break if you deploy the backend
  anywhere else without updating this.
- `JWT_SECRET_KEY` in `.env` is a placeholder. Replace with a real random
  secret before deploying anywhere public.
- Admin login takes credentials as query parameters rather than a JSON body
  (inconsistent with vendor login, and query params can end up in server
  logs/browser history). Consider switching to a Pydantic request body.
