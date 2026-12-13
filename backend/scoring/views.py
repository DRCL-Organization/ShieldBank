from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from scoring.features import extract_user_features
from scoring.training import predict_credit_score


class CreditScoreView(APIView):
    @extend_schema(responses={200: dict})
    def get(self, request):
        features = extract_user_features(request.user)
        try:
            result = predict_credit_score(features)
        except FileNotFoundError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(result, status=status.HTTP_200_OK)
