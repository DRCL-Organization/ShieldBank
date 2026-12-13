from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, RefreshTokenSerializer


class LoginView(GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request,
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            raise AuthenticationFailed('Emailul sau parola nu sunt corecte.')

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'email': user.email,
                'full_name': user.get_full_name(),
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            }
        )


class LogoutView(GenericAPIView):
    serializer_class = RefreshTokenSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            RefreshToken(serializer.validated_data['refresh']).blacklist()
        except TokenError as error:
            raise ValidationError(
                {'refresh': ['Tokenul de refresh nu e valid. Autentifică-te din nou.']}
            ) from error

        return Response(status=status.HTTP_205_RESET_CONTENT)
