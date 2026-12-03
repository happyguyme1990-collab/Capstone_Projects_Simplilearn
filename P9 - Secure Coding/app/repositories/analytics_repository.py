from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> dict[str, object]:
        # COUNT and conditional aggregates summarize inventory without loading rows into Python.
        online_or_offline = or_(DeviceRow.status == "online", DeviceRow.status == "offline")
        totals = self.session.execute(select(
            func.count(DeviceRow.device_id),
            func.sum(case((and_(online_or_offline, DeviceRow.status == "online"), 1), else_=0)),
            func.sum(case((and_(online_or_offline, DeviceRow.status == "offline"), 1), else_=0)),
        )).one()

        by_type_rows = self.session.execute(
            select(
                DeviceRow.device_type,
                func.sum(case((DeviceRow.status == "online", 1), else_=0)).label("online_count"),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)).label("offline_count"),
            )
            .where(or_(DeviceRow.status == "online", DeviceRow.status == "offline"))
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()

        total_alerts = self.session.scalar(select(func.count(AlertRow.id))) or 0

        # LEFT OUTER JOIN retains devices that have no alerts; GROUP BY and HAVING find repeat offenders.
        alerts_per_device_rows = self.session.execute(
            select(DeviceRow.device_id, DeviceRow.name, DeviceRow.status,
                   func.count(AlertRow.id).label("alert_count"))
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name, DeviceRow.status)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()

        # INNER JOIN returns repeat-alert devices only, then HAVING applies the repeated-alert rule.
        repeated_rows = self.session.execute(
            select(DeviceRow.device_id, DeviceRow.name, DeviceRow.status,
                   func.count(AlertRow.id).label("alert_count"))
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name, DeviceRow.status)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()

        # A correlated scalar subquery selects each device's most recent alert row.
        latest_alert_id = (
            select(AlertRow.id)
            .where(AlertRow.device_id == DeviceRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(1)
            .correlate(DeviceRow)
            .scalar_subquery()
        )
        latest_rows = self.session.execute(
            select(AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(AlertRow.id == latest_alert_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(10)
        ).all()

        def alert_item(row):
            return {"device_id": row.device_id, "device_name": row.name,
                    "status": row.status, "alert_count": int(row.alert_count)}

        return {
            "total_devices": int(totals[0] or 0),
            "online_count": int(totals[1] or 0),
            "offline_count": int(totals[2] or 0),
            "by_device_type": [
                {"device_type": row.device_type, "online_count": int(row.online_count or 0),
                 "offline_count": int(row.offline_count or 0)} for row in by_type_rows
            ],
            "total_alerts": total_alerts,
            "alerts_per_device": [alert_item(row) for row in alerts_per_device_rows],
            "repeated_alert_devices": [alert_item(row) for row in repeated_rows],
            "latest_alerts": [
                {"device_id": row.device_id, "device_name": row.name,
                 "message": row.message, "timestamp": row.timestamp} for row in latest_rows
            ],
        }
