import { useEffect, useState } from 'react'
import { X, Plus, Trash2, Star, Users, UserCheck } from 'lucide-react'
import {
  getEventTeam,
  createEventTask,
  deleteEventTask,
  getGuests,
  createGuest,
  getEventGuests,
  inviteEventGuest,
  updateEventGuest,
  removeEventGuest,
  getEventFeedback,
  getMembers,
} from '../api'
import { formatDate, getList, hasPerm } from '../utils'
import { FormField, MessageBox } from './UI'

export function EventOperationsModal({ event, user, onClose }) {
  const [tab, setTab] = useState('team')
  const [tasks, setTasks] = useState([])
  const [societyMembers, setSocietyMembers] = useState([])
  const [allGuests, setAllGuests] = useState([])
  const [eventGuests, setEventGuests] = useState([])
  const [feedbackData, setFeedbackData] = useState({ total_feedback: 0, average_rating: null, feedback: [] })

  const [taskForm, setTaskForm] = useState({ user_id: '', task_title: '', task_description: '' })
  const [inviteForm, setInviteForm] = useState({ guest_id: '', guest_role: '' })
  const [newGuestForm, setNewGuestForm] = useState({ full_name: '', email: '', organization: '' })

  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const canManageEvent =
    user?.is_admin ||
    (user?.president_society_ids || []).includes(event.society_id)

  async function refreshAll() {
    setError('')
    try {
      const promises = [
        getEventTeam(event.event_id),
        getEventGuests(event.event_id),
        getEventFeedback(event.event_id),
      ]
      if (canManageEvent) {
        promises.push(getMembers(event.society_id, '', 'APPROVED'))
        promises.push(getGuests())
      }
      const results = await Promise.all(promises)
      setTasks(getList(results[0], 'assignments'))
      setEventGuests(getList(results[1], 'guests'))
      setFeedbackData(results[2] || { total_feedback: 0, average_rating: null, feedback: [] })
      if (canManageEvent) {
        setSocietyMembers(getList(results[3], 'members'))
        setAllGuests(getList(results[4], 'guests'))
      }
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    let active = true
    const promises = [
      getEventTeam(event.event_id),
      getEventGuests(event.event_id),
      getEventFeedback(event.event_id),
    ]
    if (canManageEvent) {
      promises.push(getMembers(event.society_id, '', 'APPROVED'))
      promises.push(getGuests())
    }
    Promise.all(promises)
      .then(results => {
        if (!active) return
        setTasks(getList(results[0], 'assignments'))
        setEventGuests(getList(results[1], 'guests'))
        setFeedbackData(results[2] || { total_feedback: 0, average_rating: null, feedback: [] })
        if (canManageEvent) {
          setSocietyMembers(getList(results[3], 'members'))
          setAllGuests(getList(results[4], 'guests'))
        }
      })
      .catch(err => {
        if (active) setError(err.message)
      })
    return () => {
      active = false
    }
  }, [event.event_id, event.society_id, canManageEvent])

  async function handleAssignTask(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await createEventTask(event.event_id, {
        user_id: Number(taskForm.user_id),
        task_title: taskForm.task_title.trim(),
        task_description: taskForm.task_description.trim() || null,
      })
      setTaskForm({ user_id: '', task_title: '', task_description: '' })
      setMessage('Task assigned.')
      await refreshAll()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleDeleteTask(assignmentId) {
    setError('')
    setMessage('')
    try {
      await deleteEventTask(assignmentId)
      setMessage('Task removed.')
      await refreshAll()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleCreateAndInviteGuest(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      const created = await createGuest({
        full_name: newGuestForm.full_name.trim(),
        email: newGuestForm.email.trim() || null,
        organization: newGuestForm.organization.trim() || null,
      })
      setNewGuestForm({ full_name: '', email: '', organization: '' })
      setMessage('Guest added to directory.')
      await refreshAll()
      if (created.guest_id) {
        setInviteForm(prev => ({ ...prev, guest_id: String(created.guest_id) }))
      }
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleInviteGuest(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await inviteEventGuest(event.event_id, {
        guest_id: Number(inviteForm.guest_id),
        guest_role: inviteForm.guest_role.trim() || null,
      })
      setInviteForm({ guest_id: '', guest_role: '' })
      setMessage('Guest invited to event.')
      await refreshAll()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleGuestStatus(egId, invitationStatus) {
    setError('')
    setMessage('')
    try {
      await updateEventGuest(egId, { invitation_status: invitationStatus })
      setMessage('Guest status updated.')
      await refreshAll()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleRemoveGuest(egId) {
    setError('')
    setMessage('')
    try {
      await removeEventGuest(egId)
      setMessage('Guest removed from event.')
      await refreshAll()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div
      className="modal-overlay"
      onClick={e => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <div className="panel modal-panel" style={{ maxWidth: 780 }}>
        <div className="modal-heading">
          <div>
            <h2>{event.title} — Operations</h2>
            <p>
              {event.society_name} · {formatDate(event.start_datetime)}
            </p>
          </div>
          <button type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <div className="tab-pills">
          <button
            className={`tab-pill ${tab === 'team' ? 'active' : ''}`}
            onClick={() => setTab('team')}
          >
            <Users size={13} style={{ verticalAlign: 'middle' }} /> Team ({tasks.length})
          </button>
          <button
            className={`tab-pill ${tab === 'guests' ? 'active' : ''}`}
            onClick={() => setTab('guests')}
          >
            <UserCheck size={13} style={{ verticalAlign: 'middle' }} /> Guests ({eventGuests.length})
          </button>
          {hasPerm(user, 'FEEDBACK_VIEW') && (
            <button
              className={`tab-pill ${tab === 'feedback' ? 'active' : ''}`}
              onClick={() => setTab('feedback')}
            >
              <Star size={13} style={{ verticalAlign: 'middle' }} /> Feedback ({feedbackData.total_feedback})
            </button>
          )}
        </div>

        {message && <MessageBox type="success">{message}</MessageBox>}
        {error && <MessageBox type="error">{error}</MessageBox>}

        {tab === 'team' && (
          <div style={{ display: 'grid', gap: 18 }}>
            {canManageEvent && (
              <form onSubmit={handleAssignTask} className="modal-form-grid">
                <FormField label="Approved society member">
                  <select
                    value={taskForm.user_id}
                    onChange={e => setTaskForm({ ...taskForm, user_id: e.target.value })}
                    required
                  >
                    <option value="">Select member</option>
                    {societyMembers.map(m => (
                      <option key={m.user_id} value={m.user_id}>
                        {m.full_name} ({m.roll_number || m.email})
                      </option>
                    ))}
                  </select>
                </FormField>
                <FormField label="Task title">
                  <input
                    value={taskForm.task_title}
                    onChange={e => setTaskForm({ ...taskForm, task_title: e.target.value })}
                    placeholder="e.g. Registration Desk"
                    required
                  />
                </FormField>
                <FormField label="Task description" full>
                  <input
                    value={taskForm.task_description}
                    onChange={e => setTaskForm({ ...taskForm, task_description: e.target.value })}
                    placeholder="Optional details"
                  />
                </FormField>
                <div>
                  <button type="submit" className="primary-button">
                    <Plus size={14} /> Assign Task
                  </button>
                </div>
              </form>
            )}

            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Member</th>
                    <th>Task</th>
                    <th>Status</th>
                    {canManageEvent && <th>Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {tasks.map(t => (
                    <tr key={t.assignment_id}>
                      <td>
                        <strong>{t.full_name}</strong>
                        <span className="table-subtext">{t.roll_number || t.email}</span>
                      </td>
                      <td>
                        <strong>{t.task_title}</strong>
                        {t.task_description && <span className="table-subtext">{t.task_description}</span>}
                      </td>
                      <td>
                        <span className={`status ${(t.assignment_status || '').toLowerCase()}`}>
                          {t.assignment_status}
                        </span>
                      </td>
                      {canManageEvent && (
                        <td>
                          <div className="table-actions">
                            <button className="danger-text" onClick={() => handleDeleteTask(t.assignment_id)}>
                              <Trash2 size={13} />
                            </button>
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                  {tasks.length === 0 && (
                    <tr>
                      <td colSpan={canManageEvent ? 4 : 3} style={{ textAlign: 'center', padding: 20 }}>
                        No tasks assigned yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === 'guests' && (
          <div style={{ display: 'grid', gap: 18 }}>
            {canManageEvent && (
              <>
                <form onSubmit={handleInviteGuest} className="modal-form-grid">
                  <FormField label="Select guest">
                    <select
                      value={inviteForm.guest_id}
                      onChange={e => setInviteForm({ ...inviteForm, guest_id: e.target.value })}
                      required
                    >
                      <option value="">Choose a guest</option>
                      {allGuests.map(g => (
                        <option key={g.guest_id} value={g.guest_id}>
                          {g.full_name} {g.organization ? `(${g.organization})` : ''}
                        </option>
                      ))}
                    </select>
                  </FormField>
                  <FormField label="Guest role">
                    <input
                      value={inviteForm.guest_role}
                      onChange={e => setInviteForm({ ...inviteForm, guest_role: e.target.value })}
                      placeholder="e.g. Keynote Speaker"
                    />
                  </FormField>
                  <div>
                    <button type="submit" className="primary-button">
                      <Plus size={14} /> Invite Guest
                    </button>
                  </div>
                </form>

                <form
                  onSubmit={handleCreateAndInviteGuest}
                  className="modal-form-grid"
                  style={{ paddingTop: 12, borderTop: '1px solid #f0f1f5' }}
                >
                  <FormField label="New guest name">
                    <input
                      value={newGuestForm.full_name}
                      onChange={e => setNewGuestForm({ ...newGuestForm, full_name: e.target.value })}
                      placeholder="Add new guest to directory"
                      required
                    />
                  </FormField>
                  <FormField label="Organization">
                    <input
                      value={newGuestForm.organization}
                      onChange={e => setNewGuestForm({ ...newGuestForm, organization: e.target.value })}
                      placeholder="Organization"
                    />
                  </FormField>
                  <FormField label="Email">
                    <input
                      type="email"
                      value={newGuestForm.email}
                      onChange={e => setNewGuestForm({ ...newGuestForm, email: e.target.value })}
                      placeholder="guest@example.com"
                    />
                  </FormField>
                  <div style={{ display: 'flex', alignItems: 'flex-end' }}>
                    <button type="submit" className="secondary-button">
                      <Plus size={14} /> Add Guest to Directory
                    </button>
                  </div>
                </form>
              </>
            )}

            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Guest</th>
                    <th>Role</th>
                    <th>Status</th>
                    {canManageEvent && <th>Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {eventGuests.map(eg => (
                    <tr key={eg.event_guest_id}>
                      <td>
                        <strong>{eg.full_name}</strong>
                        <span className="table-subtext">{eg.organization || eg.email || '—'}</span>
                      </td>
                      <td>{eg.guest_role || 'Guest'}</td>
                      <td>
                        <span className={`status ${(eg.invitation_status || '').toLowerCase()}`}>
                          {eg.invitation_status}
                        </span>
                      </td>
                      {canManageEvent && (
                        <td>
                          <div className="table-actions">
                            <select
                              className="filter-select"
                              style={{ minWidth: 110, height: 30 }}
                              value={eg.invitation_status}
                              onChange={e => handleGuestStatus(eg.event_guest_id, e.target.value)}
                            >
                              <option value="INVITED">Invited</option>
                              <option value="CONFIRMED">Confirmed</option>
                              <option value="DECLINED">Declined</option>
                              <option value="ATTENDED">Attended</option>
                            </select>
                            <button
                              className="danger-text"
                              onClick={() => handleRemoveGuest(eg.event_guest_id)}
                            >
                              <Trash2 size={13} />
                            </button>
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                  {eventGuests.length === 0 && (
                    <tr>
                      <td colSpan={canManageEvent ? 4 : 3} style={{ textAlign: 'center', padding: 20 }}>
                        No guests invited yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === 'feedback' && (
          <div style={{ display: 'grid', gap: 14 }}>
            <div style={{ fontSize: 13, color: '#454a60' }}>
              Average Rating:{' '}
              <strong>
                {feedbackData.average_rating !== null ? `${feedbackData.average_rating} / 5` : 'No ratings yet'}
              </strong>{' '}
              ({feedbackData.total_feedback} responses)
            </div>
            {feedbackData.feedback.map(fb => (
              <div key={fb.feedback_id} className="panel" style={{ padding: 14 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <strong>{fb.full_name}</strong>
                  <span>Rating: {fb.rating}/5</span>
                </div>
                <p style={{ margin: 0, fontSize: 12, color: '#64748b' }}>
                  {fb.comments || 'No comments'}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
