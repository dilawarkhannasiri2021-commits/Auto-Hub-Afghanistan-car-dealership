from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Sum
from django.utils import timezone
from django.views.generic import TemplateView

from core.models import AuditLogEntry
from customers.models import Customer
from sales.models import Sale
from vehicles.models import Vehicle


class DashboardHomeView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()

        context["today"] = today
        context["recent_activity"] = AuditLogEntry.objects.select_related("user")[:8]

        # Vehicle inventory counts
        vehicle_counts = {
            row["status"]: row["count"]
            for row in Vehicle.objects.values("status").annotate(count=Count("id"))
        }
        total_cars = sum(vehicle_counts.values())
        context["stats"] = {
            "total_cars": total_cars,
            "available_cars": vehicle_counts.get(Vehicle.Status.AVAILABLE, 0),
            "reserved_cars": vehicle_counts.get(Vehicle.Status.RESERVED, 0),
            "sold_cars": vehicle_counts.get(Vehicle.Status.SOLD, 0),
            "returned_cars": vehicle_counts.get(Vehicle.Status.RETURNED, 0),
            "in_service_cars": vehicle_counts.get(Vehicle.Status.IN_SERVICE, 0),
        }

        from employees.models import Employee
        from expenses.models import Expense
        from installments.models import Installment
        from suppliers.models import Supplier as SupplierModel

        # People counts
        context["customer_count"] = Customer.objects.count()
        context["supplier_count"] = SupplierModel.objects.count()
        context["employee_count"] = Employee.objects.filter(employment_status="active").count()

        # Sales revenue
        completed = Sale.objects.filter(status=Sale.SaleStatus.COMPLETED)
        context["sales_summary"] = {
            "today_total": completed.filter(sale_date=today).aggregate(t=Sum("total_amount"))["t"] or 0,
            "month_total": completed.filter(
                sale_date__year=today.year, sale_date__month=today.month
            ).aggregate(t=Sum("total_amount"))["t"] or 0,
            "year_total": completed.filter(
                sale_date__year=today.year
            ).aggregate(t=Sum("total_amount"))["t"] or 0,
            "revenue": completed.aggregate(t=Sum("total_amount"))["t"] or 0,
        }
        context["recent_sales"] = (
            completed.select_related("vehicle", "customer")
            .order_by("-sale_date", "-created_at")[:5]
        )
        total_expenses = Expense.objects.aggregate(t=Sum("amount"))["t"] or 0
        context["net_profit"] = context["sales_summary"]["revenue"] - total_expenses

        # Installments
        context["pending_installments"] = (
            Installment.objects.filter(
                status__in=[Installment.Status.PENDING, Installment.Status.PARTIAL, Installment.Status.OVERDUE]
            ).aggregate(t=Sum("amount_due"))["t"] or 0
        )
        context["overdue_installments_count"] = Installment.objects.filter(
            status=Installment.Status.OVERDUE
        ).count()

        # Recent customers
        context["recent_customers"] = Customer.objects.order_by("-created_at")[:5]

        # Chart data - last 6 months of sales and expenses
        import json
        from datetime import date
        from dateutil.relativedelta import relativedelta

        chart_labels, chart_sales_data, chart_purchases_data = [], [], []
        for i in range(5, -1, -1):
            month_start = (today.replace(day=1) - relativedelta(months=i))
            month_label = month_start.strftime("%b %Y")
            month_sales = Sale.objects.filter(
                status=Sale.SaleStatus.COMPLETED,
                sale_date__year=month_start.year,
                sale_date__month=month_start.month,
            ).aggregate(t=Sum("total_amount"))["t"] or 0
            from expenses.models import Expense as ExpModel
            month_exp = ExpModel.objects.filter(
                expense_date__year=month_start.year,
                expense_date__month=month_start.month,
            ).aggregate(t=Sum("amount"))["t"] or 0
            chart_labels.append(month_label)
            chart_sales_data.append(float(month_sales))
            chart_purchases_data.append(float(month_exp))

        context["chart_labels"] = json.dumps(chart_labels)
        context["chart_sales_data"] = json.dumps(chart_sales_data)
        context["chart_purchases_data"] = json.dumps(chart_purchases_data)

        return context
