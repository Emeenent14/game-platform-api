from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

Player = get_user_model()


class PlayerRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = Player
        fields = [
            'id', 'username', 'email', 'display_name',
            'password', 'password_confirm', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        # Use create_user to properly hash the password
        player = Player.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            display_name=validated_data['display_name'],
        )
        return player


class PlayerProfileSerializer(serializers.ModelSerializer):
    wallet_balance = serializers.SerializerMethodField()

    class Meta:
        model = Player
        fields = [
            'id', 'username', 'display_name', 'email',
            'avatar_url', 'is_verified', 'wallet_balance',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_verified', 'created_at', 'updated_at']

    def get_wallet_balance(self, obj):
        """
        Note: This causes an extra query per player if not prefetched.
        In a list view, use select_related('wallet') to avoid N+1.
        """
        try:
            return str(obj.wallet.balance)
        except Player.wallet.RelatedObjectDoesNotExist:
            return None
