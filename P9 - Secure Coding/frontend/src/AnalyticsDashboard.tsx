import { DeviceAnalytics } from './api'

type Props = { data: DeviceAnalytics | null; loading: boolean; error: string }

export default function AnalyticsDashboard({ data, loading, error }: Props) {
  if (loading) return <section className="analytics-state" role="status">Loading device analytics…</section>
  if (error) return <section className="analytics-state analytics-error" role="alert">Analytics could not be loaded: {error}</section>
  if (!data) return null

  const maxDevices = Math.max(1, ...data.by_device_type.map((item) => item.online_count + item.offline_count))
  const timestamp = (value: string) => new Date(value).toLocaleString()

  return <section className="analytics-grid" aria-label="Network analytics">
    <article className="analytics-panel type-panel">
      <div className="analytics-heading"><div><p className="eyebrow">INVENTORY HEALTH</p><h2>Device analytics</h2></div><span className="count">{data.total_devices} DEVICES</span></div>
      {data.by_device_type.length === 0 ? <p className="analytics-empty">No device data available.</p> : <div className="type-chart">{data.by_device_type.map((item) => {
        const onlineWidth = `${(item.online_count / maxDevices) * 100}%`
        const offlineWidth = `${(item.offline_count / maxDevices) * 100}%`
        return <div className="type-row" key={item.device_type}><div className="type-label">{item.device_type}</div><div className="bar-track" aria-label={`${item.device_type}: ${item.online_count} online, ${item.offline_count} offline`}><span className="bar-online" style={{ width: onlineWidth }} /><span className="bar-offline" style={{ width: offlineWidth }} /></div><span className="bar-count">{item.online_count + item.offline_count}</span></div>
      })}<div className="chart-legend"><span><i className="legend-online" />Online</span><span><i className="legend-offline" />Offline</span></div></div>}
    </article>

    <article className="analytics-panel alert-panel">
      <div className="analytics-heading"><div><p className="eyebrow">EVENT ACTIVITY</p><h2>Alert analytics</h2></div><span className="count">{data.total_alerts} ALERTS</span></div>
      <div className="alert-kpis"><div><strong>{data.total_alerts}</strong><span>Total alerts</span></div><div><strong>{data.repeated_alert_devices.length}</strong><span>Repeated-alert devices</span></div></div>
      <h3>Repeated alerts</h3>
      {data.repeated_alert_devices.length === 0 ? <p className="analytics-empty">No devices have repeated alerts.</p> : <div className="repeat-list">{data.repeated_alert_devices.map((item) => <div className="repeat-row" key={item.device_id}><span><strong>{item.device_name}</strong><small>{item.device_id}</small></span><b>{item.alert_count} alerts</b></div>)}</div>}
      <h3 className="latest-title">Latest alert per device</h3>
      {data.latest_alerts.length === 0 ? <p className="analytics-empty">No alerts recorded yet.</p> : <div className="latest-list">{data.latest_alerts.map((item) => <article className="latest-card" key={item.device_id}><div><strong>{item.device_name}</strong><small>{item.device_id} · {timestamp(item.timestamp)}</small></div><p>{item.message}</p></article>)}</div>}
    </article>
  </section>
}
