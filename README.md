# CyberCampus — Contrôle d'accès RBAC / ABAC + SSO Keycloak

Application Flask : authentification (Flask-Login, hachage Werkzeug, 2FA TOTP), RBAC administrable (SQLite),
3 règles ABAC, SSO Keycloak (OIDC Authorization Code + PKCE), journaux de sécurité (CSV/PDF), tests pytest et Burp Suite.

## 1. Installation (Windows, VS Code)

```bat
cd CyberCampus
py -m venv venv
venv\Scripts\activate
py -m pip install -r requirements.txt
py -m flask --app app seed      :: crée la base + données de démo
py app.py                       :: http://127.0.0.1:5000
```

Mot de passe de démo de tous les comptes : `CyberCampus#2026` (à ne JAMAIS utiliser en production).

| Compte | Rôle | Attributs |
|---|---|---|
| admin01 | Admin | consulte les notes (lecture seule), gère comptes/permissions/logs |
| teacher01 | Teacher | Informatique, cours 1 et 2 (S3) |
| teacher02 | Teacher | Réseaux, cours 3 et 4 (S4) |
| student01 | Student | S3 (dossier n°1) |
| student02 | Student | S4 (dossier n°2) |
| student03 | Student | S3, **inactive** (dossier n°3) |
| visitor01 | Visitor | — |

Cours : 1 Algorithmique (S3, public) · 2 Python (S3) · 3 Réseaux avancés (S4) · 4 Intro cybersécurité (S4, public).

## 2. Tests automatisés

```bat
py -m pytest -v
```

## 3. Architecture de la décision

`security/access_control.py::authorize` : **Authentification → statut du compte (ABAC 3) → rôle → RBAC → ABAC (dossier / semestre / notes)**.
Chaque route sensible utilise `@permission_required(permission, loader=..., roles=...)` ; chaque décision est écrite dans `audit_logs`.

## 4. Keycloak (SSO)

1. Lancer Keycloak :
   ```bat
   docker run -p 8080:8080 -e KC_BOOTSTRAP_ADMIN_USERNAME=admin -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin quay.io/keycloak/keycloak:latest start-dev
   ```
2. Console http://localhost:8080 → **Create realm** `cybercampus`.
3. **Clients → Create client** : Client ID `cybercampus-flask`, *Client authentication* = ON, *Standard flow* coché.
   - Valid redirect URIs : `http://localhost:5000/sso/callback`
   - Web origins : `http://localhost:5000`
   - Advanced → *Proof Key for Code Exchange Code Challenge Method* = `S256`
   - Onglet **Credentials** : copier le *Client secret*.
4. **Users** : créer `student01`, `teacher01`… (mêmes identifiants que dans CyberCampus) + mot de passe (Credentials, Temporary = OFF).
5. 2FA : *Authentication → Required actions* → activer « Configure OTP », puis l'imposer sur l'utilisateur (Required user actions).
6. Variables d'environnement, puis relancer Flask **et ouvrir `http://localhost:5000`** (même hôte que le redirect URI) :
   ```bat
   set KEYCLOAK_ENABLED=1
   set KEYCLOAK_CLIENT_SECRET=<secret copié>
   py app.py
   ```
Le rôle n'est jamais lu depuis le token : un compte SSO inconnu devient `Visitor`, et un compte existant est lié par `preferred_username`.

## 5. Tests Burp Suite

Réglage : navigateur sur le proxy `127.0.0.1:8080` de Burp (si Keycloak utilise déjà 8080, mets Burp sur 8081).
Connecte-toi en `student01`, active *Intercept*, navigue, puis **Send to Repeater**.

| Test | Requête à rejouer | Attendu |
|---|---|---|
| T1 | `POST /teacher/grades/publish` (`student_id=4&course_id=2&grade=18`) en student01 | 403 |
| T2 | `POST /teacher/grades/1/edit` (`grade=20`) | 403 |
| T3 | `GET /records/1` | 200 |
| T4 | `GET /records/2` (IDOR : change l'ID dans Repeater) | 403 |
| T5 | `GET /courses/3` (cours S4) | 403 |
| T6 | Admin passe student01 en *suspended* ; rejouer `GET /records/1` avec l'ancien cookie | 403 |
| T7 | teacher01 : `POST /teacher/grades/publish` (`student_id=6&course_id=2&grade=16`) | 302 (succès) |
| T8 | visitor01 : `GET /admin/users` | 403 |
| T9 | Sans cookie : `GET /records/1` | 302 vers `/login` |

Notes : les `POST` exigent le jeton CSRF — copie `csrf_token` depuis le formulaire HTML (champ caché) et le cookie `session` courant.
Teste aussi : changement de méthode (`GET` sur une route `POST` → 405), IDs négatifs ou inexistants (404), réutilisation d'un cookie après déconnexion (302), `grade=999` (400).
Pour chaque test, garde une capture : requête, réponse, résultat attendu.

## 6. Règle sur les notes
| Profil | Consulter | Publier | Modifier |
|---|---|---|---|
| Étudiant | ses notes publiées | ✗ | ✗ |
| Enseignant | notes de ses cours | ✓ (ses cours, même semestre) | ✓ |
| Administrateur | toutes les notes (`/admin/grades`) | ✗ | ✗ |
| Visiteur | ✗ | ✗ | ✗ |
