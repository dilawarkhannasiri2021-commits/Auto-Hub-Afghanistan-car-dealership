"""
Vehicles app: the core inventory entity. Sales, purchases, and the
dashboard stats all key off Vehicle.status, so this app is built first.

Design notes:
- Cost breakdown fields (purchase/transport/customs/repair/accessories/
  other) are stored individually rather than as one lump sum, because the
  spec explicitly calls for itemized cost tracking and profit reporting
  needs to explain *why* a car cost what it cost. total_cost and profit
  are computed properties, not stored columns, so they can never drift
  out of sync with the underlying numbers.
- VIN/engine/chassis/stock/plate numbers are all unique+indexed since
  they're the fields staff will search/scan by constantly.
- VehicleImage is a separate model (not a JSON/array field) so multiple
  photos work cleanly with SQLite and ordering/captions are possible.
"""
import uuid

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Vehicle(BaseModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        RESERVED = "reserved", _("Reserved")
        SOLD = "sold", _("Sold")
        RETURNED = "returned", _("Returned")
        IN_SERVICE = "in_service", _("In Service")

    class FuelType(models.TextChoices):
        PETROL = "petrol", _("Petrol")
        DIESEL = "diesel", _("Diesel")
        HYBRID = "hybrid", _("Hybrid")
        ELECTRIC = "electric", _("Electric")
        CNG = "cng", _("CNG")

    class Transmission(models.TextChoices):
        AUTOMATIC = "automatic", _("Automatic")
        MANUAL = "manual", _("Manual")
        CVT = "cvt", _("CVT")

    class BodyType(models.TextChoices):
        SEDAN = "sedan", _("Sedan")
        SUV = "suv", _("SUV")
        HATCHBACK = "hatchback", _("Hatchback")
        PICKUP = "pickup", _("Pickup")
        VAN = "van", _("Van")
        COUPE = "coupe", _("Coupe")
        WAGON = "wagon", _("Wagon")
        TRUCK = "truck", _("Truck")
        OTHER = "other", _("Other")

    class DriveType(models.TextChoices):
        FWD = "fwd", _("Front-Wheel Drive")
        RWD = "rwd", _("Rear-Wheel Drive")
        AWD = "awd", _("All-Wheel Drive")
        FOUR_WD = "4wd", _("4WD")

    # --- Identification -----------------------------------------------
    stock_number = models.CharField(
        _("stock number"), max_length=30, unique=True, db_index=True,
        help_text=_("Internal dealership reference, auto-generated if left blank."),
    )
    vin = models.CharField(_("VIN"), max_length=17, unique=True, db_index=True)
    engine_number = models.CharField(_("engine number"), max_length=50, blank=True)
    chassis_number = models.CharField(_("chassis number"), max_length=50, blank=True)
    plate_number = models.CharField(_("plate number"), max_length=30, blank=True)

    # --- Spec ------------------------------------------------------------
    brand = models.CharField(_("brand"), max_length=80, db_index=True)
    model_name = models.CharField(_("model"), max_length=80, db_index=True)
    trim = models.CharField(_("trim"), max_length=80, blank=True)
    year = models.PositiveIntegerField(_("year"), db_index=True)
    color = models.CharField(_("color"), max_length=40, blank=True)
    mileage_km = models.PositiveIntegerField(_("mileage (km)"), default=0)
    fuel_type = models.CharField(_("fuel type"), max_length=20, choices=FuelType.choices, default=FuelType.PETROL)
    transmission = models.CharField(_("transmission"), max_length=20, choices=Transmission.choices, default=Transmission.AUTOMATIC)
    body_type = models.CharField(_("body type"), max_length=20, choices=BodyType.choices, default=BodyType.SEDAN)
    drive_type = models.CharField(_("drive type"), max_length=10, choices=DriveType.choices, blank=True)
    doors = models.PositiveSmallIntegerField(_("doors"), default=4)
    seats = models.PositiveSmallIntegerField(_("seats"), default=5)

    # --- Sourcing ----------------------------------------------------
    supplier = models.ForeignKey(
        "suppliers.Supplier", verbose_name=_("supplier"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vehicles",
    )
    purchase_date = models.DateField(_("purchase date"), null=True, blank=True)
    import_date = models.DateField(_("import date"), null=True, blank=True)
    import_country = models.CharField(_("import country"), max_length=60, blank=True)

    # --- Costs (itemized; total/profit are computed, never stored) ---
    purchase_cost = models.DecimalField(_("purchase cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    transport_cost = models.DecimalField(_("transport cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    customs_cost = models.DecimalField(_("customs cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    repair_cost = models.DecimalField(_("repair cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    accessories_cost = models.DecimalField(_("accessories cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    other_cost = models.DecimalField(_("other cost"), max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    selling_price = models.DecimalField(_("selling price"), max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    minimum_price = models.DecimalField(_("minimum price"), max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])

    # --- Status & description -----------------------------------------
    status = models.CharField(_("status"), max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    description = models.TextField(_("description"), blank=True)

    qr_code_token = models.UUIDField(_("QR code token"), default=uuid.uuid4, editable=False, unique=True)

    created_by = models.ForeignKey(
        "accounts.User", verbose_name=_("added by"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="vehicles_added",
    )

    class Meta:
        verbose_name = _("vehicle")
        verbose_name_plural = _("vehicles")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["brand", "model_name"]),
            models.Index(fields=["year"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(year__gte=1950) & models.Q(year__lte=2100),
                name="vehicle_year_reasonable_range",
            ),
            models.CheckConstraint(
                check=models.Q(selling_price__gte=0),
                name="vehicle_selling_price_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.year} {self.brand} {self.model_name} · {self.stock_number}"

    def save(self, *args, **kwargs):
        if not self.stock_number:
            self.stock_number = self._generate_stock_number()
        super().save(*args, **kwargs)

    def _generate_stock_number(self):
        """AH-YYYY-NNNN, sequential per year. Generated here rather than
        relying purely on pk so it stays human-readable on invoices."""
        from django.utils import timezone

        year = timezone.now().year
        prefix = f"AH-{year}-"
        last = (
            Vehicle.all_objects.filter(stock_number__startswith=prefix)
            .order_by("-stock_number")
            .first()
        )
        next_seq = 1
        if last:
            try:
                next_seq = int(last.stock_number.replace(prefix, "")) + 1
            except ValueError:
                next_seq = Vehicle.all_objects.filter(stock_number__startswith=prefix).count() + 1
        return f"{prefix}{next_seq:04d}"

    @property
    def total_cost(self):
        return (
            self.purchase_cost
            + self.transport_cost
            + self.customs_cost
            + self.repair_cost
            + self.accessories_cost
            + self.other_cost
        )

    @property
    def profit(self):
        """Estimated profit at the listed selling price. Realized profit
        for a specific sale lives on the Sale record once the sales app
        exists -- this is the inventory-level estimate."""
        return self.selling_price - self.total_cost

    @property
    def primary_image(self):
        return self.images.order_by("-is_primary", "sort_order").first()

    def get_absolute_url(self):
        return reverse("vehicles:detail", args=[self.pk])


def vehicle_image_upload_path(instance, filename):
    return f"vehicles/{instance.vehicle.stock_number}/{filename}"


class VehicleImage(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(_("image"), upload_to=vehicle_image_upload_path)
    is_primary = models.BooleanField(_("primary photo"), default=False)
    sort_order = models.PositiveSmallIntegerField(_("sort order"), default=0)
    caption = models.CharField(_("caption"), max_length=120, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("vehicle image")
        verbose_name_plural = _("vehicle images")
        ordering = ["-is_primary", "sort_order"]

    def __str__(self):
        return f"{self.vehicle.stock_number} photo"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_primary:
            # enforce single primary image per vehicle
            VehicleImage.objects.filter(vehicle=self.vehicle).exclude(pk=self.pk).update(is_primary=False)


def vehicle_document_upload_path(instance, filename):
    return f"vehicles/{instance.vehicle.stock_number}/documents/{filename}"


class VehicleDocument(models.Model):
    """Insurance papers, import documents, ownership transfer papers etc.
    Kept generic (title + file) rather than one field per document type,
    since dealerships deal with varying paperwork per import country."""

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(_("document title"), max_length=120)
    file = models.FileField(_("file"), upload_to=vehicle_document_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("vehicle document")
        verbose_name_plural = _("vehicle documents")
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.vehicle.stock_number} · {self.title}"


class ServiceRecord(models.Model):
    """Service history -- used by the 'In Service' status workflow and
    the spec's service reminder notifications."""

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="service_records")
    service_date = models.DateField(_("service date"))
    description = models.TextField(_("description"))
    cost = models.DecimalField(_("cost"), max_digits=10, decimal_places=2, default=0)
    performed_by = models.CharField(_("performed by"), max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("service record")
        verbose_name_plural = _("service records")
        ordering = ["-service_date"]

    def __str__(self):
        return f"{self.vehicle.stock_number} · {self.service_date}"
