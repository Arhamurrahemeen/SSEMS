import { MoreHorizontal } from 'lucide-react'

export function FormField({ label, children, full = false }) {
  return (
    <label
      className="event-form-field"
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 7,
        gridColumn: full ? '1 / -1' : 'auto',
        fontSize: 13,
        fontWeight: 600,
      }}
    >
      {label}
      {children}
    </label>
  )
}

export function MessageBox({ children, type = 'success' }) {
  const isError = type === 'error'

  return (
    <div
      style={{
        padding: 12,
        marginBottom: 16,
        borderRadius: 8,
        fontSize: 12,
        background: isError ? '#fef2f2' : '#ecfdf5',
        color: isError ? '#b91c1c' : '#047857',
        border: `1px solid ${isError ? '#fecaca' : '#a7f3d0'}`,
      }}
    >
      {children}
    </div>
  )
}

export function StatCard({ icon, label, value, change, color, onAction }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <div className={`stat-icon ${color}`}>
          {icon}
        </div>

        <button
          type="button"
          className="dots-button"
          onClick={onAction}
          title={label}
        >
          <MoreHorizontal size={19} />
        </button>
      </div>

      <div className="stat-value">{value ?? 0}</div>
      <div className="stat-label">{label}</div>

      <div className="stat-change">
        <span>↗</span> {change}
      </div>
    </div>
  )
}

export function DetailRow({ label, value }) {
  return (
    <div style={{
      display: 'flex',
      justifyContent: 'space-between',
      gap: 20,
      borderBottom: '1px solid #e5e7eb',
      paddingBottom: 10,
    }}>
      <span style={{ color: '#64748b', fontSize: 13 }}>
        {label}
      </span>

      <strong style={{
        fontSize: 13,
        textAlign: 'right',
        overflowWrap: 'anywhere',
      }}>
        {value || '—'}
      </strong>
    </div>
  )
}
