# NetPulse Network Monitoring API

NetPulse is a small FastAPI modular monolith for registering routers, switches, and servers, updating their status, and recording an alert when an existing device changes from online to offline. It uses in-memory storage only; data resets when the application restarts. It does not ping devices or provide production monitoring.

## Run

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI.

## Endpoints

- `POST /devices` registers a device (201; duplicate IDs return 409).
- `GET /devices` lists devices.
- `GET /devices/{device_id}` gets one device (404 when missing).
- `PATCH /devices/{device_id}/status` updates status (404 when missing).
- `GET /alerts` lists offline-transition alerts.
- `GET /health` returns `{"status":"ok"}`.

To verify the alert rule, register an online device, patch it to offline twice, and check `/alerts`. Only the first online-to-offline transition records an alert. An initially offline registration does not trigger an alert.

Run the service tests with `python -m pytest -q`.
