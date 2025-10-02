from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib import messages
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .serializers import RegisterSerializer
from .permissions import IsAdmin, IsNormalUser
from .models import User, Group, GroupSalesRecord
from .utils import import_sales_csv

User = get_user_model()

# ---------------- UI VIEWS ---------------- #

def register_page(request):
    msg = ""
    username = ""
    email = ""
    role = "user"
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role", "user")
        if User.objects.filter(username=username).exists():
            msg = "Username already taken"
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
            )
            user.save()
            return redirect("login_page")
    return render(request, "accounts/register.html", {
        "msg": msg,
        "username": username,
        "email": email,
        "role": role
    })


def login_page(request):
    msg = ""
    username = ""
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if user.is_superuser or user.role == "admin":
                return redirect("admin_dashboard_page")
            else:
                return redirect("user_dashboard_page")
        else:
            msg = "Invalid username or password"
    return render(request, "accounts/login.html", {"msg": msg, "username": username})


@login_required
def logout_view(request):
    logout(request)
    return redirect("login_page")


@login_required
def admin_dashboard_page(request):
    if not (request.user.is_superuser or getattr(request.user, 'role', None) == "admin"):
        messages.error(request, "You are not authorized to view this page.")
        return redirect("login_page")

    if request.method == "POST":
        user_id = request.POST.get("user_id")
        user = get_object_or_404(User, id=user_id)
        if "delete" in request.POST:
            if user != request.user:
                user.delete()
                messages.success(request, f"User '{user.username}' deleted successfully.")
            else:
                messages.error(request, "You cannot delete your own account.")
            return redirect("admin_dashboard_page")
        if "role" in request.POST:
            new_role = request.POST.get("role")
            if new_role in ["user", "admin"]:
                if user != request.user:
                    user.role = new_role
                    user.save()
                    messages.success(request, f"Role for '{user.username}' updated to '{new_role}'.")
                else:
                    messages.error(request, "You cannot change your own role.")
            else:
                messages.error(request, "Invalid role selected.")
            return redirect("admin_dashboard_page")

    users = User.objects.all()
    current_page = request.resolver_match.url_name
    group_pages = ["create_group_page", "existing_groups_page", "group_management_page"]
    context = {
        "users": users,
        "current_page": current_page,
        "group_pages": group_pages
    }
    return render(request, "accounts/admin_dashboard.html", context)


@login_required
def user_dashboard_page(request):
    if request.user.role != "user":
        return redirect("admin_dashboard_page")

    sales = GroupSalesRecord.objects.filter(user=request.user).order_by('-date_time')
    total_sales = sales.aggregate(total=Sum('sale'))['total'] or 0

    context = {
        "sales": sales,
        "total_sales": total_sales,
        "msg": f"Welcome {request.user.username}, here are your sales records."
    }
    return render(request, "accounts/user_dashboard.html", context)


@login_required
def group_management_page(request):
    if request.user.role != "admin":
        return redirect("user_dashboard_page")

    users = User.objects.filter(role="user")
    groups = Group.objects.all()

    if request.method == "POST":
        group_name = request.POST.get("group_name")
        user_ids = request.POST.getlist("users")
        group, created = Group.objects.get_or_create(name=group_name)
        group.members.set(user_ids)
        group.save()
        return redirect("group_management_page")

    return render(request, "accounts/group_management.html", {"users": users, "groups": groups})


@login_required
def create_group_page(request):
    all_users = User.objects.all()
    if request.method == "POST":
        name = request.POST.get("name")
        user_ids = request.POST.getlist("users")
        if name:
            group, created = Group.objects.get_or_create(name=name)
            group.members.set(user_ids)
            group.save()
            return redirect('existing_groups_page')
    return render(request, "groups/create_group.html", {"all_users": all_users})


@login_required
def existing_groups_page(request):
    if not (request.user.is_superuser or getattr(request.user, 'role', None) == "admin"):
        messages.error(request, "You are not authorized to view this page.")
        return redirect("login_page")

    groups = Group.objects.prefetch_related('members').all()
    users = User.objects.filter(role="user")

    if request.method == "POST":
        group_id = request.POST.get("group_id")
        action = request.POST.get("action")
        group = get_object_or_404(Group, id=group_id)

        if action == "rename":
            new_name = request.POST.get("name")
            if new_name:
                group.name = new_name
                group.save()
                messages.success(request, f"Group renamed to '{new_name}'")
        elif action == "delete":
            group.delete()
            messages.success(request, f"Group '{group.name}' deleted successfully.")
        elif action == "add_member":
            user_id = request.POST.get("user_ids")
            if user_id:
                user = get_object_or_404(User, id=user_id)
                group.members.add(user)
                messages.success(request, f"User '{user.username}' added to group.")
        elif action == "remove_member":
            user_id = request.POST.get("user_id")
            if user_id:
                user = get_object_or_404(User, id=user_id)
                group.members.remove(user)
                messages.success(request, f"User '{user.username}' removed from group.")
        elif action == "upload_csv" and 'excel_file' in request.FILES:
            file = request.FILES['excel_file']
            try:
                import_sales_csv(file, group)
                messages.success(request, f"CSV uploaded successfully for group '{group.name}'.")
            except Exception as e:
                messages.error(request, f"Error uploading CSV: {str(e)}")
        return redirect("existing_groups_page")

    return render(request, "groups/existing_groups.html", {
        "groups": groups,
        "users": users,
        "current_page": "existing_groups_page"
    })


@login_required
def group_detail(request, group_id):
    group = get_object_or_404(Group, id=group_id)

    if request.method == "POST" and 'excel_file' in request.FILES:
        file = request.FILES['excel_file']
        try:
            import_sales_csv(file, group)
            messages.success(request, "Sales data uploaded successfully.")
        except Exception as e:
            messages.error(request, f"Error uploading file: {str(e)}")
        return redirect('group_detail', group_id=group.id)

    sales = GroupSalesRecord.objects.filter(group=group)
    branch = request.GET.get('branch')
    verifier = request.GET.get('verifier')
    client = request.GET.get('client')
    if branch:
        sales = sales.filter(call_center=branch)
    if verifier:
        sales = sales.filter(verifier=verifier)
    if client:
        sales = sales.filter(user__username=client)

    top_seller = sales.order_by('-sale').first()

    def get_top_field(field_name):
        agg = sales.values(field_name).annotate(total_sale=Sum('sale')).order_by('-total_sale').first()
        if agg and agg[field_name]:
            return (agg[field_name], agg['total_sale'])
        return None

    branches = GroupSalesRecord.objects.filter(group=group).values_list('call_center', flat=True).distinct()
    verifiers = GroupSalesRecord.objects.filter(group=group).values_list('verifier', flat=True).distinct()
    clients = GroupSalesRecord.objects.filter(group=group).values_list('user__username', flat=True).distinct()

    context = {
        "group": group,
        "sales": sales,
        "top_seller": top_seller,
        "most_call_center": get_top_field('call_center'),
        "most_disposition": get_top_field('disposition'),
        "most_verifier": get_top_field('verifier'),
        "most_compliance_manager": get_top_field('compliance_manager'),
        "branches": branches,
        "verifiers": verifiers,
        "clients": clients,
        "current_page": "group_detail",
        "group_pages": ["create_group_page", "existing_groups_page", "group_management_page"]
    }
    return render(request, "accounts/group_detail.html", context)


@login_required
def upload_csv_page(request):
    if request.method == "POST" and 'excel_file' in request.FILES:
        file = request.FILES['excel_file']
        try:
            import_sales_csv(file)
            messages.success(request, "CSV uploaded successfully.")
        except Exception as e:
            messages.error(request, f"Error uploading file: {str(e)}")
        return redirect('upload_csv_page')

    return render(request, "accounts/upload_csv.html")


# ---------------- API VIEWS ---------------- #

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            self.perform_create(serializer)
            return Response({"message": "User registered successfully"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CommonDashboard(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"msg": f"Hello {request.user.username}, role={request.user.role}", "role": request.user.role})


class AdminDashboard(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        users = User.objects.all().values("id", "username", "email", "role", "date_joined")
        return Response({"msg": f"Welcome Admin {request.user.username} to Sales Tracking Dashboard", "users": list(users)})


class UserDashboard(APIView):
    permission_classes = [IsNormalUser]

    def get(self, request):
        return Response({"msg": f"Welcome User {request.user.username} to Sales Tracking Dashboard"})


class UpdateUserRole(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, user_id):
        new_role = request.data.get("role")
        if new_role not in ["admin", "user"]:
            return Response({"error": "Invalid role"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(id=user_id)
            if user == request.user:
                return Response({"error": "You cannot change your own role"}, status=status.HTTP_400_BAD_REQUEST)
            user.role = new_role
            user.save()
            return Response({"message": f"User {user.username} role updated to {new_role}"}, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)


@login_required
def upload_csv_page(request):
    if request.method == "POST" and 'excel_file' in request.FILES:
        file = request.FILES['excel_file']
        try:
            import_sales_csv(file)  # call your CSV import function
            messages.success(request, "CSV uploaded successfully!")
        except Exception as e:
            messages.error(request, f"Error uploading CSV: {str(e)}")
        return redirect('upload_csv_page')

    return render(request, "accounts/upload_csv.html")



@login_required
def uploaded_sales_detail(request):
    """
    Display all uploaded sales and highlight top verifier / BPO.
    """
    # Get all sales uploaded in the current session or last N records
    sales = GroupSalesRecord.objects.order_by("-uploaded_at")[:100]  # limit last 100 for display

    # Aggregate total sales by verifier
    top_verifier = sales.values("verifier").annotate(total_sale=Sum("sale")).order_by("-total_sale").first()

    # Aggregate total sales by call center (BPO)
    top_bpo = sales.values("call_center").annotate(total_sale=Sum("sale")).order_by("-total_sale").first()

    context = {
        "sales": sales,
        "top_verifier": top_verifier,
        "top_bpo": top_bpo,
    }
    return render(request, "accounts/uploaded_sales_detail.html", context)