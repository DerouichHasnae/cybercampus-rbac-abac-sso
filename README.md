# CyberCampus – RBAC / ABAC Access Control with Keycloak SSO

A Flask web application that demonstrates layered access control for a fictional university portal.
Every request is checked against authentication, account status, **RBAC** (roles) and **ABAC** (attributes),
and every decision is written to a security audit log.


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

py -m flask --app app seed     
py app.py                       
```

Open http://127.0.0.1:5000. 


## Demo accounts


| Username | Role | Notes |
|---|---|---|
| `admin01` | Admin | Manages accounts, permissions, logs. Read-only access to grades |
| `teacher01` | Teacher | Computer Science, semester 3 courses |
| `teacher02` | Teacher | Networks, semester 4 courses |
| `student01` | Student | Semester 3 |
| `student02` | Student | Semester 4 |
| `student03` | Student | Semester 3, inactive account |
| `visitor01` | Visitor | Public information only |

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

### ABAC rules

| Rule | Policy |
|---|---|
| Record owner | `user.id == record.owner_id` (admin allowed; teacher only for semesters they teach) |
| Semester | `user.semester == course.semester` (visitor: public courses only) |
| Account status | `user.account_status == "active"` on every protected route |

## Tests

```powershell
py -m pytest                         
```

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

## Security features

- Hashed passwords, generic login errors, brute-force lock (5 attempts)
- CSRF tokens, `HttpOnly` / `SameSite` cookies, security headers
- Authorization checked on the server for every route
- Audit log of every allowed and denied access, with CSV (formula-safe) and PDF export


## License

 No license has been granted
