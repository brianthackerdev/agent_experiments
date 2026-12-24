# Authentication curl evidence

These are observed responses from the local development service on port 5004.
Credentials shown are synthetic local test credentials. JWT values are omitted.

## Incorrect password is rejected

```bash
curl -i -X POST http://localhost:5004/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice-profile-a-updated@example.com","password":"this-is-the-wrong-password-123"}'
```

Observed response:

```http
HTTP/1.1 401 UNAUTHORIZED
Server: Werkzeug/3.1.9 Python/3.13.16
Date: Thu, 24 Dec 2026 09:11:09 GMT
Content-Type: application/json
Content-Length: 63
Connection: close

{"code":"LOGIN_FAILED","message":"Invalid email or password."}
```

## Missing token is rejected

```bash
curl -sS -i http://localhost:5004/auth/me
```

Observed status and body:

```http
HTTP/1.1 401 UNAUTHORIZED

{"code":"UNAUTHORIZED","message":"A valid Bearer token is required."}
```

## Invalid token is rejected

```bash
curl -sS -i http://localhost:5004/auth/me \
  -H "Authorization: Bearer random-invalid-token"
```

Observed status and body:

```http
HTTP/1.1 401 UNAUTHORIZED

{"code":"UNAUTHORIZED","message":"Invalid token."}
```

## Ordinary user is denied admin access

TOKEN_USER represents a fresh login token for ordinary Account A; its value is
not committed.

```bash
curl -sS -i http://localhost:5004/admin/ping \
  -H "Authorization: Bearer $TOKEN_USER"
```

Observed status and body:

```http
HTTP/1.1 403 FORBIDDEN

{"code":"FORBIDDEN","message":"Admin access required."}
```

An admin-token control returned 200 with
`{"message":"Admin access confirmed.","status":"ok"}`.

## Password storage audit

```bash
sqlite3 instance/dev.db '.schema users'
sqlite3 instance/dev.db 'SELECT id, email, password_hash FROM users LIMIT 3;'
.venv/bin/python verify_password_check.py
```

The inspected schema has a password_hash column and no plaintext password column.
All three inspected records used Werkzeug scrypt hashes. The password-check
script printed True for the known correct demo password and False for an incorrect
password. The local database is ignored by Git and is not part of this evidence
commit.

Token expiry was separately tested with a temporary 60-second lifetime: a fresh
JWT succeeded, and reuse approximately 80 seconds later returned 401 with
`{"code":"UNAUTHORIZED","message":"Token has expired."}`. The configured lifetime
was restored to 3600 seconds afterward.
