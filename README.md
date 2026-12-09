# CyberCampus – RBAC / ABAC Access Control with Keycloak SSO

A Flask web application that demonstrates layered access control for a fictional university portal.
Every request is checked against authentication, account status, **RBAC** (roles) and **ABAC** (attributes),
and every decision is written to a security audit log.

> Educational project. The demo accounts share a public password – never use them in production.

## Features

- Four profiles: Student, Teacher, Administrator, Visitor
- Local login (Flask-Login, hashed passwords) and optional TOTP 2FA
- SSO with Keycloak (OpenID Connect, Authorization Code + PKCE)
- RBAC stored in SQLite and editable by the admin from a permission matrix
- Three ABAC rules: record owner, semester, account status
- Security logs with filters and CSV / PDF export
- Automated tests with pytest

## Tools

| Tool | Purpose |
|---|---|
| Python 3.10+, Flask | Backend and routes |
| Flask-SQLAlchemy, SQLite | Database |
| Flask-Login, Werkzeug | Sessions and password hashing |
| HTML, CSS, Bootstrap 5 | Interface |
| PyOTP | Two-factor authentication (optional) |
| Authlib | OpenID Connect client |
| ReportLab | PDF export |
| pytest | Automated tests |
| Keycloak + Docker | SSO identity provider |
| Visual Studio Code, Git | Development |

## Quick start

```powershell
git clone https://github.com/<your-username>/cybercampus-rbac-abac-sso.git
cd cybercampus-rbac-abac-sso

py -m venv venv
venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt

py -m flask --app app seed      # create the database with demo data
py app.py                       # start the server
```

Open http://127.0.0.1:5000. On Linux/macOS use `python3` and `source venv/bin/activate`.

Optional: set `SECRET_KEY` before starting (`$env:SECRET_KEY = "a-long-random-string"`).

## Demo accounts

Password for all accounts: `CyberCampus#2026`

| Username | Role | Notes |
|---|---|---|
| `admin01` | Admin | Manages accounts, permissions, logs. Read-only access to grades |
| `teacher01` | Teacher | Computer Science, semester 3 courses |
| `teacher02` | Teacher | Networks, semester 4 courses |
| `student01` | Student | Semester 3 |
| `student02` | Student | Semester 4 |
| `student03` | Student | Semester 3, inactive account |
| `visitor01` | Visitor | Public information only |

`py -m flask --app app seed` resets the database to this state.

## Access control

### RBAC matrix

| Permission | Student | Teacher | Admin | Visitor |
|---|:-:|:-:|:-:|:-:|
| View a course | ✓ | ✓ | ✓ | ✓ (public) |
| Publish a grade | ✗ | ✓ | ✗ | ✗ |
| Edit a grade | ✗ | ✓ | ✗ | ✗ |
| View a student record | ✓ (own) | ✓ (restricted) | ✓ | ✗ |
| Manage accounts | ✗ | ✗ | ✓ | ✗ |
| View the calendar | ✓ | ✓ | ✓ | ✓ (public) |

The admin can only **view** grades. This is enforced by RBAC and again by ABAC, so it holds even if the permission is re-added in the matrix.

### ABAC rules

| Rule | Policy |
|---|---|
| Record owner | `user.id == record.owner_id` (admin allowed; teacher only for semesters they teach) |
| Semester | `user.semester == course.semester` (visitor: public courses only) |
| Account status | `user.account_status == "active"` on every protected route |

Result: **403** when denied, **302** to `/login` when not authenticated.

## Tests

```powershell
py -m pytest                          # full suite
py -m pytest -k T4                    # tests matching a name
py -m pytest > resultats_pytest.txt   # save the report
```

Tests run on an in-memory SQLite database with the demo data, and the report shows the HTTP status code of each test.

## Keycloak SSO

1. Install Docker Desktop and start Keycloak:
   ```powershell
   docker run -p 8080:8080 `
     -e KC_BOOTSTRAP_ADMIN_USERNAME=admin `
     -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin `
     quay.io/keycloak/keycloak:latest start-dev
   ```
2. Open http://localhost:8080 (admin / admin) and create the realm `cybercampus`.
3. Create a client (OpenID Connect):
   - Client ID: `cybercampus-flask`
   - Client authentication: ON, Standard flow checked
   - Valid redirect URI: `http://localhost:5000/sso/callback`
   - Web origins: `http://localhost:5000`
   - Advanced: PKCE method `S256`
   - Copy the client secret from the Credentials tab
4. Create users with the same usernames as CyberCampus and set a non-temporary password.
5. Optional 2FA: Authentication → Required actions → enable **Configure OTP**.
6. Start Flask with SSO enabled and open http://localhost:5000:
   ```powershell
   $env:KEYCLOAK_ENABLED = "1"
   $env:KEYCLOAK_CLIENT_SECRET = "<client secret>"
   py app.py
   ```

The role is never read from the token: it always comes from the CyberCampus database.
An unknown Keycloak user is created as Visitor.

## Security features

- Hashed passwords, generic login errors, brute-force lock (5 attempts)
- CSRF tokens, `HttpOnly` / `SameSite` cookies, security headers
- Authorization checked on the server for every route
- Audit log of every allowed and denied access, with CSV (formula-safe) and PDF export

## Troubleshooting

| Problem | Fix |
|---|---|
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError` | Activate the venv, then `py -m pip install -r requirements.txt` |
| Login fails for all accounts | Run `py -m flask --app app seed` |
| SSO `redirect_uri` error | Open the app on `localhost:5000`, not `127.0.0.1` |
| SSO button missing | Set `KEYCLOAK_ENABLED=1` before starting Flask |

## Limitations

SQLite and the Flask development server are for demonstration only. For production use PostgreSQL,
a WSGI server, HTTPS and `SESSION_COOKIE_SECURE=True`.

## License

Educational project. Add a license (for example MIT) before publishing.
