from django.core.management.base import BaseCommand

from devices.models import Device

SEED_ROWS = [
    ("RTR-801", "Chennai-Core-Router", Device.DeviceType.ROUTER, "10.80.10.11", Device.Status.ONLINE, "Chennai"),
    ("RTR-802", "Bengaluru-Edge-Router", Device.DeviceType.ROUTER, "10.80.10.12", Device.Status.ONLINE, "Bengaluru"),
    ("RTR-803", "Hyderabad-Branch-Router", Device.DeviceType.ROUTER, "10.80.10.13", Device.Status.ONLINE, "Hyderabad"),
    ("RTR-804", "Coimbatore-Lab-Router", Device.DeviceType.ROUTER, "10.80.10.14", Device.Status.OFFLINE, "Coimbatore"),
    ("RTR-805", "Mumbai-Office-Router", Device.DeviceType.ROUTER, "10.80.10.15", Device.Status.ONLINE, "Mumbai"),
    ("SW-801", "Chennai-Access-Switch", Device.DeviceType.SWITCH, "10.80.20.11", Device.Status.ONLINE, "Chennai"),
    ("SW-802", "Bengaluru-Floor-Switch", Device.DeviceType.SWITCH, "10.80.20.12", Device.Status.ONLINE, "Bengaluru"),
    ("SW-803", "Hyderabad-Core-Switch", Device.DeviceType.SWITCH, "10.80.20.13", Device.Status.OFFLINE, "Hyderabad"),
    ("SW-804", "Coimbatore-Access-Switch", Device.DeviceType.SWITCH, "10.80.20.14", Device.Status.ONLINE, "Coimbatore"),
    ("SW-805", "Mumbai-Distribution-Switch", Device.DeviceType.SWITCH, "10.80.20.15", Device.Status.ONLINE, "Mumbai"),
    ("SRV-801", "Chennai-App-Server", Device.DeviceType.SERVER, "10.80.30.11", Device.Status.ONLINE, "Chennai"),
    ("SRV-802", "Bengaluru-Database-Server", Device.DeviceType.SERVER, "10.80.30.12", Device.Status.OFFLINE, "Bengaluru"),
    ("SRV-803", "Hyderabad-File-Server", Device.DeviceType.SERVER, "10.80.30.13", Device.Status.ONLINE, "Hyderabad"),
    ("SRV-804", "Coimbatore-Backup-Server", Device.DeviceType.SERVER, "10.80.30.14", Device.Status.OFFLINE, "Coimbatore"),
    ("SRV-805", "Mumbai-Monitoring-Server", Device.DeviceType.SERVER, "10.80.30.15", Device.Status.ONLINE, "Mumbai"),
]


class Command(BaseCommand):
    help = "Create the 15 NetPulse practice devices without overwriting learner records."

    def handle(self, *args, **options):
        created = existing = 0
        for device_id, name, device_type, ip, status, location in SEED_ROWS:
            _, was_created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={"device_name": name, "device_type": device_type, "ip_address": ip,
                          "status": status, "location": location},
            )
            created += int(was_created)
            existing += int(not was_created)
        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: created={created}, already_existing={existing}, current_total={Device.objects.count()}"
        ))
