from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: str = Field(min_length=1, examples=["RTR-101"])
    name: str = Field(min_length=1, examples=["Branch Router"])
    device_type: DeviceType = Field(examples=["router"])
    ip_address: str = Field(examples=["192.168.10.1"])
    status: DeviceStatus = Field(default="online", examples=["online"])

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            IPv4Address(value)
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 address") from exc
        return value


class DeviceResponse(DeviceCreate):
    model_config = ConfigDict(from_attributes=True)


class StatusUpdate(BaseModel):
    status: DeviceStatus = Field(examples=["offline"])


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class DeviceTypeAnalytics(BaseModel):
    device_type: DeviceType
    online_count: int
    offline_count: int


class DeviceAlertAnalytics(BaseModel):
    device_id: str
    device_name: str
    status: DeviceStatus
    alert_count: int


class LatestAlertAnalytics(BaseModel):
    device_id: str
    device_name: str
    message: str
    timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    by_device_type: list[DeviceTypeAnalytics]
    total_alerts: int
    alerts_per_device: list[DeviceAlertAnalytics]
    repeated_alert_devices: list[DeviceAlertAnalytics]
    latest_alerts: list[LatestAlertAnalytics]
