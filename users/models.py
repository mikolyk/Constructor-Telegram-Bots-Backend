from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext_lazy as _

from django_stubs_ext.db.models import TypedModelMeta

from premium.models import Subscription, SubscriptionInvoice
from telegram_bots.models import TelegramBot

from .enums import TokenType

from typing import TYPE_CHECKING, Any
import hashlib


class UserManager(BaseUserManager['User']):
    def create_user(
        self, email: str | None = None, password: str | None = None, **fields: Any
    ) -> User:
        if email:
            fields['email'] = self.normalize_email(email).lower()
        user = self.model(**fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str | None = None, password: str | None = None, **fields: Any
    ) -> User:
        fields.setdefault('is_staff', True)
        fields.setdefault('is_superuser', True)
        fields.setdefault('first_name', 'Admin')
        return self.create_user(email, password, **fields)


class User(AbstractBaseUser, PermissionsMixin):
    telegram_id = models.PositiveBigIntegerField(
        'Telegram ID', unique=True, null=True, blank=True
    )
    email = models.EmailField(_('Email'), unique=True, null=True, blank=True)
    first_name = models.CharField(_('Имя'), max_length=64)
    last_name = models.CharField(_('Фамилия'), max_length=64, null=True)
    accepted_terms = models.BooleanField(_('Принятие условий сервиса'), default=False)
    terms_accepted_date = models.DateTimeField(
        _('Дата принятия условий сервиса'), null=True, blank=True
    )
    is_staff = models.BooleanField(_('Сотрудник'), default=False)
    joined_date = models.DateTimeField(_('Присоединился'), auto_now_add=True)

    if TYPE_CHECKING:
        tokens: models.Manager[Token]
        subscription_invoices: models.Manager[SubscriptionInvoice]
        subscription: Subscription
        telegram_bots: models.Manager[TelegramBot]

    objects: UserManager = UserManager()

    USERNAME_FIELD = 'telegram_id'

    class Meta(TypedModelMeta):
        db_table = 'user'
        verbose_name = _('Пользователя')
        verbose_name_plural = _('Пользователи')

    def __str__(self) -> str:
        identifier: Any = self.email or self.telegram_id
        return f'{self.full_name} ({identifier})'

    @property
    def full_name(self) -> str:
        return f'{self.first_name} {self.last_name or ""}'.strip()

    @property
    def has_subscription(self) -> bool:
        try:
            return bool(self.subscription and not self.subscription.is_expired)
        except Subscription.DoesNotExist:
            return False

    def get_short_name(self) -> str:
        """Django compatibility stub. DON'T USE DIRECTLY."""
        return self.first_name

    def _get_session_auth_hash(self, secret: Any | None = None) -> str:
        salt: str = 'users.models.User.get_session_auth_hash'
        hash: str = hashlib.sha256(
            f'{self.id}:{self.telegram_id}:{int(self.joined_date.timestamp())}'.encode()
        ).hexdigest()
        return salted_hmac(salt, hash, secret=secret, algorithm='sha256').hexdigest()


class Token(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name='tokens',
        verbose_name=_('Пользователь'),
        blank=True,
        null=True,
    )
    jti = models.CharField('JWT ID', primary_key=True, max_length=32)
    type = models.CharField(_('Тип'), max_length=7, choices=TokenType)
    expiry_date = models.DateTimeField(_('Срок действия'))
    created_date = models.DateTimeField(_('Создан'), auto_now_add=True)

    if TYPE_CHECKING:
        blacklisted: BlacklistedToken

    class Meta(TypedModelMeta):
        db_table = 'user_token'
        verbose_name = _('Токен')
        verbose_name_plural = _('Токены')

    def __str__(self) -> str:
        return self.jti


class BlacklistedToken(models.Model):
    token = models.OneToOneField(
        Token,
        on_delete=models.CASCADE,
        related_name='blacklisted',
        verbose_name=_('Токен'),
    )
    blacklisted_date = models.DateTimeField(_('Внесён'), auto_now_add=True)

    class Meta(TypedModelMeta):
        db_table = 'user_blacklisted_token'
        verbose_name = _('Токен в чёрном списке')
        verbose_name_plural = _('Токены в чёрном списке')

    def __str__(self) -> str:
        return self.token.jti
