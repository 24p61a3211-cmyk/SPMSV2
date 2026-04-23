from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from .models import CustomUser
from .serializers import CustomUserSerializer, UserLoginSerializer
from spms.access import is_staff_role
from spms.permissions import IsStaffUser


class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoints for user management.
    """
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer

    def get_permissions(self):
        if self.action == 'login':
            permission_classes = [AllowAny]
        elif self.action in {'logout', 'me'}:
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [IsStaffUser]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        if is_staff_role(self.request.user):
            return CustomUser.objects.all()
        return CustomUser.objects.filter(pk=self.request.user.pk)
    
    @action(detail=False, methods=['post'])
    def login(self, request):
        """Login endpoint."""
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password']
        )
        
        if user is not None:
            token, _ = Token.objects.get_or_create(user=user)
            django_login(request, user)
            return Response({
                'token': token.key,
                'user': CustomUserSerializer(user).data
            }, status=status.HTTP_200_OK)
        
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        """Logout endpoint."""
        Token.objects.filter(user=request.user).delete()
        django_logout(request)
        return Response({'message': 'Logged out successfully'}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user profile."""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
