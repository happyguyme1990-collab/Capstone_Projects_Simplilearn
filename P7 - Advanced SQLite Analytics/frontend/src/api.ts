export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export type DeviceCreate = Omit<Device, 'status'> & { status?: DeviceStatus }
export type DeviceAnalytics = {
  total_devices: number
  online_count: number
  offline_count: number
  by_device_type: { device_type: DeviceType; online_count: number; offline_count: number }[]
  total_alerts: number
  alerts_per_device: { device_id: string; device_name: string; status: DeviceStatus; alert_count: number }[]
  repeated_alert_devices: { device_id: string; device_name: string; status: DeviceStatus; alert_count: number }[]
  latest_alerts: { device_id: string; device_name: string; message: string; timestamp: string }[]
}

async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: unknown } | null
    const detail = body?.detail
    const message = Array.isArray(detail)
      ? detail.map((issue) => typeof issue === 'object' && issue !== null && 'msg' in issue ? String(issue.msg) : 'Invalid input').join('; ')
      : typeof detail === 'string' ? detail : `Request failed (${response.status})`
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export async function fetchDevices(params = new URLSearchParams(), signal?: AbortSignal): Promise<Device[]> {
  const query = params.toString()
  return readResponse<Device[]>(await fetch(`/devices${query ? `?${query}` : ''}`, { signal }))
}

export async function createDevice(device: DeviceCreate): Promise<Device> {
  return readResponse<Device>(await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
  }))
}

export async function fetchDeviceAnalytics(): Promise<DeviceAnalytics> {
  return readResponse<DeviceAnalytics>(await fetch('/analytics/devices'))
}
