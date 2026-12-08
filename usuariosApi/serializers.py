from collections.abc import Mapping

from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers


User = get_user_model()


def _validate_password(password, usuario):
    try:
        password_validation.validate_password(password, user=usuario)
    except DjangoValidationError as error:
        raise serializers.ValidationError({'password': error.messages}) from error


class RejectUnknownFieldsMixin:
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields)
            if unknown_fields:
                raise serializers.ValidationError({
                    field: ['Campo no permitido.']
                    for field in sorted(unknown_fields)
                })
        return super().to_internal_value(data)


class UsuarioOutputSerializer(serializers.ModelSerializer):
    groups = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_active', 'groups']

    def get_groups(self, usuario) -> list[str]:
        return [group.name for group in usuario.groups.all()]


class GrupoOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ['id', 'name']


class UsuarioCreateSerializer(RejectUnknownFieldsMixin, serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    group_id = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        write_only=True,
    )
    email = serializers.EmailField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False, default=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'is_active', 'password', 'group_id']

    def validate(self, attrs):
        usuario = User(
            username=attrs['username'],
            email=attrs.get('email', ''),
        )
        _validate_password(attrs['password'], usuario)
        return attrs

    def create(self, validated_data):
        grupo = validated_data.pop('group_id')
        password = validated_data.pop('password')
        usuario = User.objects.create_user(password=password, **validated_data)
        usuario.groups.set([grupo])
        return usuario


class UsuarioUpdateSerializer(RejectUnknownFieldsMixin, serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=False,
        trim_whitespace=False,
    )
    group_id = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        write_only=True,
        required=False,
    )
    email = serializers.EmailField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'is_active', 'password', 'group_id']
        extra_kwargs = {'username': {'required': False}}

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                'Debe enviar al menos un campo para actualizar.'
            )
        if 'password' in attrs:
            usuario = User(
                username=attrs.get('username', self.instance.username),
                email=attrs.get('email', self.instance.email),
            )
            _validate_password(attrs['password'], usuario)
        return attrs

    def update(self, instance, validated_data):
        grupo = validated_data.pop('group_id', None)
        password = validated_data.pop('password', None)

        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password is not None:
            instance.set_password(password)

        update_fields = list(validated_data)
        if password is not None:
            update_fields.append('password')
        if update_fields:
            instance.save(update_fields=update_fields)
        if grupo is not None:
            instance.groups.set([grupo])
        return instance
