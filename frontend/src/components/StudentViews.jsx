import { useEffect, useState } from 'react'
import {
  Ticket,
  Building2,
  ClipboardList,
  RefreshCw,
  Star,
  X,
} from 'lucide-react'
import {
  getMyRegistrations,
  cancelRegistration,
  submitEventFeedback,
  getMyMemberships,
  leaveSociety,
  getMyTeamTasks,
  updateTaskStatus,
} from '../api'
import { formatDate, formatTime, getList } from '../utils'
import { FormField, MessageBox } from './UI'

export function MyRegistrationsView({ globalSearch = '' }) {
  const [list, setList] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [feedbackEvent, setFeedbackEvent] = useState(null)
  const [rating, setRating] = useState(5)
  const [comments, setComments] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const data = await getMyRegistrations()
      setList(getList(data, 'registrations'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    getMyRegistrations()
      .then(data => {
        if (active) setList(getList(data, 'registrations'))
      })
      .catch(err => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function handleCancel(regId) {
    if (!window.confirm('Cancel your registration for this event?')) return
    setError('')
    setMessage('')
    try {
      await cancelRegistration(regId)
      setMessage('Registration cancelled successfully.')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleSubmitFeedback(e) {
    e.preventDefault()
    if (!feedbackEvent) return
    setSubmitting(true)
    setError('')
    setMessage('')
    try {
      await submitEventFeedback(feedbackEvent.event_id, {
        rating: Number(rating),
        comments: comments.trim() || null,
      })
      setMessage(`Feedback submitted for ${feedbackEvent.title}.`)
      setFeedbackEvent(null)
      setComments('')
      setRating(5)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const filtered = list.filter(item =>
    !globalSearch.trim() ||
    (item.title || '').toLowerCase().includes(globalSearch.toLowerCase()) ||
    (item.society_name || '').toLowerCase().includes(globalSearch.toLowerCase())
  )

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 20 }}>
        <div>
          <h3>My Event Registrations</h3>
          <p>Track your registrations, waitlist status, attendance, and event feedback.</p>
        </div>
        <button className="secondary-button" onClick={refresh} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      {loading ? (
        <p style={{ padding: 20 }}>Loading your registrations...</p>
      ) : filtered.length === 0 ? (
        <div className="empty-state" style={{ padding: 40 }}>
          <Ticket size={32} />
          <h3>No registrations yet</h3>
          <p>Browse Events to register for upcoming campus activities.</p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Society</th>
                <th>Venue</th>
                <th>Schedule</th>
                <th>Status</th>
                <th>Attendance</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(reg => (
                <tr key={reg.registration_id}>
                  <td><strong>{reg.title}</strong></td>
                  <td>{reg.society_name || '—'}</td>
                  <td>{reg.venue_name || '—'}</td>
                  <td>
                    <div>{formatDate(reg.start_datetime)}</div>
                    <small>{formatTime(reg.start_datetime)}</small>
                  </td>
                  <td>
                    <span className={`status ${(reg.registration_status || '').toLowerCase()}`}>
                      {reg.registration_status}
                    </span>
                  </td>
                  <td>{reg.attendance_status || 'Not marked'}</td>
                  <td>
                    <div className="table-actions">
                      {['REGISTERED', 'WAITLISTED'].includes(reg.registration_status) && (
                        <button
                          className="text-button danger-text"
                          onClick={() => handleCancel(reg.registration_id)}
                        >
                          Cancel
                        </button>
                      )}
                      {reg.registration_status === 'REGISTERED' && (
                        <button
                          className="text-button"
                          onClick={() => setFeedbackEvent(reg)}
                        >
                          <Star size={12} /> Feedback
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {feedbackEvent && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setFeedbackEvent(null)
          }}
        >
          <form onSubmit={handleSubmitFeedback} className="panel modal-panel" style={{ maxWidth: 480 }}>
            <div className="modal-heading">
              <div>
                <h2>Submit Feedback</h2>
                <p>{feedbackEvent.title}</p>
              </div>
              <button type="button" onClick={() => setFeedbackEvent(null)}>
                <X size={18} />
              </button>
            </div>
            <div className="modal-form-grid">
              <FormField label="Rating (1 to 5)" full>
                <select value={rating} onChange={e => setRating(Number(e.target.value))}>
                  <option value={5}>5 — Excellent</option>
                  <option value={4}>4 — Good</option>
                  <option value={3}>3 — Average</option>
                  <option value={2}>2 — Fair</option>
                  <option value={1}>1 — Poor</option>
                </select>
              </FormField>
              <FormField label="Comments" full>
                <textarea
                  value={comments}
                  onChange={e => setComments(e.target.value)}
                  placeholder="Share your experience..."
                />
              </FormField>
            </div>
            <div className="modal-actions">
              <button type="button" onClick={() => setFeedbackEvent(null)}>Close</button>
              <button type="submit" disabled={submitting}>
                {submitting ? 'Submitting...' : 'Submit Feedback'}
              </button>
            </div>
          </form>
        </div>
      )}
    </section>
  )
}

export function MySocietiesView({ globalSearch = '' }) {
  const [list, setList] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const data = await getMyMemberships()
      setList(getList(data, 'memberships'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    getMyMemberships()
      .then(data => {
        if (active) setList(getList(data, 'memberships'))
      })
      .catch(err => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function handleLeave(membershipId, name) {
    if (!window.confirm(`Leave ${name}?`)) return
    setError('')
    setMessage('')
    try {
      await leaveSociety(membershipId)
      setMessage(`You have left ${name}.`)
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  const filtered = list.filter(m =>
    !globalSearch.trim() ||
    (m.society_name || '').toLowerCase().includes(globalSearch.toLowerCase())
  )

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 20 }}>
        <div>
          <h3>My Society Memberships</h3>
          <p>View your active and pending society memberships.</p>
        </div>
        <button className="secondary-button" onClick={refresh} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      {loading ? (
        <p style={{ padding: 20 }}>Loading memberships...</p>
      ) : filtered.length === 0 ? (
        <div className="empty-state" style={{ padding: 40 }}>
          <Building2 size={32} />
          <h3>No society memberships yet</h3>
          <p>Visit the Societies tab to apply for membership.</p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Society</th>
                <th>Role(s)</th>
                <th>Status</th>
                <th>Joined / Applied</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(m => (
                <tr key={m.membership_id}>
                  <td><strong>{m.society_name}</strong></td>
                  <td>{m.society_roles || 'Member'}</td>
                  <td>
                    <span className={`status ${(m.membership_status || '').toLowerCase()}`}>
                      {m.membership_status}
                    </span>
                  </td>
                  <td>{formatDate(m.joined_at)}</td>
                  <td>
                    {['PENDING', 'APPROVED'].includes(m.membership_status) && (
                      <div className="table-actions">
                        <button
                          className="text-button danger-text"
                          onClick={() => handleLeave(m.membership_id, m.society_name)}
                        >
                          Leave
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function MyTasksView() {
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const data = await getMyTeamTasks()
      setTasks(getList(data, 'assignments'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    getMyTeamTasks()
      .then(data => {
        if (active) setTasks(getList(data, 'assignments'))
      })
      .catch(err => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function handleStatus(assignmentId, status) {
    setError('')
    setMessage('')
    try {
      await updateTaskStatus(assignmentId, status)
      setMessage('Task status updated.')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 20 }}>
        <div>
          <h3>My Event Team Tasks</h3>
          <p>Events and responsibilities assigned to you.</p>
        </div>
        <button className="secondary-button" onClick={refresh} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      {loading ? (
        <p style={{ padding: 20 }}>Loading tasks...</p>
      ) : tasks.length === 0 ? (
        <div className="empty-state" style={{ padding: 40 }}>
          <ClipboardList size={32} />
          <h3>No assigned tasks</h3>
          <p>Assigned event tasks will appear here.</p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Society</th>
                <th>Task</th>
                <th>Schedule</th>
                <th>Status</th>
                <th>Update</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map(t => (
                <tr key={t.assignment_id}>
                  <td><strong>{t.event_title}</strong></td>
                  <td>{t.society_name || '—'}</td>
                  <td>
                    <strong>{t.task_title}</strong>
                    {t.task_description && (
                      <span className="table-subtext">{t.task_description}</span>
                    )}
                  </td>
                  <td>{formatDate(t.start_datetime)}</td>
                  <td>
                    <span className={`status ${(t.assignment_status || '').toLowerCase()}`}>
                      {t.assignment_status}
                    </span>
                  </td>
                  <td>
                    <select
                      className="filter-select"
                      value={t.assignment_status}
                      onChange={e => handleStatus(t.assignment_id, e.target.value)}
                    >
                      <option value="ASSIGNED">Assigned</option>
                      <option value="IN_PROGRESS">In Progress</option>
                      <option value="COMPLETED">Completed</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
