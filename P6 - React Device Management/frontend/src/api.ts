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
