from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceModelAdminTests(TestCase):
    def test_defaults_and_string_representation(self):
        device = Device.objects.create(
            device_id="RTR-T1", device_name="Test Router", device_type=Device.DeviceType.ROUTER,
            ip_address="192.0.2.1", location="Chennai",
        )
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertEqual(str(device), "RTR-T1 - Test Router")
        self.assertTrue(device.created_at)

    def test_device_id_is_unique(self):
        Device.objects.create(device_id="DUP-1", device_name="First", device_type="Router",
                              ip_address="192.0.2.2", location="Chennai")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(device_id="DUP-1", device_name="Second", device_type="Switch",
                                  ip_address="192.0.2.3", location="Mumbai")

    def test_device_registered_with_admin(self):
        self.assertIn(Device, admin.site._registry)
        self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)
        self.assertEqual(DeviceAdmin.list_display, ("device_id", "device_name", "device_type", "ip_address", "status", "location"))


class DashboardInventoryTests(TestCase):
    def setUp(self):
        Device.objects.create(device_id="RTR-A", device_name="Chennai Core", device_type="Router",
                              ip_address="10.1.0.1", status="Online", location="Chennai")
        Device.objects.create(device_id="SW-B", device_name="Office Access", device_type="Switch",
                              ip_address="10.1.0.2", status="Offline", location="Bengaluru")
        Device.objects.create(device_id="SRV-C", device_name="DB Server", device_type="Server",
                              ip_address="10.1.0.3", status="Online", location="Chennai")

    def test_dashboard_uses_orm_counts(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.context["total"], response.context["online"],
                          response.context["offline"], response.context["locations"]), (3, 2, 1, 2))

    def test_inventory_page_and_add_admin_link(self):
        response = self.client.get(reverse("device_list"))
        self.assertContains(response, "RTR-A")
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_search_matches_name_id_ip_and_location(self):
        for term, expected in [("Office", "SW-B"), ("RTR-A", "Chennai Core"),
                              ("10.1.0.3", "DB Server"), ("Bengaluru", "SW-B")]:
            response = self.client.get(reverse("device_list"), {"search": term})
            self.assertContains(response, expected)
            self.assertEqual(len(response.context["devices"]), 1)

    def test_filters_can_be_combined(self):
        response = self.client.get(reverse("device_list"), {"device_type": "Router", "status": "Online"})
        self.assertEqual([d.device_id for d in response.context["devices"]], ["RTR-A"])
        empty = self.client.get(reverse("device_list"), {"search": "NoSuchDevice"})
        self.assertContains(empty, "No devices match")


class SeedCommandTests(TestCase):
    def test_seed_is_idempotent_and_preserves_existing_learner_record(self):
        Device.objects.create(device_id="LEARNER-1", device_name="Learner Router", device_type="Router",
                              ip_address="192.0.2.88", status="Offline", location="Pune")
        call_command("seed_devices", stdout=None)
        learner = Device.objects.get(device_id="LEARNER-1")
        self.assertEqual(learner.device_name, "Learner Router")
        self.assertEqual(Device.objects.count(), 16)
        call_command("seed_devices", stdout=None)
        self.assertEqual(Device.objects.count(), 16)

    def test_seed_counts_and_dashboard_filters(self):
        call_command("seed_devices", stdout=None)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status="Online").count(), 11)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
        self.assertEqual(Device.objects.values_list("location", flat=True).distinct().count(), 5)
        self.assertEqual(Device.objects.filter(device_type="Router").count(), 5)
