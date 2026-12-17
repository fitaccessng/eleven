import hashlib
import base64
import binascii
import random
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import quote

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import AuthSession, Organisation, PasswordResetToken, User


class AccountAlreadyExistsError(ValueError):
    pass


class InvalidCrestError(ValueError):
    pass


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def hash_password(password: str, salt: str | None = None) -> str:
        salt = salt or secrets.token_hex(16)
        digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1, dklen=32)
        return f"{salt}${digest.hex()}"

    @classmethod
    def verify_password(cls, password: str, stored: str) -> bool:
        try:
            salt, expected = stored.split("$", 1)
            actual = cls.hash_password(password, salt).split("$", 1)[1]
            return secrets.compare_digest(actual, expected)
        except (ValueError, TypeError):
            return False

    async def register(
        self,
        email: str,
        password: str,
        club_name: str,
        city: str | None = None,
        country: str | None = None,
        crest_style: str = "shield-green",
        crest_data: str | None = None,
        preferred_currency: str = "USD",
    ) -> tuple[User, str]:
        existing = await self.db.scalar(select(User).where(User.email == email.lower()))
        if existing:
            raise AccountAlreadyExistsError("An account already exists for this email")
        if crest_data and not crest_data.startswith(("data:image/png;base64,", "data:image/jpeg;base64,", "data:image/webp;base64,")):
            raise InvalidCrestError("Club crest must be a PNG, JPEG, or WebP image")
        if crest_data:
            encoded = crest_data.partition(",")[2]
            try:
                if len(base64.b64decode(encoded, validate=True)) > 250 * 1024:
                    raise InvalidCrestError("Club crest must be 250 KB or smaller")
            except binascii.Error as exc:
                raise InvalidCrestError("Club crest image data is invalid") from exc
        crest_style = crest_style or "shield-green"
        organisation = Organisation(
            name=club_name,
            reputation=random.choice((20, 25)),
            level=1,
            scout_credits=20,
            cash_balance_usd=500_000_000,
            city=city,
            country=country,
            crest_style=crest_style,
            crest_data=crest_data,
        )
        self.db.add(organisation)
        await self.db.flush()
        user = User(
            subject=email.lower(), email=email.lower(), role="staff",
            organisation_id=organisation.id,
            password_hash=self.hash_password(password),
            preferred_currency=preferred_currency or "USD",
        )
        self.db.add(user)
        await self.db.flush()
        token = await self._create_session(user)
        await self.db.commit()
        return user, token

    async def request_password_reset(self, email: str) -> str | None:
        user = await self.db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            return None

        await self.db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id))
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        self.db.add(PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=30),
        ))
        await self.db.commit()

        if settings.smtp_host and settings.smtp_from_email:
            reset_url = (
                f"{settings.frontend_base_url.rstrip('/')}/?reset_token={raw_token}"
                f"&email={quote(user.email, safe='')}"
            )
            message = EmailMessage()
            message["Subject"] = "Reset your ELEVENQUEST password"
            message["From"] = settings.smtp_from_email
            message["To"] = user.email
            message.set_content(f"Use this link within 30 minutes to reset your password:\n\n{reset_url}\n")
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                smtp.starttls()
                if settings.smtp_username and settings.smtp_password:
                    smtp.login(settings.smtp_username, settings.smtp_password)
                smtp.send_message(message)
            return None

        if settings.app_environment == "development":
            return raw_token
        raise RuntimeError("Password reset email delivery is not configured")

    async def reset_password(self, email: str, raw_token: str, new_password: str) -> bool:
        user = await self.db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            return False
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        reset = await self.db.scalar(select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
        ))
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if reset is None or reset.expires_at < now:
            return False
        user.password_hash = self.hash_password(new_password)
        reset.used_at = now
        await self.db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        await self.db.commit()
        return True

    async def login(self, email: str, password: str) -> tuple[User, str]:
        user = await self.db.scalar(select(User).where(User.email == email.lower()))
        if not user or not self.verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        token = await self._create_session(user)
        await self.db.commit()
        return user, token

    async def _create_session(self, user: User) -> str:
        token = secrets.token_urlsafe(48)
        self.db.add(AuthSession(
            token=token,
            user_id=user.id,
            expires_at=datetime.utcnow() + timedelta(days=30),
        ))
        return token

    async def identity_for_token(self, token: str) -> dict | None:
        now = datetime.utcnow()
        session = await self.db.scalar(select(AuthSession).where(AuthSession.token == token))
        if not session or session.expires_at < now:
            return None
        user = await self.db.scalar(select(User).where(User.id == session.user_id))
        if not user:
            return None
        return {
            "subject": user.subject,
            "email": user.email,
            "role": user.role,
            "organisation_id": user.organisation_id,
            "preferred_currency": user.preferred_currency,
        }
