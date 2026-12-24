from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from premium.models import Subscription

from .jwt.tokens import RefreshToken
from .models import Token, User
from .utils.auth import authenticate_token


class UserSubscriptionSerializer(serializers.ModelSerializer[Subscription]):
    class Meta:
        model = Subscription
        fields = ['is_expired', 'expiry_date']
        read_only_fields = fields


class UserSerializer(serializers.ModelSerializer[User]):
    subscription = UserSubscriptionSerializer(read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id',
            'telegram_id',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'subscription',
            'accepted_terms',
            'is_staff',
            'joined_date',
        ]
        read_only_fields = fields


class UserLoginSerializer(serializers.Serializer[User]):
    code = serializers.CharField(write_only=True)
    redirect_uri = serializers.URLField(write_only=True)


class UserEmailLoginSerializer(serializers.Serializer[User]):
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class UserEmailRegisterSerializer(serializers.Serializer[User]):
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(
        write_only=True, min_length=8, max_length=128, trim_whitespace=False
    )
    first_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=64
    )

    def validate_email(self, value: str) -> str:
        email: str = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                _('Пользователь с таким email уже существует.')
            )
        return email


class UserTokenRefreshSerializer(serializers.Serializer[User]):
    refresh_token = serializers.CharField(write_only=True)

    def validate_refresh_token(self, raw_refresh_token: str) -> RefreshToken:
        _, refresh_token = authenticate_token(
            raw_refresh_token,
            token_cls=RefreshToken,
            exception_cls=serializers.ValidationError,
        )
        return refresh_token


class TokenSerializer(serializers.ModelSerializer[Token]):
    blacklisted_date = serializers.DateTimeField(
        source='blacklisted.blacklisted_date', read_only=True, allow_null=True
    )

    class Meta:
        model = Token
        fields = ['jti', 'type', 'blacklisted_date', 'expiry_date', 'created_date']
        read_only_fields = fields
