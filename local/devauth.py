"""Local accounts to replace Cognito while developing. Not for production."""
import base64, hashlib, hmac, json, re, secrets, time, uuid


class AuthError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class DevAuth:
    def __init__(self, conn, lock, secret=None):
        self.c, self.lock, self.secret = conn, lock, secret or secrets.token_bytes(32)
        self.failures = {}
        with lock:
            conn.execute("create table if not exists users(email text primary key, sub text, salt blob, hash blob)")

    @staticmethod
    def _hash(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)

    def register(self, email, password):
        email = (email or "").strip().lower() if isinstance(email, str) else ""
        if not re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,255}", email):
            raise AuthError("Enter a valid email address.")
        if not isinstance(password, str) or not 10 <= len(password) <= 128:
            raise AuthError("Password must be 10 to 128 characters.")
        salt = secrets.token_bytes(16)
        try:
            with self.lock:
                self.c.execute("insert into users values(?,?,?,?)",
                               (email, str(uuid.uuid4()), salt, self._hash(password, salt)))
                self.c.commit()
        except Exception:
            raise AuthError("Could not register with those details.") from None

    def login(self, email, password):
        email = email.strip().lower() if isinstance(email, str) else ""
        recent = [t for t in self.failures.get(email, []) if time.time() - t < 300]
        if len(recent) >= 5:
            raise AuthError("Too many attempts. Wait a few minutes.", 429)
        with self.lock:
            row = self.c.execute("select sub, salt, hash from users where email=?", (email,)).fetchone()
        salt = row[1] if row else b"\0" * 16
        ok = hmac.compare_digest(self._hash(password if isinstance(password, str) else "", salt),
                                 row[2] if row else b"")
        if not (row and ok):
            self.failures[email] = recent + [time.time()]
            raise AuthError("Wrong email or password.", 401)
        return self.token(row[0])

    def token(self, sub, lifetime=8 * 3600):
        body = base64.urlsafe_b64encode(json.dumps({"sub": sub, "exp": time.time() + lifetime}).encode()).decode()
        return f"{body}.{hmac.new(self.secret, body.encode(), 'sha256').hexdigest()}"

    def verify(self, token):
        try:
            body, sig = token.split(".")
            if not hmac.compare_digest(sig, hmac.new(self.secret, body.encode(), "sha256").hexdigest()):
                return None
            data = json.loads(base64.urlsafe_b64decode(body))
            return data["sub"] if data["exp"] > time.time() else None
        except Exception:
            return None
