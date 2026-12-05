from django.utils import timezone
from django.views.generic import TemplateView

from core.mixins import RolePermissionRequiredMixin
from installments.models import Installment
from vehicles.models import Vehicle


class NotificationsView(RolePermissionRequiredMixin, TemplateView):
    permission_required = "sales.view_sale"
    template_name = "notifications/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = timezone.localdate()

        # Overdue installments
        ctx["overdue_installments"] = (
            Installment.objects.filter(
                status=Installment.Status.OVERDUE
            ).select_related("sale__customer", "sale__vehicle").order_by("due_date")
        )

        # Installments due in next 7 days
        ctx["upcoming_installments"] = (
            Installment.objects.filter(
                status__in=[Installment.Status.PENDING, Installment.Status.PARTIAL],
                due_date__gte=today,
                due_date__lte=today.replace(day=today.day + 7) if today.day <= 24 else today,
            ).select_related("sale__customer", "sale__vehicle").order_by("due_date")[:10]
        )

        # Low inventory — fewer than 3 available vehicles
        available_count = Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE).count()
        ctx["low_inventory"] = available_count < 3
        ctx["available_count"] = available_count

        # Vehicles in service (may need follow-up)
        ctx["in_service_vehicles"] = Vehicle.objects.filter(
            status=Vehicle.Status.IN_SERVICE
        ).prefetch_related("service_records")[:10]

        ctx["notification_count"] = (
            ctx["overdue_installments"].count() +
            (1 if ctx["low_inventory"] else 0) +
            ctx["in_service_vehicles"].count()
        )
        return ctx
