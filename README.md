## Mysql_MARKx (FastAPI + Microsoft OAuth2 + MySQL)

This service authenticates users with Microsoft (Azure AD) using OAuth 2.0 / OpenID Connect, persists user profiles to MySQL, and records a login activity row on each successful sign-in.

### Key features
- **FastAPI** backend with session middleware
- **Authlib** Microsoft OAuth using OIDC discovery (automatic JWKS)
- **SQLAlchemy** ORM models for MySQL (via `PyMySQL`)
- Two-table model: `users` (master profile) and `USR_LOGIN_TBL` (audit trail)

---

## Project structure

- `main.py`: FastAPI app factory, session middleware, routes, and server start (default `PORT=3000`). Root `GET /` redirects to `GET /login`.
- `app/auth/microsoft_oauth.py`: Microsoft OAuth registration and handlers:
  - `GET /login`: starts the Microsoft sign-in flow
  - `GET /callback-microsoft`: handles the callback, validates tokens using OIDC discovery, falls back to Microsoft Graph `/me` if needed, and returns a JSON payload with `login_id`
- `app/service/auth_service.py`: merges claims/Graph profile and persists user + login record (robust fallbacks to avoid nulls)
- `app/service/login_service.py`: writes an audit row to `USR_LOGIN_TBL`
- `app/dao/*.py`: data access methods
- `app/models/*.py`: SQLAlchemy models
- `app/config/db.py`: database URL builder and `SessionLocal`
- `app/utils/uuid_generator.py`: generates UUIDs for login transactions

---

## Prerequisites

- Python 3.10+
- A MySQL database (Clever Cloud or local)
- An Azure AD App Registration with permission to request `User.Read`

---

## Quick start (local)

1) Create virtual environment and install deps

```bash
python -m venv venv
.\n+venv\Scripts\activate  # Windows PowerShell
pip install -r requirements.txt
```

2) Copy the example env and fill in values

```bash
copy .env.example .env  # Windows
```

3) Start the server

```bash
python main.py
```

4) Open `http://localhost:3000/` → you will be redirected to Microsoft sign-in.

On success, you will receive a JSON response containing your `login_id`. The `users` table will have (or update) one row for your profile, and `USR_LOGIN_TBL` will have a new row for this login.

---

## Environment variables

You can configure the database using a full URL or discrete values. All variables are optional unless marked required.

- **CLIENT_ID** (required): Azure AD application (client) ID
- **CLIENT_SECRET** (required): Azure AD client secret value
- **AUTHORITY** (required): `https://login.microsoftonline.com/{TENANT_ID}`
- **REDIRECT_URI**: Defaults to `http://localhost:3000/callback-microsoft`
- **SCOPE**: Defaults to `openid profile email offline_access User.Read`
- **SESSION_SECRET**: Secret for session middleware (defaults to a dev secret; set a strong value in production)
- **PORT**: Defaults to `3000`

Database (choose one of the following):

- **DATABASE_URL** or **MYSQL_ADDON_URI** or **MYSQL_URL**: Full SQLAlchemy URL, e.g. `mysql+pymysql://user:pass@host:3306/db`
- Or discrete values:
  - **MYSQL_HOST** (or `MYSQL_ADDON_HOST`) – default `localhost`
  - **MYSQL_PORT** (or `MYSQL_ADDON_PORT`) – default `3306`
  - **MYSQL_DATABASE** (or `MYSQL_ADDON_DB`) – default `markx`
  - **MYSQL_USER** (or `MYSQL_ADDON_USER`) – default `root`
  - **MYSQL_PASSWORD** (or `MYSQL_ADDON_PASSWORD`) – default empty
  - **MYSQL_DRIVER** – default `pymysql`

---

## Azure AD configuration (App Registration)

1) Register an application
- Platform: Web
- Redirect URI: `http://localhost:3000/callback-microsoft`

2) Certificates & secrets
- Create a new client secret. Copy the secret **value** into `CLIENT_SECRET`.

3) API permissions
- Add Microsoft Graph → Delegated permissions → `User.Read`
- Click “Grant admin consent” if required by your tenant

4) Endpoints / Authority
- Copy your tenant ID (Directory ID) and set `AUTHORITY` to `https://login.microsoftonline.com/{TENANT_ID}`

Notes
- This app uses the Authorization Code flow with OIDC discovery. We do not rely on implicit flow.
- If you plan to use HTTPS and a different domain, add that redirect URI as well.

---

## Clever Cloud (MySQL) configuration

Retrieve credentials from your Clever Cloud add-on:
- Either copy the full connection string into `DATABASE_URL`
- Or copy discrete values into `MYSQL_ADDON_*` variables

This service automatically creates tables on startup via `Base.metadata.create_all(bind=engine)`.

---

## Endpoints

- `GET /` → Redirects to `/login`
- `GET /login` → Starts Microsoft OAuth
- `GET /callback-microsoft` → Handles callback, persists user and login, returns JSON:

```json
{
  "access_token": "...",
  "user": { "name": "...", "email": "...", "oid": "...", ... },
  "login_id": 123
}
```

---

## Data model

- `users`
  - `id` (PK, autoincrement)
  - `azure_oid` (unique, not null): stable user identifier
  - `email` (unique, not null)
  - `name`, `job_title`, `upn`, `tenant_id`

- `USR_LOGIN_TBL`
  - `S_NO` (PK, autoincrement)
  - `TRANS_UUID` (generated UUID per login)
  - `USR_NAME`
  - `EMAIL_ID`
  - `TMSTP` (server timestamp)
  - `ACTIVITY_DESC` (e.g., “User Login”)

---

## Troubleshooting

- **Missing `jwks_uri` in metadata**: Ensure we use OIDC discovery (already configured) and `AUTHORITY` points to your tenant: `https://login.microsoftonline.com/{TENANT_ID}`.
- **`OAuth callback failed: 'id_token'`**: Some tenants may not include an ID token. We fall back to Graph `/me`. Ensure scope includes `User.Read` and admin consent granted.
- **`IntegrityError: Column 'azure_oid' cannot be null`**: We now derive identifiers from multiple fields and use fallbacks. If this persists, check that your app has `User.Read` and that the signed-in account has a UPN or email.
- **Redirect URI mismatch**: The redirect in Azure must exactly equal `REDIRECT_URI` (default `http://localhost:3000/callback-microsoft`).
- **Graph `/me` returns 401/403**: Add `User.Read` and grant consent.
- **Cannot connect to MySQL**: Verify `DATABASE_URL` or discrete MySQL envs, firewall allow-listing, and that the driver scheme is `mysql+pymysql://...`.

Tip: Run `python main.py` and watch the console logs. Errors are surfaced as JSON details from the callback.

---

## Production notes

- Set a strong `SESSION_SECRET`
- Use an HTTPS `REDIRECT_URI` (add it in Azure)
- Store secrets in your environment, not in source control
- Consider replacing `create_all` with migrations (Alembic) for schema evolution
- Configure a proper process manager and logging

---

## Contributing / Maintenance

- Keep dependencies up to date (`pip install -U -r requirements.txt`)
- Run formatting/linting as needed; this project favors readable, explicit code

---

## License

This project is provided as-is for educational and internal use. Add your preferred license if sharing externally.
