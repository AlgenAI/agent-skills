# Python web frameworks

## Where authentication lives
- **FastAPI / Starlette**: `Depends(...)` on the route, on `APIRouter(dependencies=[...])`, or on
  `include_router(..., dependencies=[...])`; middleware added with `add_middleware`. A router
  mounted without dependencies under an authenticated prefix is still open.
- **Flask**: `@login_required`-style decorators, `before_request` hooks on the app or a
  blueprint. A blueprint registered without its hook is open.
- **Django**: `LoginRequiredMiddleware` (Django 5.1+) or decorators and mixins per view;
  Django REST framework's `DEFAULT_PERMISSION_CLASSES` is `AllowAny` unless settings change it,
  so check settings first, then each view's `permission_classes`.
- Object-level checks (the record belongs to the user, C2) are code in each handler or a
  queryset filter; a role check alone allows reading another person's record by ID.

## Where personal data hides
- Pydantic or serializer models that return whole ORM objects (`from_attributes=True`,
  `fields = "__all__"`): every new column becomes part of the API (B8, C2).
- Background tasks and Celery payloads, which land in the broker (Redis, SQS) unencrypted and
  outlive the request (E3).
- `logging` with request bodies, `print` in workers, Sentry with `send_default_pii=True` (C6).
- Admin sites (`django.contrib.admin`, Flask-Admin) exposing every model (C2).

## What the scanner sees, and misses
- Sees: FastAPI, Starlette and Flask decorator routes with router prefixes and dependencies
  across modules; auth middleware; tables from SQLAlchemy, Alembic and SQL; deletion code.
- Misses: Django `urls.py` routes and class-based views, DRF viewsets and routers. Read
  `settings.py` (`MIDDLEWARE`, `REST_FRAMEWORK`) and the URL configuration by hand.

## Fix shapes
- Authentication as a router-level dependency, object ownership in one helper, and a test that
  walks `app.routes` and fails on any route without the dependency (fix-patterns.md).
