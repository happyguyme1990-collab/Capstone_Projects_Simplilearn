import { useEffect, useState } from 'react'

type Device = { device_id: string; name: string; device_type: 'router' | 'switch' | 'server'; ip_address: string; status: 'online' | 'offline' }

export default function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/devices')
      .then((response) => { if (!response.ok) throw new Error(`API returned ${response.status}`); return response.json() as Promise<Device[]> })
      .then(setDevices)
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Could not load devices'))
      .finally(() => setLoading(false))
  }, [])

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.length - online

  return <main className="shell">
    <header className="topbar"><div className="brand"><span className="brand-icon" aria-hidden="true">N</span><div><strong>NetPulse</strong><small>NETWORK OPERATIONS</small></div></div><span className="live"><i /> LIVE INVENTORY</span></header>
    <section className="intro"><div><p className="eyebrow">OVERVIEW / DEVICES</p><h1>Device inventory</h1><p className="subhead">Monitor the current state of your network infrastructure.</p></div><span className="updated">● &nbsp; API CONNECTED</span></section>
    {error && <div role="alert" className="notice error">Unable to load devices: {error}. Confirm the FastAPI server is running on port 8000.</div>}
    {loading ? <p role="status" className="notice">Loading device inventory…</p> : <>
      <section className="metrics" aria-label="Device summary">
        <article className="metric"><span className="metric-label">TOTAL DEVICES</span><strong>{devices.length}</strong><span className="metric-note">Registered in inventory</span></article>
        <article className="metric"><span className="metric-label">ONLINE</span><strong className="green">{online}</strong><span className="metric-note">Currently operational</span></article>
        <article className="metric"><span className="metric-label">OFFLINE</span><strong className="red">{offline}</strong><span className="metric-note">Needs attention</span></article>
      </section>
      <section className="inventory"><div className="section-head"><div><h2>All devices</h2><p>Live inventory from the NetPulse API</p></div><span className="count">{devices.length} RECORDS</span></div>
        {devices.length === 0 ? <div className="empty">No devices registered yet. Seed the demo inventory or add a device through the API.</div> : <div className="table-wrap"><table><thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th></tr></thead><tbody>{devices.map((device) => <tr key={device.device_id}><td><div className="device-name"><span className="device-glyph" aria-hidden="true">{device.device_type === 'router' ? '⌁' : device.device_type === 'switch' ? '⇄' : '▣'}</span><span><strong>{device.name}</strong><small>{device.device_id}</small></span></div></td><td><span className="type">{device.device_type}</span></td><td className="ip">{device.ip_address}</td><td><span className={`status ${device.status}`}><i />{device.status}</span></td></tr>)}</tbody></table></div>}
      </section>
    </>}
    <footer>NETPULSE MONITORING <span>Inventory refreshes when this page loads</span></footer>
  </main>
}
