import { FormEvent, useEffect, useState } from 'react'
import { createDevice, Device, DeviceAnalytics, DeviceCreate, DeviceStatus, DeviceType, fetchDeviceAnalytics, fetchDevices, updateDeviceStatus } from './api'
import AnalyticsDashboard from './AnalyticsDashboard'
import { AuthProvider, useAuth } from './AuthContext'
import LoginPage from './LoginPage'

const emptyForm: DeviceCreate = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

export default function App() {
  return <AuthProvider><AuthenticatedApp /></AuthProvider>
}

function AuthenticatedApp() {
  const { profile, ready } = useAuth()
  if (!ready) return <main className="shell"><p role="status">Preparing secure workspace…</p></main>
  if (!profile) return <LoginPage />
  return <DashboardApp />
}

function DashboardApp() {
  const { profile, logout } = useAuth()
  const [inventory, setInventory] = useState<Device[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | DeviceStatus>('all')
  const [typeFilter, setTypeFilter] = useState<'all' | DeviceType>('all')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<DeviceCreate>(emptyForm)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')

  useEffect(() => {
    let active = true
    fetchDevices()
      .then((result) => { if (active) setInventory(result) })
      .catch((reason: unknown) => { if (active) setError(reason instanceof Error ? reason.message : 'Could not load devices') })
    return () => { active = false }
  }, [])

  useEffect(() => {
    let active = true
    fetchDeviceAnalytics()
      .then((result) => { if (active) setAnalytics(result) })
      .catch((reason: unknown) => { if (active) setAnalyticsError(reason instanceof Error ? reason.message : 'Could not load analytics') })
      .finally(() => { if (active) setAnalyticsLoading(false) })
    return () => { active = false }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams()
      if (search.trim()) params.set('search', search.trim())
      if (statusFilter !== 'all') params.set('status', statusFilter)
      if (typeFilter !== 'all') params.set('device_type', typeFilter)
      setLoading(true)
      setError('')
      fetchDevices(params, controller.signal)
        .then(setDevices)
        .catch((reason: unknown) => {
          if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : 'Could not load devices')
        })
        .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    }, search ? 250 : 0)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [search, statusFilter, typeFilter])

  const online = inventory.filter((device) => device.status === 'online').length
  const offline = inventory.filter((device) => device.status === 'offline').length

  function clearFilters() {
    setSearch('')
    setStatusFilter('all')
    setTypeFilter('all')
  }

  async function refreshInventory() {
    const [allDevices, filteredDevices, analyticsData] = await Promise.all([
      fetchDevices(),
      (() => {
        const params = new URLSearchParams()
        if (search.trim()) params.set('search', search.trim())
        if (statusFilter !== 'all') params.set('status', statusFilter)
        if (typeFilter !== 'all') params.set('device_type', typeFilter)
        return fetchDevices(params)
      })(),
      fetchDeviceAnalytics(),
    ])
    setInventory(allDevices)
    setDevices(filteredDevices)
    setAnalytics(analyticsData)
    setAnalyticsError('')
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setFormError('')
    setNotice('')
    try {
      await createDevice(form)
      await refreshInventory()
      setForm(emptyForm)
      setShowForm(false)
      setNotice(`${form.name} was added to the device inventory.`)
    } catch (reason) {
      setFormError(reason instanceof Error ? reason.message : 'Could not register the device. Check the API connection and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  async function changeDeviceStatus(device: Device, next: DeviceStatus) {
    if (next === device.status) return
    setError('')
    try { await updateDeviceStatus(device.device_id, next); await refreshInventory() }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not update device status') }
  }

  return <main className="shell">
    <header className="topbar"><div className="brand"><span className="brand-icon" aria-hidden="true">N</span><div><strong>NetPulse</strong><small>NETWORK OPERATIONS</small></div></div><div className="session-bar"><span className="live"><i /> LIVE INVENTORY</span><span className="user-role">{profile?.username} · {profile?.role}</span><button className="logout-button" onClick={logout}>Log out</button></div></header>
    <section className="intro"><div><p className="eyebrow">OVERVIEW / DEVICES</p><h1>Device inventory</h1><p className="subhead">Monitor the current state of your network infrastructure.</p></div><div className="intro-actions"><span className="updated">● &nbsp; API CONNECTED</span>{profile?.role === 'admin' && <button className="primary-button" onClick={() => { setShowForm(true); setFormError('') }}>＋ Add Device</button>}</div></section>
    {notice && <div role="status" className="notice success">{notice}</div>}
    {error && <div role="alert" className="notice error">{error === 'Admin role required' ? 'Permission denied: only administrators can change device status.' : `Unable to load devices: ${error}. Confirm the FastAPI server is running on port 8001.`}</div>}
    <section className="metrics" aria-label="Full inventory summary">
      <article className="metric"><span className="metric-label">TOTAL DEVICES</span><strong>{inventory.length}</strong><span className="metric-note">Registered in inventory</span></article>
      <article className="metric"><span className="metric-label">ONLINE</span><strong className="green">{online}</strong><span className="metric-note">Currently operational</span></article>
      <article className="metric"><span className="metric-label">OFFLINE</span><strong className="red">{offline}</strong><span className="metric-note">Needs attention</span></article>
    </section>
    <AnalyticsDashboard data={analytics} loading={analyticsLoading} error={analyticsError} />
    <section className="inventory"><div className="section-head"><div><h2>All devices</h2><p>Live inventory from the NetPulse API</p></div><span className="count">{devices.length} MATCHING</span></div>
      <div className="filters" aria-label="Search and filter devices">
        <label className="search-field"><span className="sr-only">Search devices by name</span><span aria-hidden="true">⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search device names…" /></label>
        <label className="filter-field">Status<select aria-label="Filter by status" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as 'all' | DeviceStatus)}><option value="all">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
        <label className="filter-field">Device type<select aria-label="Filter by device type" value={typeFilter} onChange={(event) => setTypeFilter(event.target.value as 'all' | DeviceType)}><option value="all">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
        <button className="clear-button" onClick={clearFilters} disabled={!search && statusFilter === 'all' && typeFilter === 'all'}>Clear filters</button>
      </div>
      {loading ? <p role="status" className="notice">Loading device inventory…</p> : devices.length === 0 ? <div className="empty">No devices match the current search and filters.</div> : <div className="table-wrap"><table><thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th></tr></thead><tbody>{devices.map((device) => <tr key={device.device_id}><td><div className="device-name"><span className="device-glyph" aria-hidden="true">{device.device_type === 'router' ? '⌁' : device.device_type === 'switch' ? '⇄' : '▣'}</span><span><strong>{device.name}</strong><small>{device.device_id}</small></span></div></td><td><span className="type">{device.device_type}</span></td><td className="ip">{device.ip_address}</td><td>{profile?.role === 'admin' ? <select className={`status-select status ${device.status}`} aria-label={`Change ${device.name} status`} value={device.status} onChange={event => void changeDeviceStatus(device, event.target.value as DeviceStatus)}><option value="online">online</option><option value="offline">offline</option></select> : <span className={`status ${device.status}`}><i />{device.status}</span>}</td></tr>)}</tbody></table></div>}
    </section>
    <footer>NETPULSE MONITORING <span>Inventory and filters are served by the NetPulse API</span></footer>

    {showForm && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !submitting) setShowForm(false) }}>
      <section className="device-modal" role="dialog" aria-modal="true" aria-labelledby="form-title">
        <div className="modal-heading"><div><p className="eyebrow">DEVICE REGISTRATION</p><h2 id="form-title">Add a device</h2></div><button className="close-button" aria-label="Close form" onClick={() => setShowForm(false)} disabled={submitting}>×</button></div>
        <p className="modal-copy">Enter the device details to add it to your network inventory.</p>
        {formError && <div role="alert" className="form-error">{formError}</div>}
        <form onSubmit={submitDevice} className="device-form">
          <label>Device ID<input required minLength={1} maxLength={100} value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} placeholder="RTR-106" autoFocus /></label>
          <label>Device name<input required minLength={1} maxLength={100} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Chennai-Edge-Router" /></label>
          <label>Device type<select required value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
          <label>IPv4 address<input required type="text" inputMode="decimal" pattern="^(?:(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])[.]){3}(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])$" title="Enter a valid IPv4 address" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="192.168.80.10" /></label>
          <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setShowForm(false)} disabled={submitting}>Cancel</button><button type="submit" className="primary-button" disabled={submitting}>{submitting ? 'Adding device…' : 'Add device'}</button></div>
        </form>
      </section>
    </div>}
  </main>
}
