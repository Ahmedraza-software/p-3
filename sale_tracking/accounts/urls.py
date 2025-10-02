from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views
path("upload/", views.upload_csv_page, name="upload_csv_page"),

# -------- UI ROUTES --------
urlpatterns = [
    # Auth
    path("register/", views.register_page, name="register_page"),
    path("login/", views.login_page, name="login_page"),
    path("logout/", views.logout_view, name="logout_page"),
    path("uploaded-sales/", views.uploaded_sales_detail, name="uploaded_sales_detail"),

    # Dashboards
    path("dashboard/admin/", views.admin_dashboard_page, name="admin_dashboard_page"),
    path("dashboard/user/", views.user_dashboard_page, name="user_dashboard_page"),

    # CSV Upload
    path("upload-csv/", views.upload_csv_page, name="upload_csv_page"),

    # Group management
    path("groups/manage/", views.group_management_page, name="group_management_page"),
    path("groups/create/", views.create_group_page, name="create_group_page"),
    path("groups/existing/", views.existing_groups_page, name="existing_groups_page"),
    path("groups/<int:group_id>/", views.group_detail, name="group_detail"),
]

# -------- API ROUTES --------
api_urlpatterns = [
    path("register/", views.RegisterView.as_view(   ), name="api_register"),
    path("login/", TokenObtainPairView.as_view(), name="api_login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="api_token_refresh"),

    # Dashboards
    path("dashboard/common/", views.CommonDashboard.as_view(), name="api_common_dashboard"),
    path("dashboard/admin/", views.AdminDashboard.as_view(), name="api_admin_dashboard"),
    path("dashboard/user/", views.UserDashboard.as_view(), name="api_user_dashboard"),

    # Update user role
    path("users/<int:user_id>/update-role/", views.UpdateUserRole.as_view(), name="api_update_user_role"),
]
