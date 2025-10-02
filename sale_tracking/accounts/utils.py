import pandas as pd
from django.utils.dateparse import parse_datetime
from .models import GroupSalesRecord, User, Group

def import_sales_csv(file, group: Group = None):
    """
    Import sales data from CSV/XLS/XLSX into GroupSalesRecord.
    Group is optional.
    Returns list of created sales records for display.
    """
    # Read the file
    try:
        if file.name.endswith(".csv"):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
    except Exception as e:
        raise ValueError(f"Failed to read file: {e}")

    required_columns = ["Date Time", "Phone", "Call Center", "Disposition", "Verifier", "Compliance Manager", ]

    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Missing required column: '{col}' in uploaded file")

    sales_created = []

    for _, row in df.iterrows():
        if row.isnull().all():
            continue

        # User (optional)
        username = row.get("Username") if "Username" in row else None
        user = None
        if username:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                user = None

        # Date/time
        dt_str = str(row.get("Date Time")) if row.get("Date Time") else None
        dt = parse_datetime(dt_str) if dt_str else None

        # Sale
        try:
            sale_amount = float(row.get("Sale", 0))
        except (TypeError, ValueError):
            sale_amount = 0

        record = GroupSalesRecord.objects.create(
            group=group,
            user=user,
            phone=row.get("Phone", ""),
            email=row.get("Email", ""),
            call_center=row.get("Call Center", ""),
            disposition=row.get("Disposition", ""),
            verifier=row.get("Verifier", ""),
            compliance_manager=row.get("Compliance Manager", ""),
            date_time=dt,
            sale=sale_amount
        )

        sales_created.append(record)

    return sales_created
