"""
Reports app: all reporting views plus PDF/Excel export.
No models needed — all data comes from existing app models.
"""
import io
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Sum, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView

from core.mixins import RolePermissionRequiredMixin
from customers.models import Customer
from employees.models import Employee
from expenses.models import Expense
from installments.models import Installment
from sales.models import Sale
from suppliers.models import Supplier
from vehicles.models import Vehicle


def _date_range_from_request(request):
    """Parse ?from_date=&to_date= from request, defaulting to current month."""
    today = timezone.localdate()
    from_date = request.GET.get("from_date") or date(today.year, today.month, 1).isoformat()
    to_date = request.GET.get("to_date") or today.isoformat()
    try:
        from_date = date.fromisoformat(from_date)
        to_date = date.fromisoformat(to_date)
    except ValueError:
        from_date = date(today.year, today.month, 1)
        to_date = today
    return from_date, to_date


class ReportsIndexView(RolePermissionRequiredMixin, TemplateView):
    permission_required = "sales.view_sale"
    template_name = "reports/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.localdate()
        from_date, to_date = _date_range_from_request(self.request)

        completed = Sale.objects.filter(
            status=Sale.SaleStatus.COMPLETED,
            sale_date__gte=from_date,
            sale_date__lte=to_date,
        )
        expenses_qs = Expense.objects.filter(
            expense_date__gte=from_date,
            expense_date__lte=to_date,
        )

        revenue = completed.aggregate(t=Sum("total_amount"))["t"] or Decimal("0")
        total_expenses = expenses_qs.aggregate(t=Sum("amount"))["t"] or Decimal("0")

        ctx.update({
            "from_date": from_date,
            "to_date": to_date,
            "revenue": revenue,
            "total_expenses": total_expenses,
            "net_profit": revenue - total_expenses,
            "sales_count": completed.count(),
            "avg_sale": revenue / completed.count() if completed.count() else 0,
            "sales": completed.select_related("vehicle", "customer", "salesman").order_by("-sale_date"),
            "expenses_by_category": expenses_qs.values("category").annotate(total=Sum("amount")).order_by("-total"),
            "top_vehicles": (
                Vehicle.objects.filter(status=Vehicle.Status.SOLD)
                .values("brand", "model_name")
                .annotate(count=Count("id"))
                .order_by("-count")[:5]
            ),
        })
        return ctx


class AccountingView(RolePermissionRequiredMixin, TemplateView):
    permission_required = "sales.view_sale"
    template_name = "reports/accounting.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from_date, to_date = _date_range_from_request(self.request)

        completed = Sale.objects.filter(status=Sale.SaleStatus.COMPLETED, sale_date__gte=from_date, sale_date__lte=to_date)
        expenses_qs = Expense.objects.filter(expense_date__gte=from_date, expense_date__lte=to_date)

        revenue = completed.aggregate(t=Sum("total_amount"))["t"] or Decimal("0")
        cogs = sum(s.vehicle.total_cost for s in completed.select_related("vehicle"))
        gross_profit = revenue - cogs
        total_expenses = expenses_qs.aggregate(t=Sum("amount"))["t"] or Decimal("0")
        net_profit = gross_profit - total_expenses

        monthly_qs = (
            completed.extra(select={"month": "strftime('%%Y-%%m', sale_date)"})
            .values("month").annotate(revenue=Sum("total_amount"), count=Count("id"))
            .order_by("month")
        )
        exp_monthly_qs = (
            expenses_qs.extra(select={"month": "strftime('%%Y-%%m', expense_date)"})
            .values("month").annotate(total=Sum("amount"))
            .order_by("month")
        )
        exp_by_month = {row["month"]: float(row["total"]) for row in exp_monthly_qs}
        monthly_labels = [row["month"] for row in monthly_qs]
        monthly_revenue = [float(row["revenue"]) for row in monthly_qs]
        monthly_expenses_data = [exp_by_month.get(m, 0) for m in monthly_labels]

        import json
        ctx.update({
            "from_date": from_date, "to_date": to_date,
            "revenue": revenue, "cogs": cogs,
            "gross_profit": gross_profit,
            "total_expenses": total_expenses,
            "net_profit": net_profit,
            "expenses_by_category": expenses_qs.values("category").annotate(total=Sum("amount")).order_by("-total"),
            "monthly_labels": json.dumps(monthly_labels),
            "monthly_revenue": json.dumps(monthly_revenue),
            "monthly_expenses": json.dumps(monthly_expenses_data),
        })
        return ctx


# ─── PDF EXPORT ────────────────────────────────────────────────────────────────

def _pdf_response(filename):
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def export_sales_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from core.utils import get_company_profile

    from_date, to_date = _date_range_from_request(request)
    sales = Sale.objects.filter(
        status=Sale.SaleStatus.COMPLETED,
        sale_date__gte=from_date, sale_date__lte=to_date,
    ).select_related("vehicle", "customer")

    response = _pdf_response(f"sales_report_{from_date}_{to_date}.pdf")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    company = get_company_profile()
    elements = []

    elements.append(Paragraph(company.name, styles["Title"]))
    elements.append(Paragraph(f"Sales Report: {from_date} to {to_date}", styles["Heading2"]))
    elements.append(Spacer(1, 0.5*cm))

    headers = ["Invoice #", "Date", "Vehicle", "Customer", "Method", "Total (AFN)"]
    data = [headers]
    for s in sales:
        data.append([
            s.invoice_number,
            str(s.sale_date),
            f"{s.vehicle.year} {s.vehicle.brand} {s.vehicle.model_name}",
            s.customer.full_name,
            s.get_payment_method_display(),
            f"{s.total_amount:,.0f}",
        ])
    total = sales.aggregate(t=Sum("total_amount"))["t"] or 0
    data.append(["", "", "", "", "TOTAL", f"{total:,.0f}"])

    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14171c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#c9912f")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f5f3ee")]),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e3ddd1")),
        ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(t)
    doc.build(elements)
    response.write(buf.getvalue())
    return response


def export_sales_excel(request):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    from_date, to_date = _date_range_from_request(request)
    sales = Sale.objects.filter(
        status=Sale.SaleStatus.COMPLETED,
        sale_date__gte=from_date, sale_date__lte=to_date,
    ).select_related("vehicle", "customer")

    wb = Workbook()
    ws = wb.active
    ws.title = "Sales Report"

    header_fill = PatternFill("solid", fgColor="14171C")
    header_font = Font(bold=True, color="C9912F")
    headers = ["Invoice #", "Date", "Vehicle", "Customer", "Payment Method", "Total (AFN)"]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for s in sales:
        ws.append([
            s.invoice_number,
            str(s.sale_date),
            f"{s.vehicle.year} {s.vehicle.brand} {s.vehicle.model_name}",
            s.customer.full_name,
            s.get_payment_method_display(),
            float(s.total_amount),
        ])

    total = sales.aggregate(t=Sum("total_amount"))["t"] or 0
    ws.append(["", "", "", "", "TOTAL", float(total)])
    last = ws.max_row
    ws.cell(last, 5).font = Font(bold=True)
    ws.cell(last, 6).font = Font(bold=True)

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 20

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="sales_report_{from_date}_{to_date}.xlsx"'
    wb.save(response)
    return response


def export_expenses_excel(request):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    from_date, to_date = _date_range_from_request(request)
    expenses = Expense.objects.filter(expense_date__gte=from_date, expense_date__lte=to_date)

    wb = Workbook()
    ws = wb.active
    ws.title = "Expenses"
    headers = ["Date", "Title", "Category", "Paid To", "Method", "Amount (AFN)"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for e in expenses:
        ws.append([str(e.expense_date), e.title, e.get_category_display(), e.paid_to, e.get_payment_method_display(), float(e.amount)])

    total = expenses.aggregate(t=Sum("amount"))["t"] or 0
    ws.append(["", "", "", "", "TOTAL", float(total)])
    ws.cell(ws.max_row, 6).font = Font(bold=True)

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="expenses_{from_date}_{to_date}.xlsx"'
    wb.save(response)
    return response


def export_inventory_excel(request):
    from openpyxl import Workbook
    from openpyxl.styles import Font

    vehicles = Vehicle.objects.select_related("supplier").all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Inventory"
    headers = ["Stock #", "VIN", "Brand", "Model", "Year", "Color", "Status", "Purchase Cost", "Selling Price", "Est. Profit"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for v in vehicles:
        ws.append([
            v.stock_number, v.vin, v.brand, v.model_name, v.year,
            v.color, v.get_status_display(),
            float(v.total_cost), float(v.selling_price), float(v.profit),
        ])

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 16

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="inventory.xlsx"'
    wb.save(response)
    return response


def export_profit_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from core.utils import get_company_profile

    from_date, to_date = _date_range_from_request(request)
    company = get_company_profile()

    completed = Sale.objects.filter(status=Sale.SaleStatus.COMPLETED, sale_date__gte=from_date, sale_date__lte=to_date).select_related("vehicle")
    expenses_qs = Expense.objects.filter(expense_date__gte=from_date, expense_date__lte=to_date)

    revenue = completed.aggregate(t=Sum("total_amount"))["t"] or Decimal("0")
    cogs = sum(s.vehicle.total_cost for s in completed)
    gross_profit = revenue - cogs
    total_expenses = expenses_qs.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    net_profit = gross_profit - total_expenses

    response = _pdf_response(f"profit_report_{from_date}_{to_date}.pdf")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(company.name, styles["Title"]),
        Paragraph(f"Profit & Loss: {from_date} to {to_date}", styles["Heading2"]),
        Spacer(1, 0.5*cm),
    ]

    summary_data = [
        ["Description", "Amount (AFN)"],
        ["Total Revenue", f"{revenue:,.0f}"],
        ["Cost of Goods Sold (vehicle costs)", f"{cogs:,.0f}"],
        ["Gross Profit", f"{gross_profit:,.0f}"],
        ["Operating Expenses", f"{total_expenses:,.0f}"],
        ["NET PROFIT", f"{net_profit:,.0f}"],
    ]
    t = Table(summary_data, colWidths=[10*cm, 5*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14171c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#c9912f")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f0f8f0")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)
    doc.build(elements)
    response.write(buf.getvalue())
    return response
