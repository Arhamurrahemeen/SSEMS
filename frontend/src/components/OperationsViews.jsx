import { useEffect, useState } from 'react'
import {
  ShieldCheck,
  RefreshCw,
  Plus,
  Trash2,
  Wallet,
  ScrollText,
  MapPin,
  Lock,
  HelpCircle,
} from 'lucide-react'
import {
  getPendingUsers,
  getUsers,
  verifyUser,
  rejectUser,
  updateUserStatus,
  getVenues,
  createVenue,
  updateVenue,
  getCategories,
  createCategory,
  deleteCategory,
  getEvents,
  getEventBudget,
  saveEventBudget,
  getExpenses,
  createExpense,
  approveExpense,
  getAuditLogs,
  changePassword,
} from '../api'
import { formatDate, getList } from '../utils'
import { FormField, MessageBox } from './UI'

export function ApprovalsAndUsersView({ onDashboardRefresh, globalSearch = '' }) {
  const [tab, setTab] = useState('pending')
  const [pending, setPending] = useState([])
  const [allUsers, setAllUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const [pData, uData] = await Promise.all([getPendingUsers(), getUsers(globalSearch)])
      setPending(getList(pData, 'users'))
      setAllUsers(getList(uData, 'users'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([getPendingUsers(), getUsers(globalSearch)])
      .then(([pData, uData]) => {
        if (!active) return
        setPending(getList(pData, 'users'))
        setAllUsers(getList(uData, 'users'))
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
  }, [globalSearch])

  async function handleVerify(userId) {
    setError('')
    setMessage('')
    try {
      await verifyUser(userId)
      setMessage('Student account verified.')
      await refresh()
      onDashboardRefresh?.()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleReject(userId) {
    if (!window.confirm('Reject this user registration?')) return
    setError('')
    setMessage('')
    try {
      await rejectUser(userId)
      setMessage('Student account rejected.')
      await refresh()
      onDashboardRefresh?.()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleAccountStatus(userId, newStatus) {
    setError('')
    setMessage('')
    try {
      await updateUserStatus(userId, newStatus)
      setMessage(`Account updated to ${newStatus}.`)
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 18 }}>
        <div>
          <h3>Users &amp; Account Approvals</h3>
          <p>Verify pending student registrations and manage user account status.</p>
        </div>
        <button className="secondary-button" onClick={refresh} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      <div className="tab-pills">
        <button
          className={`tab-pill ${tab === 'pending' ? 'active' : ''}`}
          onClick={() => setTab('pending')}
        >
          Pending Approvals ({pending.length})
        </button>
        <button
          className={`tab-pill ${tab === 'all' ? 'active' : ''}`}
          onClick={() => setTab('all')}
        >
          All Users ({allUsers.length})
        </button>
      </div>

      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      {loading ? (
        <p style={{ padding: 20 }}>Loading users...</p>
      ) : tab === 'pending' ? (
        pending.length === 0 ? (
          <div className="empty-state" style={{ padding: 36 }}>
            <ShieldCheck size={32} />
            <h3>No pending approvals</h3>
            <p>All student registrations have been processed.</p>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Roll Number</th>
                  <th>Department</th>
                  <th>Registered</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pending.map(u => (
                  <tr key={u.user_id}>
                    <td>
                      <strong>{u.full_name}</strong>
                      <span className="table-subtext">{u.email}</span>
                    </td>
                    <td>{u.roll_number || '—'}</td>
                    <td>{u.department || '—'}</td>
                    <td>{formatDate(u.created_at)}</td>
                    <td>
                      <div className="table-actions">
                        <button className="text-button" onClick={() => handleVerify(u.user_id)}>
                          Verify
                        </button>
                        <button
                          className="text-button danger-text"
                          onClick={() => handleReject(u.user_id)}
                        >
                          Reject
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Roll Number</th>
                <th>Roles</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {allUsers.map(u => (
                <tr key={u.user_id}>
                  <td>
                    <strong>{u.full_name}</strong>
                    <span className="table-subtext">{u.email}</span>
                  </td>
                  <td>{u.roll_number || '—'}</td>
                  <td>{u.roles || 'Student'}</td>
                  <td>
                    <span className={`status ${(u.account_status || '').toLowerCase()}`}>
                      {u.account_status}
                    </span>
                  </td>
                  <td>
                    <div className="table-actions">
                      {u.account_status === 'VERIFIED' && (
                        <button
                          className="text-button danger-text"
                          onClick={() => handleAccountStatus(u.user_id, 'SUSPENDED')}
                        >
                          Suspend
                        </button>
                      )}
                      {u.account_status === 'SUSPENDED' && (
                        <button
                          className="text-button"
                          onClick={() => handleAccountStatus(u.user_id, 'VERIFIED')}
                        >
                          Reactivate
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
    </section>
  )
}

export function VenuesAndCategoriesView() {
  const [venues, setVenues] = useState([])
  const [categories, setCategories] = useState([])
  const [venueForm, setVenueForm] = useState({
    venue_name: '',
    location_details: '',
    capacity: 100,
  })
  const [categoryForm, setCategoryForm] = useState({ category_name: '', description: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const [vData, cData] = await Promise.all([getVenues(), getCategories()])
      setVenues(getList(vData, 'venues'))
      setCategories(getList(cData, 'categories'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([getVenues(), getCategories()])
      .then(([vData, cData]) => {
        if (!active) return
        setVenues(getList(vData, 'venues'))
        setCategories(getList(cData, 'categories'))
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

  async function handleAddVenue(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await createVenue({
        venue_name: venueForm.venue_name.trim(),
        location_details: venueForm.location_details.trim() || null,
        capacity: Number(venueForm.capacity),
      })
      setVenueForm({ venue_name: '', location_details: '', capacity: 100 })
      setMessage('Venue created successfully.')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  async function toggleVenueStatus(v) {
    setError('')
    setMessage('')
    const next = v.venue_status === 'AVAILABLE' ? 'UNAVAILABLE' : 'AVAILABLE'
    try {
      await updateVenue(v.venue_id, { venue_status: next })
      setMessage(`Venue marked ${next}.`)
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleAddCategory(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await createCategory({
        category_name: categoryForm.category_name.trim(),
        description: categoryForm.description.trim() || null,
      })
      setCategoryForm({ category_name: '', description: '' })
      setMessage('Category created successfully.')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleDeleteCategory(id) {
    if (!window.confirm('Delete this category?')) return
    setError('')
    setMessage('')
    try {
      await deleteCategory(id)
      setMessage('Category deleted.')
      await refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 20 }}>
      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      <section className="panel" style={{ padding: 24 }}>
        <div className="panel-heading" style={{ marginBottom: 16 }}>
          <div>
            <h3><MapPin size={16} style={{ verticalAlign: 'middle' }} /> Venues Management</h3>
            <p>Manage campus halls, auditoriums, and capacities.</p>
          </div>
        </div>

        <form onSubmit={handleAddVenue} className="modal-form-grid" style={{ marginBottom: 20 }}>
          <FormField label="Venue name">
            <input
              value={venueForm.venue_name}
              onChange={e => setVenueForm({ ...venueForm, venue_name: e.target.value })}
              placeholder="e.g. Conference Hall B"
              required
            />
          </FormField>
          <FormField label="Location details">
            <input
              value={venueForm.location_details}
              onChange={e => setVenueForm({ ...venueForm, location_details: e.target.value })}
              placeholder="e.g. Academic Block 2"
            />
          </FormField>
          <FormField label="Capacity">
            <input
              type="number"
              min={1}
              value={venueForm.capacity}
              onChange={e => setVenueForm({ ...venueForm, capacity: e.target.value })}
              required
            />
          </FormField>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button type="submit" className="primary-button">
              <Plus size={15} /> Add Venue
            </button>
          </div>
        </form>

        {!loading && (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Venue</th>
                  <th>Location</th>
                  <th>Capacity</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {venues.map(v => (
                  <tr key={v.venue_id}>
                    <td><strong>{v.venue_name}</strong></td>
                    <td>{v.location_details || '—'}</td>
                    <td>{v.capacity}</td>
                    <td>
                      <span className={`status ${(v.venue_status || '').toLowerCase()}`}>
                        {v.venue_status}
                      </span>
                    </td>
                    <td>
                      <div className="table-actions">
                        <button onClick={() => toggleVenueStatus(v)}>
                          {v.venue_status === 'AVAILABLE' ? 'Set Unavailable' : 'Set Available'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel" style={{ padding: 24 }}>
        <div className="panel-heading" style={{ marginBottom: 16 }}>
          <div>
            <h3>Event Categories</h3>
            <p>Manage event classification tags.</p>
          </div>
        </div>

        <form onSubmit={handleAddCategory} className="modal-form-grid" style={{ marginBottom: 20 }}>
          <FormField label="Category name">
            <input
              value={categoryForm.category_name}
              onChange={e => setCategoryForm({ ...categoryForm, category_name: e.target.value })}
              placeholder="e.g. Hackathon"
              required
            />
          </FormField>
          <FormField label="Description">
            <input
              value={categoryForm.description}
              onChange={e => setCategoryForm({ ...categoryForm, description: e.target.value })}
              placeholder="Optional description"
            />
          </FormField>
          <div>
            <button type="submit" className="primary-button">
              <Plus size={15} /> Add Category
            </button>
          </div>
        </form>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Category</th>
                <th>Description</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {categories.map(c => (
                <tr key={c.category_id}>
                  <td><strong>{c.category_name}</strong></td>
                  <td>{c.description || '—'}</td>
                  <td>
                    <div className="table-actions">
                      <button
                        className="danger-text"
                        onClick={() => handleDeleteCategory(c.category_id)}
                      >
                        <Trash2 size={13} /> Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}

export function FinanceView() {
  const [events, setEvents] = useState([])
  const [selectedEventId, setSelectedEventId] = useState('')
  const [budgetInfo, setBudgetInfo] = useState(null)
  const [budgetAmount, setBudgetAmount] = useState('0')
  const [budgetNotes, setBudgetNotes] = useState('')
  const [expenses, setExpenses] = useState([])
  const [expenseForm, setExpenseForm] = useState({
    expense_title: '',
    amount: '',
    expense_date: new Date().toISOString().slice(0, 10),
    receipt_reference: '',
  })
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    let active = true
    getEvents('', '')
      .then(data => {
        if (!active) return
        const list = getList(data, 'events')
        setEvents(list)
        if (list.length > 0) setSelectedEventId(String(list[0].event_id))
      })
      .catch(err => {
        if (active) setError(err.message)
      })
    return () => {
      active = false
    }
  }, [])

  async function loadFinanceForEvent(evId) {
    if (!evId) return
    setError('')
    try {
      const [bData, eData] = await Promise.all([
        getEventBudget(evId),
        getExpenses(evId),
      ])
      setBudgetInfo(bData)
      setBudgetAmount(String(bData?.budget?.approved_amount ?? '0'))
      setBudgetNotes(bData?.budget?.notes || '')
      setExpenses(getList(eData, 'expenses'))
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    if (!selectedEventId) return
    let active = true
    Promise.all([getEventBudget(selectedEventId), getExpenses(selectedEventId)])
      .then(([bData, eData]) => {
        if (!active) return
        setBudgetInfo(bData)
        setBudgetAmount(String(bData?.budget?.approved_amount ?? '0'))
        setBudgetNotes(bData?.budget?.notes || '')
        setExpenses(getList(eData, 'expenses'))
      })
      .catch(err => {
        if (active) setError(err.message)
      })
    return () => {
      active = false
    }
  }, [selectedEventId])

  async function handleSaveBudget(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await saveEventBudget(selectedEventId, {
        approved_amount: Number(budgetAmount),
        currency: 'PKR',
        notes: budgetNotes.trim() || null,
      })
      setMessage('Event budget saved.')
      await loadFinanceForEvent(selectedEventId)
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleAddExpense(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await createExpense({
        event_id: Number(selectedEventId),
        expense_title: expenseForm.expense_title.trim(),
        amount: Number(expenseForm.amount),
        expense_date: expenseForm.expense_date,
        receipt_reference: expenseForm.receipt_reference.trim() || null,
      })
      setExpenseForm({
        expense_title: '',
        amount: '',
        expense_date: new Date().toISOString().slice(0, 10),
        receipt_reference: '',
      })
      setMessage('Expense recorded.')
      await loadFinanceForEvent(selectedEventId)
    } catch (err) {
      setError(err.message)
    }
  }

  async function handleApproval(expenseId, status) {
    setError('')
    setMessage('')
    try {
      await approveExpense(expenseId, status)
      setMessage(`Expense ${status.toLowerCase()}.`)
      await loadFinanceForEvent(selectedEventId)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 18 }}>
        <div>
          <h3><Wallet size={16} style={{ verticalAlign: 'middle' }} /> Event Budgets &amp; Expenses</h3>
          <p>Approve event budgets and record/approve expenses.</p>
        </div>
      </div>

      {message && <MessageBox type="success">{message}</MessageBox>}
      {error && <MessageBox type="error">{error}</MessageBox>}

      <div style={{ marginBottom: 20, maxWidth: 420 }}>
        <FormField label="Select event">
          <select
            className="filter-select"
            value={selectedEventId}
            onChange={e => setSelectedEventId(e.target.value)}
          >
            <option value="">Choose an event</option>
            {events.map(ev => (
              <option key={ev.event_id} value={ev.event_id}>
                {ev.title}
              </option>
            ))}
          </select>
        </FormField>
      </div>

      {budgetInfo && (
        <div className="stats-grid" style={{ marginBottom: 20 }}>
          <div className="stat-card" style={{ minHeight: 100 }}>
            <div className="stat-label">Approved Budget</div>
            <div className="stat-value">
              PKR {Number(budgetInfo.budget?.approved_amount ?? 0).toLocaleString()}
            </div>
          </div>
          <div className="stat-card" style={{ minHeight: 100 }}>
            <div className="stat-label">Approved Expenses</div>
            <div className="stat-value">
              PKR {Number(budgetInfo.approved_expenses ?? 0).toLocaleString()}
            </div>
          </div>
          <div className="stat-card" style={{ minHeight: 100 }}>
            <div className="stat-label">Pending Expenses</div>
            <div className="stat-value">
              PKR {Number(budgetInfo.pending_expenses ?? 0).toLocaleString()}
            </div>
          </div>
          <div className="stat-card" style={{ minHeight: 100 }}>
            <div className="stat-label">Remaining Budget</div>
            <div className="stat-value">
              PKR {Number(budgetInfo.remaining_budget ?? 0).toLocaleString()}
            </div>
          </div>
        </div>
      )}

      {selectedEventId && (
        <div style={{ display: 'grid', gap: 24 }}>
          <form onSubmit={handleSaveBudget} className="modal-form-grid">
            <FormField label="Approved budget (PKR)">
              <input
                type="number"
                min={0}
                step="0.01"
                value={budgetAmount}
                onChange={e => setBudgetAmount(e.target.value)}
                required
              />
            </FormField>
            <FormField label="Budget notes">
              <input
                value={budgetNotes}
                onChange={e => setBudgetNotes(e.target.value)}
                placeholder="Optional notes"
              />
            </FormField>
            <div>
              <button type="submit" className="primary-button">Save Budget</button>
            </div>
          </form>

          <form onSubmit={handleAddExpense} className="modal-form-grid">
            <FormField label="Expense title">
              <input
                value={expenseForm.expense_title}
                onChange={e => setExpenseForm({ ...expenseForm, expense_title: e.target.value })}
                placeholder="e.g. Sound system rental"
                required
              />
            </FormField>
            <FormField label="Amount (PKR)">
              <input
                type="number"
                min={0}
                step="0.01"
                value={expenseForm.amount}
                onChange={e => setExpenseForm({ ...expenseForm, amount: e.target.value })}
                required
              />
            </FormField>
            <FormField label="Expense date">
              <input
                type="date"
                value={expenseForm.expense_date}
                onChange={e => setExpenseForm({ ...expenseForm, expense_date: e.target.value })}
                required
              />
            </FormField>
            <FormField label="Receipt reference">
              <input
                value={expenseForm.receipt_reference}
                onChange={e => setExpenseForm({ ...expenseForm, receipt_reference: e.target.value })}
                placeholder="Optional invoice/receipt #"
              />
            </FormField>
            <div>
              <button type="submit" className="primary-button">
                <Plus size={15} /> Record Expense
              </button>
            </div>
          </form>

          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Amount</th>
                  <th>Date</th>
                  <th>Receipt</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {expenses.map(ex => (
                  <tr key={ex.expense_id}>
                    <td><strong>{ex.expense_title}</strong></td>
                    <td>PKR {Number(ex.amount).toLocaleString()}</td>
                    <td>{formatDate(ex.expense_date)}</td>
                    <td>{ex.receipt_reference || '—'}</td>
                    <td>
                      <span className={`status ${(ex.approval_status || '').toLowerCase()}`}>
                        {ex.approval_status}
                      </span>
                    </td>
                    <td>
                      {ex.approval_status === 'PENDING' && (
                        <div className="table-actions">
                          <button onClick={() => handleApproval(ex.expense_id, 'APPROVED')}>
                            Approve
                          </button>
                          <button
                            className="danger-text"
                            onClick={() => handleApproval(ex.expense_id, 'REJECTED')}
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
                {expenses.length === 0 && (
                  <tr>
                    <td colSpan="6" style={{ textAlign: 'center', padding: 24 }}>
                      No expenses recorded for this event.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}

export function AuditLogsView() {
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const data = await getAuditLogs(100)
      setLogs(getList(data, 'logs'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    getAuditLogs(100)
      .then(data => {
        if (active) setLogs(getList(data, 'logs'))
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

  return (
    <section className="panel" style={{ padding: 24 }}>
      <div className="panel-heading" style={{ marginBottom: 18 }}>
        <div>
          <h3><ScrollText size={16} style={{ verticalAlign: 'middle' }} /> System Audit Logs</h3>
          <p>Trace security, approval, and management actions across SSEMS.</p>
        </div>
        <button className="secondary-button" onClick={refresh} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {error && <MessageBox type="error">{error}</MessageBox>}

      {loading ? (
        <p style={{ padding: 20 }}>Loading audit logs...</p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Actor</th>
                <th>Action</th>
                <th>Entity</th>
                <th>Entity ID</th>
              </tr>
            </thead>
            <tbody>
              {logs.map(l => (
                <tr key={l.audit_id}>
                  <td>{formatDate(l.created_at)}</td>
                  <td>
                    <strong>{l.actor_name || 'System'}</strong>
                    <span className="table-subtext">{l.actor_email || '—'}</span>
                  </td>
                  <td><code>{l.action}</code></td>
                  <td>{l.entity_name}</td>
                  <td>{l.entity_id ?? '—'}</td>
                </tr>
              ))}
              {logs.length === 0 && (
                <tr>
                  <td colSpan="5" style={{ textAlign: 'center', padding: 24 }}>
                    No audit records yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function SettingsView({ user }) {
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function handlePasswordSubmit(e) {
    e.preventDefault()
    setSaving(true)
    setError('')
    setMessage('')
    try {
      await changePassword(currentPassword, newPassword)
      setMessage('Password updated successfully.')
      setCurrentPassword('')
      setNewPassword('')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div style={{ display: 'grid', gap: 20 }}>
      <section className="panel" style={{ padding: 24 }}>
        <h3>Account Profile</h3>
        <p style={{ color: '#8d91a4', fontSize: 12 }}>
          Signed in as <strong>{user?.full_name}</strong> ({user?.email}) — Role:{' '}
          <strong>{user?.role}</strong>
        </p>
        {user?.student_profile && (
          <p style={{ color: '#64748b', fontSize: 12 }}>
            Roll No: <strong>{user.student_profile.roll_number}</strong> · Department:{' '}
            <strong>{user.student_profile.department}</strong>
          </p>
        )}
      </section>

      <section className="panel" style={{ padding: 24, maxWidth: 520 }}>
        <div className="panel-heading" style={{ marginBottom: 16 }}>
          <div>
            <h3><Lock size={16} style={{ verticalAlign: 'middle' }} /> Change Password</h3>
            <p>Update your account password.</p>
          </div>
        </div>
        {message && <MessageBox type="success">{message}</MessageBox>}
        {error && <MessageBox type="error">{error}</MessageBox>}
        <form onSubmit={handlePasswordSubmit} style={{ display: 'grid', gap: 14 }}>
          <FormField label="Current password">
            <input
              className="auth-input"
              type="password"
              value={currentPassword}
              onChange={e => setCurrentPassword(e.target.value)}
              required
            />
          </FormField>
          <FormField label="New password (min 8 chars)">
            <input
              className="auth-input"
              type="password"
              minLength={8}
              value={newPassword}
              onChange={e => setNewPassword(e.target.value)}
              required
            />
          </FormField>
          <div>
            <button type="submit" className="primary-button" disabled={saving}>
              {saving ? 'Updating...' : 'Update Password'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

export function HelpView({ user }) {
  return (
    <section className="panel" style={{ padding: 28 }}>
      <div className="panel-heading">
        <div>
          <h3><HelpCircle size={18} style={{ verticalAlign: 'middle' }} /> SSEMS Quick Guide</h3>
          <p>Role-based workflow guide for {user?.role || 'your account'}.</p>
        </div>
      </div>
      <div style={{ display: 'grid', gap: 14, fontSize: 13, color: '#454a60', lineHeight: 1.6 }}>
        <div>
          <strong>Students:</strong> Browse published events under <em>Events</em>, click <em>Register</em> to reserve a spot or join the waitlist, manage cancellations and submit feedback under <em>My Registrations</em>, and apply to societies under <em>Societies</em>.
        </div>
        <div>
          <strong>Event Team:</strong> View your assigned events and update task progress under <em>My Tasks</em>, and mark participant attendance for assigned events under <em>Attendance</em>.
        </div>
        <div>
          <strong>Society Presidents:</strong> Create and publish events for your assigned society, approve/reject society members, assign Event Team roles and tasks, allocate resources, and track budgets/expenses.
        </div>
        <div>
          <strong>Administrators:</strong> Verify pending student registrations under <em>Users &amp; Approvals</em>, manage societies, venues, categories, resources, global reports, and review <em>Audit Logs</em>.
        </div>
      </div>
    </section>
  )
}
