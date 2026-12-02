const API_BASE =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1'

async function apiRequest(endpoint, options = {}) {
  const token = sessionStorage.getItem('ssems_token')

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    if (response.status === 401) {
      sessionStorage.removeItem('ssems_token')
    }

    const detail = Array.isArray(data.detail)
      ? data.detail.map(item => item.msg || JSON.stringify(item)).join(', ')
      : data.detail

    throw new Error(
      typeof detail === 'string' && detail
        ? detail
        : 'Request failed. Please try again.'
    )
  }

  return data
}

// AUTH
export async function login(email, password) {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || 'Login failed')
  }

  sessionStorage.setItem('ssems_token', data.access_token)
  return data
}

export async function registerStudent(payload) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getMe() {
  return apiRequest('/auth/me')
}

export async function changePassword(currentPassword, newPassword) {
  return apiRequest('/auth/change-password', {
    method: 'POST',
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  })
}

export function logout() {
  sessionStorage.removeItem('ssems_token')
}

// DASHBOARD
export async function getDashboard() {
  return apiRequest('/reports/dashboard')
}

// ADMIN USERS & APPROVALS
export async function getPendingUsers() {
  return apiRequest('/admin/users/pending')
}

export async function getUsers(search = '', status = '') {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (status) params.set('status', status)
  const q = params.toString()
  return apiRequest(`/admin/users${q ? `?${q}` : ''}`)
}

export async function verifyUser(userId) {
  return apiRequest(`/admin/users/${userId}/verify`, { method: 'PATCH' })
}

export async function rejectUser(userId) {
  return apiRequest(`/admin/users/${userId}/reject`, { method: 'PATCH' })
}

export async function updateUserStatus(userId, accountStatus) {
  return apiRequest(`/admin/users/${userId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ account_status: accountStatus }),
  })
}

// EVENTS
export async function getEvents(search = '', status = '') {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (status) params.set('status', status)
  const query = params.toString()
  return apiRequest(`/events${query ? `?${query}` : ''}`)
}

export async function getEventOptions() {
  return apiRequest('/events/options')
}

export async function createEvent(eventData) {
  return apiRequest('/events', {
    method: 'POST',
    body: JSON.stringify(eventData),
  })
}

export async function updateEvent(eventId, eventData) {
  return apiRequest(`/events/${eventId}`, {
    method: 'PUT',
    body: JSON.stringify(eventData),
  })
}

export async function updateEventStatus(eventId, status) {
  return apiRequest(`/events/${eventId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}

// SOCIETIES
export async function getSocieties(search = '', status = '') {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (status) params.set('status', status)
  const query = params.toString()
  return apiRequest(`/societies${query ? `?${query}` : ''}`)
}

export async function createSociety(societyData) {
  return apiRequest('/societies', {
    method: 'POST',
    body: JSON.stringify(societyData),
  })
}

export async function updateSociety(societyId, societyData) {
  return apiRequest(`/societies/${societyId}`, {
    method: 'PUT',
    body: JSON.stringify(societyData),
  })
}

export async function updateSocietyStatus(societyId, status) {
  return apiRequest(`/societies/${societyId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}

// MEMBERS & STUDENT MEMBERSHIPS
export async function getMembers(societyId, search = '', status = '') {
  const params = new URLSearchParams({
    society_id: societyId,
    search,
    status,
  })
  return apiRequest(`/members?${params.toString()}`)
}

export async function getMemberDetails(membershipId) {
  return apiRequest(`/members/${membershipId}`)
}

export async function updateMembershipStatus(membershipId, membershipStatus) {
  return apiRequest(`/members/${membershipId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ membership_status: membershipStatus }),
  })
}

export async function assignMemberRole(membershipId, roleName) {
  return apiRequest(`/members/${membershipId}/role`, {
    method: 'PATCH',
    body: JSON.stringify({ role_name: roleName }),
  })
}

export async function revokeMemberRole(membershipId, roleName) {
  const params = new URLSearchParams({ role_name: roleName })
  return apiRequest(`/members/${membershipId}/role?${params.toString()}`, {
    method: 'DELETE',
  })
}

export async function getMyMemberships() {
  return apiRequest('/members/my')
}

export async function applyToSociety(societyId) {
  return apiRequest('/members/apply', {
    method: 'POST',
    body: JSON.stringify({ society_id: societyId }),
  })
}

export async function leaveSociety(membershipId) {
  return apiRequest(`/members/${membershipId}/leave`, { method: 'PATCH' })
}

// POSITIONS
export async function getPositions(societyId) {
  return apiRequest(`/positions?society_id=${societyId}`)
}

export async function createPosition(payload) {
  return apiRequest('/positions', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function deletePosition(positionId) {
  return apiRequest(`/positions/${positionId}`, { method: 'DELETE' })
}

// RESOURCES & ALLOCATIONS
export async function getResources(search = '', status = '') {
  const params = new URLSearchParams({ search, status })
  return apiRequest(`/resources?${params.toString()}`)
}

export async function createResource(resourceData) {
  return apiRequest('/resources', {
    method: 'POST',
    body: JSON.stringify(resourceData),
  })
}

export async function updateResource(resourceId, resourceData) {
  return apiRequest(`/resources/${resourceId}`, {
    method: 'PUT',
    body: JSON.stringify(resourceData),
  })
}

export async function getAllocations(eventId = '', resourceId = '', status = '') {
  const params = new URLSearchParams()
  if (eventId) params.set('event_id', eventId)
  if (resourceId) params.set('resource_id', resourceId)
  if (status) params.set('status', status)
  return apiRequest(`/resources/allocations/list?${params.toString()}`)
}

export async function createAllocation(allocationData) {
  return apiRequest('/resources/allocations', {
    method: 'POST',
    body: JSON.stringify(allocationData),
  })
}

export async function updateAllocationStatus(allocationId, status) {
  return apiRequest(`/resources/allocations/${allocationId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ allocation_status: status }),
  })
}

// REPORTS
export async function getReportSummary() {
  return apiRequest('/reports/summary')
}

export async function getEventReports(societyId = '') {
  const params = new URLSearchParams()
  if (societyId) params.set('society_id', societyId)
  return apiRequest(`/reports/events?${params.toString()}`)
}

export async function getSocietyReports() {
  return apiRequest('/reports/societies')
}

export async function getMonthlyRegistrations() {
  return apiRequest('/reports/monthly-registrations')
}

// REGISTRATIONS & ATTENDANCE
export async function registerForEvent(eventId) {
  return apiRequest(`/registrations/events/${eventId}/register`, {
    method: 'POST',
  })
}

export async function getRegistrations(eventId = '', status = '') {
  const params = new URLSearchParams()
  if (eventId) params.set('event_id', eventId)
  if (status) params.set('status', status)
  return apiRequest(`/registrations/?${params.toString()}`)
}

export async function getMyRegistrations() {
  return apiRequest('/registrations/my')
}

export async function cancelRegistration(registrationId) {
  return apiRequest(`/registrations/${registrationId}/cancel`, {
    method: 'PATCH',
  })
}

export async function getEventAttendance(eventId) {
  return apiRequest(`/registrations/events/${eventId}/attendance`)
}

export async function markAttendance(registrationId, attendanceData) {
  return apiRequest(`/registrations/attendance/${registrationId}`, {
    method: 'PUT',
    body: JSON.stringify(attendanceData),
  })
}

// VENUES & CATEGORIES
export async function getVenues() {
  return apiRequest('/venues')
}

export async function createVenue(payload) {
  return apiRequest('/venues', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function updateVenue(venueId, payload) {
  return apiRequest(`/venues/${venueId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export async function getCategories() {
  return apiRequest('/categories')
}

export async function createCategory(payload) {
  return apiRequest('/categories', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function deleteCategory(categoryId) {
  return apiRequest(`/categories/${categoryId}`, { method: 'DELETE' })
}

// EVENT TEAM TASKS
export async function getMyTeamTasks() {
  return apiRequest('/event-team/my')
}

export async function getEventTeam(eventId) {
  return apiRequest(`/event-team/events/${eventId}`)
}

export async function createEventTask(eventId, payload) {
  return apiRequest(`/event-team/events/${eventId}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function updateTaskStatus(assignmentId, assignmentStatus) {
  return apiRequest(`/event-team/${assignmentId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ assignment_status: assignmentStatus }),
  })
}

export async function deleteEventTask(assignmentId) {
  return apiRequest(`/event-team/${assignmentId}`, { method: 'DELETE' })
}

// FINANCE (BUDGETS & EXPENSES)
export async function getEventBudget(eventId) {
  return apiRequest(`/finance/events/${eventId}/budget`)
}

export async function saveEventBudget(eventId, payload) {
  return apiRequest(`/finance/events/${eventId}/budget`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export async function getExpenses(eventId = '', approvalStatus = '') {
  const params = new URLSearchParams()
  if (eventId) params.set('event_id', eventId)
  if (approvalStatus) params.set('approval_status', approvalStatus)
  const q = params.toString()
  return apiRequest(`/finance/expenses${q ? `?${q}` : ''}`)
}

export async function createExpense(payload) {
  return apiRequest('/finance/expenses', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function approveExpense(expenseId, approvalStatus) {
  return apiRequest(`/finance/expenses/${expenseId}/approval`, {
    method: 'PATCH',
    body: JSON.stringify({ approval_status: approvalStatus }),
  })
}

// FEEDBACK
export async function getEventFeedback(eventId) {
  return apiRequest(`/feedback/events/${eventId}`)
}

export async function submitEventFeedback(eventId, payload) {
  return apiRequest(`/feedback/events/${eventId}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// GUESTS
export async function getGuests() {
  return apiRequest('/guests')
}

export async function createGuest(payload) {
  return apiRequest('/guests', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getEventGuests(eventId) {
  return apiRequest(`/guests/events/${eventId}`)
}

export async function inviteEventGuest(eventId, payload) {
  return apiRequest(`/guests/events/${eventId}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function updateEventGuest(eventGuestId, payload) {
  return apiRequest(`/guests/event-guests/${eventGuestId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export async function removeEventGuest(eventGuestId) {
  return apiRequest(`/guests/event-guests/${eventGuestId}`, {
    method: 'DELETE',
  })
}

// NOTIFICATIONS
export async function getNotifications() {
  return apiRequest('/notifications')
}

export async function markNotificationRead(notificationId) {
  return apiRequest(`/notifications/${notificationId}/read`, { method: 'PATCH' })
}

export async function markAllNotificationsRead() {
  return apiRequest('/notifications/read-all', { method: 'PATCH' })
}

// AUDIT LOGS
export async function getAuditLogs(limit = 100) {
  return apiRequest(`/audit?limit=${limit}`)
}
