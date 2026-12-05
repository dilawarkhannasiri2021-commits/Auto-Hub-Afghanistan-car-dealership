"""
Employees app: manages dealership staff profiles. Note the distinction
from accounts.User: every employee SHOULD have an associated User account
for system login, but the Employee record holds the HR data (department,
salary, hire date, attendance) that doesn't belong on the auth user model.
The FK employee.user links them; null=True allows creating the employee
record before (or without) a system login account.
"""
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class Department(models.Model):
    name = models.CharField(_("department"), max_length=80, unique=True)

    class Meta:
        verbose_name = _("department")
        verbose_name_plural = _("departments")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Employee(BaseModel):
    class EmploymentStatus(models.TextChoices):
        ACTIVE = "active", _("Active")
        ON_LEAVE = "on_leave", _("On Leave")
        TERMINATED = "terminated", _("Terminated")

    user = models.OneToOneField(
        "accounts.User", verbose_name=_("system user"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="employee_profile",
    )
    photo = models.ImageField(_("photo"), upload_to="employees/", null=True, blank=True)
    full_name = models.CharField(_("full name"), max_length=150, db_index=True)
    father_name = models.CharField(_("father's name"), max_length=150, blank=True)
    national_id = models.CharField(_("national ID / Tazkira"), max_length=50, blank=True)
    phone = models.CharField(_("phone"), max_length=30)
    email = models.EmailField(_("email"), blank=True)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL, related_name="employees")
    position = models.CharField(_("position"), max_length=100, blank=True)
    hire_date = models.DateField(_("hire date"), null=True, blank=True)
    salary = models.DecimalField(_("monthly salary (AFN)"), max_digits=10, decimal_places=2, default=0)
    employment_status = models.CharField(_("status"), max_length=20, choices=EmploymentStatus.choices, default=EmploymentStatus.ACTIVE)
    address = models.CharField(_("address"), max_length=255, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        verbose_name = _("employee")
        verbose_name_plural = _("employees")
        ordering = ["full_name"]
        indexes = [models.Index(fields=["employment_status"])]

    def __str__(self):
        return f"{self.full_name} · {self.position or self.department}"

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("employees:detail", args=[self.pk])


class AttendanceRecord(models.Model):
    class AttendanceStatus(models.TextChoices):
        PRESENT = "present", _("Present")
        ABSENT = "absent", _("Absent")
        LATE = "late", _("Late")
        HALF_DAY = "half_day", _("Half Day")
        ON_LEAVE = "on_leave", _("On Leave")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(_("date"), db_index=True)
    status = models.CharField(_("status"), max_length=10, choices=AttendanceStatus.choices)
    notes = models.CharField(_("notes"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("attendance record")
        unique_together = [["employee", "date"]]
        ordering = ["-date"]

    def __str__(self):
        return f"{self.employee.full_name} · {self.date} · {self.get_status_display()}"
