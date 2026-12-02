import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  LayoutDashboard,
  CalendarDays,
  Users,
  Building2,
  BarChart3,
  Settings,
  Search,
  Bell,
  Plus,
  ArrowUpRight,
  ArrowRight,
  Clock3,
  MapPin,
  CheckCircle2,
  Menu,
  X,
  CalendarCheck,
  UserCheck,
  Ticket,
  Sparkles,
  LogOut,
  Pencil,
  RefreshCw,
  Filter,
  Mail,
  Power,
  Eye,
  ShieldCheck,
  Package,
  Wallet,
  ScrollText,
  ClipboardList,
  Briefcase,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'

import {
  getMe,
  getDashboard,
  logout,
  getEvents,
  getEventOptions,
  createEvent,
  updateEvent,
  updateEventStatus,
  getSocieties,
  createSociety,
  updateSociety,
  updateSocietyStatus,
  getMembers,
  getMemberDetails,
  updateMembershipStatus,
  assignMemberRole,
  revokeMemberRole,
  applyToSociety,
  getPositions,
  createPosition,
  deletePosition,
  getResources,
  createResource,
  updateResource,
  getAllocations,
  createAllocation,
  updateAllocationStatus,
  getReportSummary,
  getEventReports,
  getSocietyReports,
  getMonthlyRegistrations,
  getRegistrations,
  registerForEvent,
  getEventAttendance,
  markAttendance,
  getNotifications,
  markNotificationRead,
  markAllNotificationsRead,
} from './api'
import {
  formatDate,
  formatDateTime,
  formatTime,
  getInitials,
  getList,
  hasPerm,
} from './utils'
import { DetailRow, FormField, MessageBox, StatCard } from './components/UI'
import { AuthScreen } from './components/AuthViews'
import { SsemsLogo } from './components/SsemsLogo'
import {
  MyRegistrationsView,
  MySocietiesView,
  MyTasksView,
} from './components/StudentViews'
import {
  ApprovalsAndUsersView,
  AuditLogsView,
  FinanceView,
  HelpView,
  SettingsView,
  VenuesAndCategoriesView,
} from './components/OperationsViews'
import { EventOperationsModal } from './components/EventOperationsModal'

import './index.css'
import './App.css'

const emptyEventForm = {
  society_id: '',
  category_id: '',
  venue_id: '',
  title: '',
  description: '',
  start_datetime: '',
  end_datetime: '',
  registration_deadline: '',
  capacity: 100,
  status: 'DRAFT',
}

const emptySocietyForm = {
  society_name: '',
  description: '',
  contact_email: '',
  status: 'ACTIVE',
}

function App() {
  const [active, setActive] = useState('Overview')
  const [menuOpen, setMenuOpen] = useState(false)
  const [tabletExpanded, setTabletExpanded] = useState(false)
  const [mobileSearchOpen, setMobileSearchOpen] = useState(false)
  const [search, setSearch] = useState('')
  const searchInputRef = useRef(null)
  const mobileMenuBtnRef = useRef(null)

  const [token, setToken] = useState(sessionStorage.getItem('ssems_token'))
  const [currentUser, setCurrentUser] = useState(null)
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // NOTIFICATIONS
  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifOpen, setNotifOpen] = useState(false)

  // EVENTS STATE
  const [eventList, setEventList] = useState([])
  const [eventOptions, setEventOptions] = useState({
    societies: [],
    categories: [],
    venues: [],
  })
  const [eventSearch, setEventSearch] = useState('')
  const [eventStatusFilter, setEventStatusFilter] = useState('')
  const [eventsLoading, setEventsLoading] = useState(false)
  const [eventsError, setEventsError] = useState('')
  const [eventMessage, setEventMessage] = useState('')
  const [eventModalError, setEventModalError] = useState('')
  const [showEventForm, setShowEventForm] = useState(false)
  const [editingEvent, setEditingEvent] = useState(null)
  const [eventForm, setEventForm] = useState(emptyEventForm)
  const [savingEvent, setSavingEvent] = useState(false)
  const [opsEvent, setOpsEvent] = useState(null)

  // SOCIETIES STATE
  const [societyList, setSocietyList] = useState([])
  const [societySearch, setSocietySearch] = useState('')
  const [societyStatusFilter, setSocietyStatusFilter] = useState('')
  const [societiesLoading, setSocietiesLoading] = useState(false)
  const [societiesError, setSocietiesError] = useState('')
  const [societyMessage, setSocietyMessage] = useState('')
  const [societyModalError, setSocietyModalError] = useState('')
  const [showSocietyForm, setShowSocietyForm] = useState(false)
  const [editingSociety, setEditingSociety] = useState(null)
  const [societyForm, setSocietyForm] = useState(emptySocietyForm)
  const [savingSociety, setSavingSociety] = useState(false)

  // MEMBERS & POSITIONS STATE
  const [memberList, setMemberList] = useState([])
  const [positionsList, setPositionsList] = useState([])
  const [selectedSocietyId, setSelectedSocietyId] = useState('')
  const [memberSearch, setMemberSearch] = useState('')
  const [memberStatusFilter, setMemberStatusFilter] = useState('')
  const [membersLoading, setMembersLoading] = useState(false)
  const [membersError, setMembersError] = useState('')
  const [memberMessage, setMemberMessage] = useState('')
  const [selectedMember, setSelectedMember] = useState(null)
  const [memberDetailsLoading, setMemberDetailsLoading] = useState(false)
  const [positionForm, setPositionForm] = useState({
    user_id: '',
    position_title: '',
    start_date: new Date().toISOString().slice(0, 10),
  })

  // REGISTRATIONS STATE
  const [registrationList, setRegistrationList] = useState([])
  const [registrationEventOptions, setRegistrationEventOptions] = useState([])
  const [registrationEventFilter, setRegistrationEventFilter] = useState('')
  const [registrationStatusFilter, setRegistrationStatusFilter] = useState('')
  const [registrationsLoading, setRegistrationsLoading] = useState(false)
  const [registrationsError, setRegistrationsError] = useState('')

  // ATTENDANCE STATE
  const [attendanceEventList, setAttendanceEventList] = useState([])
  const [selectedAttendanceEventId, setSelectedAttendanceEventId] = useState('')
  const [attendanceList, setAttendanceList] = useState([])
  const [attendanceDrafts, setAttendanceDrafts] = useState({})
  const [attendanceLoading, setAttendanceLoading] = useState(false)
  const [attendanceSavingId, setAttendanceSavingId] = useState(null)
  const [attendanceError, setAttendanceError] = useState('')
  const [attendanceMessage, setAttendanceMessage] = useState('')

  // RESOURCES STATE
  const [resourceList, setResourceList] = useState([])
  const [resourceSearch, setResourceSearch] = useState('')
  const [resourceStatusFilter, setResourceStatusFilter] = useState('')
  const [resourcesLoading, setResourcesLoading] = useState(false)
  const [resourcesError, setResourcesError] = useState('')
  const [resourceMessage, setResourceMessage] = useState('')
  const [resourceModalError, setResourceModalError] = useState('')
  const [allocationModalError, setAllocationModalError] = useState('')
  const [savingResource, setSavingResource] = useState(false)
  const [savingAllocation, setSavingAllocation] = useState(false)
  const [showResourceModal, setShowResourceModal] = useState(false)
  const [editingResource, setEditingResource] = useState(null)
  const [resourceForm, setResourceForm] = useState({
    resource_name: '',
    resource_type: '',
    quantity_total: 1,
    quantity_available: 1,
    resource_status: 'AVAILABLE',
  })
  const [allocationList, setAllocationList] = useState([])
  const [allocationsLoading, setAllocationsLoading] = useState(false)
  const [showAllocationModal, setShowAllocationModal] = useState(false)
  const [allocationForm, setAllocationForm] = useState({
    resource_id: '',
    event_id: '',
    quantity: 1,
    allocation_start: '',
    allocation_end: '',
  })

  // REPORTS STATE
  const [reportSummary, setReportSummary] = useState(null)
  const [eventReports, setEventReports] = useState([])
  const [societyReports, setSocietyReports] = useState([])
  const [monthlyRegistrations, setMonthlyRegistrations] = useState([])
  const [reportsLoading, setReportsLoading] = useState(false)
  const [reportsError, setReportsError] = useState('')

  const handleLogout = useCallback(() => {
    logout()
    setToken(null)
    setCurrentUser(null)
    setDashboard(null)
    setActive('Overview')
    setSearch('')
    setNotifications([])
    setUnreadCount(0)
    setNotifOpen(false)
    setEventList([])
    setSocietyList([])
    setMemberList([])
    setPositionsList([])
    setSelectedSocietyId('')
    setSelectedMember(null)
    setRegistrationList([])
    setAttendanceList([])
    setResourceList([])
    setAllocationList([])
    setReportSummary(null)
    setEventReports([])
    setSocietyReports([])
    setMonthlyRegistrations([])
    setError('')
  }, [])

  // Ctrl+K shortcut for global search + Escape closes drawers/menus
  useEffect(() => {
    function onKeyDown(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setMobileSearchOpen(true)
        setTimeout(() => searchInputRef.current?.focus(), 0)
      } else if (e.key === 'Escape') {
        if (menuOpen) {
          setMenuOpen(false)
          mobileMenuBtnRef.current?.focus()
        }
        if (tabletExpanded) setTabletExpanded(false)
        if (notifOpen) setNotifOpen(false)
        if (mobileSearchOpen) setMobileSearchOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [menuOpen, tabletExpanded, notifOpen, mobileSearchOpen])

  // Prevent background scroll when mobile drawer is open
  useEffect(() => {
    document.body.style.overflow = menuOpen ? 'hidden' : ''
    return () => {
      document.body.style.overflow = ''
    }
  }, [menuOpen])

  const loadNotifications = useCallback(async () => {
    try {
      const data = await getNotifications()
      setNotifications(getList(data, 'notifications'))
      setUnreadCount(data.unread_count || 0)
    } catch {
      // ignore background notification errors
    }
  }, [])

  // BOOTSTRAP USER, DASHBOARD & NOTIFICATIONS
  useEffect(() => {
    if (!token) return
    let mounted = true

    Promise.all([getMe(), getDashboard(), getNotifications()])
      .then(([me, dash, notifData]) => {
        if (!mounted) return
        setCurrentUser(me)
        setDashboard(dash)
        setNotifications(getList(notifData, 'notifications'))
        setUnreadCount(notifData.unread_count || 0)
        setError('')
      })
      .catch(err => {
        if (!mounted) return
        setError(err.message)
        handleLogout()
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })

    return () => {
      mounted = false
    }
  }, [token, handleLogout])

  const loadEvents = useCallback(async () => {
    setEventsLoading(true)
    setEventsError('')
    try {
      const data = await getEvents(eventSearch || search, eventStatusFilter)
      setEventList(getList(data, 'events'))
    } catch (err) {
      setEventsError(err.message)
    } finally {
      setEventsLoading(false)
    }
  }, [eventSearch, search, eventStatusFilter])

  const loadEventOptions = useCallback(async () => {
    if (!hasPerm(currentUser, 'EVENT_CREATE')) return
    try {
      const data = await getEventOptions()
      setEventOptions({
        societies: getList(data?.societies || data, 'societies'),
        categories: getList(data?.categories || data, 'categories'),
        venues: getList(data?.venues || data, 'venues'),
      })
    } catch (err) {
      setEventsError(err.message)
    }
  }, [currentUser])

  const loadSocieties = useCallback(async () => {
    setSocietiesLoading(true)
    setSocietiesError('')
    try {
      const data = await getSocieties(societySearch || search, societyStatusFilter)
      const societies = getList(data, 'societies')
      setSocietyList(societies)

      setSelectedSocietyId(prev => {
        if (prev) return prev
        if (societies.length === 0) return ''
        const presIds = currentUser?.president_society_ids || []
        const presSoc = societies.find(s => presIds.includes(s.society_id))
        const firstActive = societies.find(s => s.status === 'ACTIVE')
        return String((presSoc || firstActive || societies[0]).society_id)
      })
    } catch (err) {
      setSocietiesError(err.message)
    } finally {
      setSocietiesLoading(false)
    }
  }, [societySearch, search, societyStatusFilter, currentUser])

  const loadMembers = useCallback(async () => {
    if (!selectedSocietyId) return
    setMembersLoading(true)
    setMembersError('')
    try {
      const [mData, pData] = await Promise.all([
        getMembers(selectedSocietyId, memberSearch || search, memberStatusFilter),
        getPositions(selectedSocietyId),
      ])
      setMemberList(getList(mData, 'members'))
      setPositionsList(getList(pData, 'positions'))
    } catch (err) {
      setMembersError(err.message)
    } finally {
      setMembersLoading(false)
    }
  }, [selectedSocietyId, memberSearch, search, memberStatusFilter])

  const loadResources = useCallback(async () => {
    setResourcesLoading(true)
    setResourcesError('')
    try {
      const data = await getResources(resourceSearch || search, resourceStatusFilter)
      setResourceList(data.resources || [])
    } catch (err) {
      setResourcesError(err.message || 'Failed to load resources')
    } finally {
      setResourcesLoading(false)
    }
  }, [resourceSearch, search, resourceStatusFilter])

  const loadResourceAllocations = useCallback(async () => {
    setAllocationsLoading(true)
    try {
      const data = await getAllocations()
      setAllocationList(data.allocations || [])
    } catch (err) {
      setResourcesError(err.message || 'Failed to load allocations')
    } finally {
      setAllocationsLoading(false)
    }
  }, [])

  const loadRegistrations = useCallback(async () => {
    setRegistrationsLoading(true)
    setRegistrationsError('')
    try {
      const data = await getRegistrations(registrationEventFilter, registrationStatusFilter)
      setRegistrationList(getList(data, 'registrations'))
    } catch (err) {
      setRegistrationsError(err.message || 'Failed to load registrations')
    } finally {
      setRegistrationsLoading(false)
    }
  }, [registrationEventFilter, registrationStatusFilter])

  const loadRegistrationEventOptions = useCallback(async () => {
    try {
      const data = await getEvents('', '')
      setRegistrationEventOptions(getList(data, 'events'))
    } catch (err) {
      setRegistrationsError(err.message || 'Failed to load event options')
    }
  }, [])

  const loadAttendanceEvents = useCallback(async () => {
    setAttendanceError('')
    try {
      const data = await getEvents('', '')
      const events = getList(data, 'events')
      setAttendanceEventList(events)
      if (events.length > 0) {
        setSelectedAttendanceEventId(previous => {
          const exists = events.some(event => String(event.event_id) === String(previous))
          return exists ? previous : String(events[0].event_id)
        })
      } else {
        setSelectedAttendanceEventId('')
        setAttendanceList([])
      }
    } catch (err) {
      setAttendanceError(err.message || 'Failed to load events')
    }
  }, [])

  const loadEventAttendance = useCallback(async eventId => {
    setAttendanceLoading(true)
    setAttendanceError('')
    try {
      const data = await getEventAttendance(eventId)
      const rows = Array.isArray(data) ? data : data.attendance || []
      setAttendanceList(rows)
      const drafts = {}
      rows.forEach(row => {
        drafts[row.registration_id] = {
          attendance_status: row.attendance_status || '',
          remarks: row.remarks || '',
        }
      })
      setAttendanceDrafts(drafts)
    } catch (err) {
      setAttendanceError(err.message || 'Failed to load attendance')
    } finally {
      setAttendanceLoading(false)
    }
  }, [])

  const loadReports = useCallback(async () => {
    setReportsLoading(true)
    setReportsError('')
    try {
      const [summaryData, eventsData, societiesData, monthlyData] = await Promise.all([
        getReportSummary(),
        getEventReports(),
        getSocietyReports(),
        getMonthlyRegistrations(),
      ])
      setReportSummary(summaryData.summary || null)
      setEventReports(eventsData.events || [])
      setSocietyReports(societiesData.societies || [])
      setMonthlyRegistrations(monthlyData.monthly_registrations || [])
    } catch (err) {
      setReportsError(err.message || 'Failed to load reports')
    } finally {
      setReportsLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Events') return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) {
        loadEvents()
        loadEventOptions()
      }
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadEvents, loadEventOptions])

  useEffect(() => {
    if (!token || !currentUser || !['Societies', 'Members'].includes(active)) return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) loadSocieties()
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadSocieties])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Members' || !selectedSocietyId) return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) loadMembers()
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, selectedSocietyId, loadMembers])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Resources') return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) {
        loadResources()
        loadResourceAllocations()
        loadEvents()
      }
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadResources, loadResourceAllocations, loadEvents])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Reports') return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) loadReports()
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadReports])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Registrations') return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) {
        loadRegistrations()
        loadRegistrationEventOptions()
      }
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadRegistrations, loadRegistrationEventOptions])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Attendance') return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) loadAttendanceEvents()
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, loadAttendanceEvents])

  useEffect(() => {
    if (!token || !currentUser || active !== 'Attendance' || !selectedAttendanceEventId) return
    let cancelled = false
    Promise.resolve().then(() => {
      if (!cancelled) loadEventAttendance(selectedAttendanceEventId)
    })
    return () => {
      cancelled = true
    }
  }, [token, currentUser, active, selectedAttendanceEventId, loadEventAttendance])

  async function refreshDashboard() {
    try {
      const data = await getDashboard()
      setDashboard(data)
    } catch (err) {
      setError(err.message)
    }
  }

  // ROLE-FILTERED NAVIGATION
  const navItems = useMemo(() => {
    const items = [
      { name: 'Overview', icon: LayoutDashboard },
      { name: 'Events', icon: CalendarDays },
      { name: 'Societies', icon: Building2 },
      { name: 'My Registrations', icon: Ticket },
      { name: 'My Societies', icon: Briefcase },
    ]

    if (
      currentUser &&
      ((currentUser.event_team_society_ids || []).length > 0 ||
        (currentUser.president_society_ids || []).length > 0)
    ) {
      items.push({ name: 'My Tasks', icon: ClipboardList })
    }

    if (hasPerm(currentUser, 'MEMBERSHIP_MANAGE')) {
      items.push({ name: 'Members', icon: Users })
    }
    if (hasPerm(currentUser, 'REGISTRATION_VIEW')) {
      items.push({ name: 'Registrations', icon: Ticket })
    }
    if (hasPerm(currentUser, 'ATTENDANCE_MANAGE')) {
      items.push({ name: 'Attendance', icon: UserCheck })
    }
    if (hasPerm(currentUser, 'RESOURCE_MANAGE')) {
      items.push({ name: 'Resources', icon: Package })
    }
    if (hasPerm(currentUser, 'FINANCE_MANAGE')) {
      items.push({ name: 'Finance', icon: Wallet })
    }
    if (
      currentUser?.is_admin ||
      (currentUser?.president_society_ids || []).length > 0
    ) {
      items.push({ name: 'Reports', icon: BarChart3 })
    }
    if (currentUser?.is_admin) {
      items.push({ name: 'Approvals', icon: ShieldCheck })
      items.push({ name: 'Venues', icon: MapPin })
      items.push({ name: 'Audit Logs', icon: ScrollText })
    }

    return items
  }, [currentUser])

  // EVENT HANDLERS
  function openCreateEventForm() {
    setEditingEvent(null)
    setEventForm({
      ...emptyEventForm,
      society_id: eventOptions.societies[0]?.society_id?.toString() || '',
    })
    setEventModalError('')
    setShowEventForm(true)
  }

  function openEditEventForm(event) {
    setEditingEvent(event)
    setEventForm({
      society_id: String(event.society_id ?? ''),
      category_id: String(event.category_id ?? ''),
      venue_id: String(event.venue_id ?? ''),
      title: event.title || '',
      description: event.description || '',
      start_datetime: formatDateTime(event.start_datetime),
      end_datetime: formatDateTime(event.end_datetime),
      registration_deadline: formatDateTime(event.registration_deadline),
      capacity: event.capacity ?? 100,
      status: event.status || 'DRAFT',
    })
    setEventModalError('')
    setShowEventForm(true)
  }

  function handleEventFormChange(e) {
    const { name, value } = e.target
    setEventForm(previous => ({ ...previous, [name]: value }))
  }

  async function handleSaveEvent(e) {
    e.preventDefault()
    setSavingEvent(true)
    setEventModalError('')
    setEventMessage('')

    try {
      const payload = {
        society_id: Number(eventForm.society_id),
        category_id: eventForm.category_id ? Number(eventForm.category_id) : null,
        venue_id: eventForm.venue_id ? Number(eventForm.venue_id) : null,
        title: eventForm.title.trim(),
        description: eventForm.description.trim() || null,
        start_datetime: eventForm.start_datetime,
        end_datetime: eventForm.end_datetime,
        registration_deadline: eventForm.registration_deadline || null,
        capacity: Number(eventForm.capacity),
        status: eventForm.status,
      }

      if (editingEvent) {
        await updateEvent(editingEvent.event_id, payload)
        setEventMessage('Event updated successfully.')
      } else {
        await createEvent(payload)
        setEventMessage('Event created successfully.')
      }

      setShowEventForm(false)
      await loadEvents()
      await refreshDashboard()
    } catch (err) {
      setEventModalError(err.message)
    } finally {
      setSavingEvent(false)
    }
  }

  async function handleEventStatusChange(eventId, status) {
    if (!window.confirm(`Are you sure you want to change this event status to ${status}?`)) {
      return
    }
    setEventsError('')
    setEventMessage('')
    try {
      await updateEventStatus(eventId, status)
      setEventMessage(`Event status changed to ${status}.`)
      await loadEvents()
      await refreshDashboard()
    } catch (err) {
      setEventsError(err.message)
    }
  }

  async function handleStudentRegister(event) {
    setEventsError('')
    setEventMessage('')
    try {
      const res = await registerForEvent(event.event_id)
      setEventMessage(`${event.title}: ${res.message}.`)
      await loadEvents()
      await refreshDashboard()
      await loadNotifications()
    } catch (err) {
      setEventsError(err.message)
    }
  }

  // RESOURCE HANDLERS
  function openCreateResourceForm() {
    setEditingResource(null)
    setResourceForm({
      resource_name: '',
      resource_type: '',
      quantity_total: 1,
      quantity_available: 1,
      resource_status: 'AVAILABLE',
    })
    setResourceModalError('')
    setShowResourceModal(true)
  }

  function openEditResourceForm(resource) {
    setEditingResource(resource)
    setResourceForm({
      resource_name: resource.resource_name || '',
      resource_type: resource.resource_type || '',
      quantity_total: resource.quantity_total ?? 1,
      quantity_available: resource.quantity_available ?? 1,
      resource_status: resource.resource_status || 'AVAILABLE',
    })
    setResourceModalError('')
    setShowResourceModal(true)
  }

  function handleResourceFormChange(e) {
    const { name, value } = e.target
    setResourceForm(previous => ({ ...previous, [name]: value }))
  }

  async function handleSaveResource(e) {
    e.preventDefault()
    setSavingResource(true)
    setResourceModalError('')
    setResourceMessage('')
    try {
      const payload = {
        resource_name: resourceForm.resource_name.trim(),
        resource_type: resourceForm.resource_type.trim() || null,
        quantity_total: Number(resourceForm.quantity_total),
        quantity_available: Number(resourceForm.quantity_available),
        resource_status: resourceForm.resource_status,
      }
      if (editingResource) {
        await updateResource(editingResource.resource_id, payload)
        setResourceMessage('Resource updated successfully.')
      } else {
        await createResource(payload)
        setResourceMessage('Resource created successfully.')
      }
      setShowResourceModal(false)
      await loadResources()
    } catch (err) {
      setResourceModalError(err.message)
    } finally {
      setSavingResource(false)
    }
  }

  function openAllocationForm() {
    setAllocationForm({
      resource_id: '',
      event_id: '',
      quantity: 1,
      allocation_start: '',
      allocation_end: '',
    })
    setAllocationModalError('')
    setShowAllocationModal(true)
  }

  function handleAllocationFormChange(e) {
    const { name, value } = e.target
    setAllocationForm(previous => ({ ...previous, [name]: value }))
  }

  async function handleCreateAllocation(e) {
    e.preventDefault()
    setSavingAllocation(true)
    setAllocationModalError('')
    setResourceMessage('')
    try {
      await createAllocation({
        resource_id: Number(allocationForm.resource_id),
        event_id: Number(allocationForm.event_id),
        quantity: Number(allocationForm.quantity),
        allocation_start: allocationForm.allocation_start,
        allocation_end: allocationForm.allocation_end,
      })
      setResourceMessage('Resource allocated successfully.')
      setShowAllocationModal(false)
      await loadResources()
      await loadResourceAllocations()
    } catch (err) {
      setAllocationModalError(err.message)
    } finally {
      setSavingAllocation(false)
    }
  }

  async function handleAllocationStatusChange(allocationId, status) {
    if (!window.confirm(`Are you sure you want to mark this allocation as ${status}?`)) {
      return
    }
    setResourcesError('')
    setResourceMessage('')
    try {
      await updateAllocationStatus(allocationId, status)
      setResourceMessage(`Allocation marked as ${status}.`)
      await loadResources()
      await loadResourceAllocations()
    } catch (err) {
      setResourcesError(err.message)
    }
  }

  // SOCIETY HANDLERS
  function openCreateSocietyForm() {
    setEditingSociety(null)
    setSocietyForm(emptySocietyForm)
    setSocietyModalError('')
    setShowSocietyForm(true)
  }

  function openEditSocietyForm(society) {
    setEditingSociety(society)
    setSocietyForm({
      society_name: society.society_name || '',
      description: society.description || '',
      contact_email: society.contact_email || '',
      status: society.status || 'ACTIVE',
    })
    setSocietyModalError('')
    setShowSocietyForm(true)
  }

  function handleSocietyFormChange(e) {
    const { name, value } = e.target
    setSocietyForm(previous => ({ ...previous, [name]: value }))
  }

  async function handleSaveSociety(e) {
    e.preventDefault()
    setSavingSociety(true)
    setSocietyModalError('')
    setSocietyMessage('')
    try {
      const payload = {
        society_name: societyForm.society_name.trim(),
        description: societyForm.description.trim() || null,
        contact_email: societyForm.contact_email.trim() || null,
        status: societyForm.status,
      }
      if (editingSociety) {
        await updateSociety(editingSociety.society_id, payload)
        setSocietyMessage('Society updated successfully.')
      } else {
        await createSociety(payload)
        setSocietyMessage('Society created successfully.')
      }
      setShowSocietyForm(false)
      await loadSocieties()
      await refreshDashboard()
    } catch (err) {
      setSocietyModalError(err.message)
    } finally {
      setSavingSociety(false)
    }
  }

  async function handleSocietyStatusChange(society) {
    const newStatus = society.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE'
    if (!window.confirm(`Are you sure you want to ${newStatus.toLowerCase()} ${society.society_name}?`)) {
      return
    }
    setSocietiesError('')
    setSocietyMessage('')
    try {
      await updateSocietyStatus(society.society_id, newStatus)
      setSocietyMessage(`${society.society_name} is now ${newStatus.toLowerCase()}.`)
      await loadSocieties()
      await refreshDashboard()
    } catch (err) {
      setSocietiesError(err.message)
    }
  }

  async function handleApplySociety(society) {
    setSocietiesError('')
    setSocietyMessage('')
    try {
      const res = await applyToSociety(society.society_id)
      setSocietyMessage(res.message)
      await loadSocieties()
    } catch (err) {
      setSocietiesError(err.message)
    }
  }

  // MEMBERS & POSITIONS HANDLERS
  async function handleMemberStatusChange(member, status) {
    const memberName = member.full_name || 'this member'
    if (!window.confirm(`Are you sure you want to ${status.toLowerCase()} ${memberName}'s membership?`)) {
      return
    }
    setMembersError('')
    setMemberMessage('')
    try {
      await updateMembershipStatus(member.membership_id, status)
      setMemberMessage(`Membership ${status.toLowerCase()} successfully.`)
      await loadMembers()
      await refreshDashboard()
    } catch (err) {
      setMembersError(err.message)
    }
  }

  async function handleAssignMemberRole(member, roleName) {
    const memberName = member.full_name || 'This member'
    if (!window.confirm(`Assign ${roleName} role to ${memberName}?`)) return
    setMembersError('')
    setMemberMessage('')
    try {
      await assignMemberRole(member.membership_id, roleName)
      setMemberMessage(`${roleName} role assigned successfully.`)
      await loadMembers()
    } catch (err) {
      setMembersError(err.message)
    }
  }

  async function handleRevokeMemberRole(member, roleName) {
    if (!window.confirm(`Revoke ${roleName} role from ${member.full_name}?`)) return
    setMembersError('')
    setMemberMessage('')
    try {
      await revokeMemberRole(member.membership_id, roleName)
      setMemberMessage(`${roleName} role revoked.`)
      await loadMembers()
    } catch (err) {
      setMembersError(err.message)
    }
  }

  async function handleAddPosition(e) {
    e.preventDefault()
    setMembersError('')
    setMemberMessage('')
    try {
      await createPosition({
        society_id: Number(selectedSocietyId),
        user_id: Number(positionForm.user_id),
        position_title: positionForm.position_title.trim(),
        start_date: positionForm.start_date,
      })
      setPositionForm({
        user_id: '',
        position_title: '',
        start_date: new Date().toISOString().slice(0, 10),
      })
      setMemberMessage('Society position assigned.')
      await loadMembers()
    } catch (err) {
      setMembersError(err.message)
    }
  }

  async function handleDeletePosition(positionId) {
    setMembersError('')
    setMemberMessage('')
    try {
      await deletePosition(positionId)
      setMemberMessage('Society position removed.')
      await loadMembers()
    } catch (err) {
      setMembersError(err.message)
    }
  }

  async function openMemberDetails(member) {
    setMemberDetailsLoading(true)
    setMembersError('')
    try {
      const data = await getMemberDetails(member.membership_id)
      setSelectedMember(data)
    } catch (err) {
      setMembersError(err.message)
    } finally {
      setMemberDetailsLoading(false)
    }
  }

  // ATTENDANCE HANDLERS
  function updateAttendanceDraft(registrationId, field, value) {
    setAttendanceDrafts(previous => ({
      ...previous,
      [registrationId]: {
        ...previous[registrationId],
        [field]: value,
      },
    }))
  }

  async function handleSaveAttendance(registrationId) {
    const draft = attendanceDrafts[registrationId]
    if (!draft?.attendance_status) {
      setAttendanceError('Please select an attendance status first.')
      return
    }
    setAttendanceSavingId(registrationId)
    setAttendanceError('')
    setAttendanceMessage('')
    try {
      await markAttendance(registrationId, {
        attendance_status: draft.attendance_status,
        remarks: draft.remarks?.trim() || null,
      })
      setAttendanceMessage('Attendance saved successfully.')
      await loadEventAttendance(selectedAttendanceEventId)
    } catch (err) {
      setAttendanceError(err.message || 'Failed to save attendance')
    } finally {
      setAttendanceSavingId(null)
    }
  }

  // LOGIN SCREEN
  if (!token) {
    return (
      <AuthScreen
        onAuthenticated={newToken => {
          setLoading(true)
          setToken(newToken)
        }}
      />
    )
  }

  if ((loading || !currentUser) && !dashboard) {
    return (
      <div className="app-shell" style={{ padding: 40 }}>
        Loading workspace...
      </div>
    )
  }

  if (!dashboard) {
    return (
      <div className="app-shell" style={{ padding: 40 }}>
        <p>{error || 'Unable to load dashboard.'}</p>
        <button className="primary-button" onClick={handleLogout}>
          Back to login
        </button>
      </div>
    )
  }

  const stats = dashboard?.stats || {}
  const upcomingEvents = dashboard?.upcoming_events || []
  const filteredDashboardEvents = upcomingEvents.filter(
    event =>
      (event.title || '').toLowerCase().includes(search.toLowerCase()) ||
      (event.society_name || '').toLowerCase().includes(search.toLowerCase())
  )

  const canManageSocietyEvent = event =>
    currentUser?.is_admin ||
    (currentUser?.president_society_ids || []).includes(event.society_id)

  const canOperateEvent = event =>
    canManageSocietyEvent(event) ||
    (currentUser?.event_team_society_ids || []).includes(event.society_id)

  const filteredRegistrations = registrationList.filter(r =>
    !search.trim() ||
    (r.full_name || '').toLowerCase().includes(search.toLowerCase()) ||
    (r.event_title || '').toLowerCase().includes(search.toLowerCase()) ||
    (r.roll_number || '').toLowerCase().includes(search.toLowerCase())
  )

  const firstName = (currentUser?.full_name || 'User').split(/\s+/)[0]
  const userInitials = getInitials(currentUser?.full_name)

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside
        id="ssems-sidebar"
        aria-label="Primary navigation"
        className={`sidebar ${menuOpen ? 'sidebar-open' : ''} ${
          tabletExpanded ? 'tablet-expanded' : ''
        }`}
      >
        <div className="brand">
          <SsemsLogo
            variant="full"
            size={38}
            subtitle="Campus Connect"
            className="sidebar-logo-full"
          />
          <SsemsLogo variant="icon" size={36} className="sidebar-logo-compact" />

          <button
            type="button"
            className="tablet-toggle"
            onClick={() => setTabletExpanded(prev => !prev)}
            aria-label={tabletExpanded ? 'Collapse sidebar' : 'Expand sidebar'}
            aria-expanded={tabletExpanded}
            title={tabletExpanded ? 'Collapse sidebar' : 'Expand sidebar'}
          >
            {tabletExpanded ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}
          </button>

          <button
            type="button"
            className="mobile-close"
            onClick={() => {
              setMenuOpen(false)
              mobileMenuBtnRef.current?.focus()
            }}
            aria-label="Close navigation menu"
          >
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav>
          {navItems.map(item => {
            const Icon = item.icon
            return (
              <button
                type="button"
                key={item.name}
                title={item.name}
                aria-label={item.name}
                className={`nav-item ${active === item.name ? 'active' : ''}`}
                onClick={() => {
                  setActive(item.name)
                  setMenuOpen(false)
                  setTabletExpanded(false)
                }}
              >
                <Icon size={19} />
                <span>{item.name}</span>

                {item.name === 'Events' && eventList.length > 0 && (
                  <small>{eventList.length}</small>
                )}
                {item.name === 'Societies' && societyList.length > 0 && (
                  <small>{societyList.length}</small>
                )}
                {item.name === 'Approvals' && stats.pending_approvals > 0 && (
                  <small>{stats.pending_approvals}</small>
                )}
              </button>
            )
          })}
        </nav>

        <div className="sidebar-divider" />
        <div className="workspace-label">PREFERENCES</div>

        <button
          type="button"
          title="Settings"
          aria-label="Settings"
          className={`nav-item ${active === 'Settings' ? 'active' : ''}`}
          onClick={() => {
            setActive('Settings')
            setMenuOpen(false)
            setTabletExpanded(false)
          }}
        >
          <Settings size={19} />
          <span>Settings</span>
        </button>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon">
              <Sparkles size={18} />
            </div>
            <strong>Need a hand?</strong>
            <p>Explore how SSEMS works for your role.</p>
            <button
              type="button"
              onClick={() => {
                setActive('Help')
                setMenuOpen(false)
                setTabletExpanded(false)
              }}
            >
              Explore guide <ArrowRight size={14} />
            </button>
          </div>

          <div className="profile">
            <div className="avatar avatar-purple" title={`${currentUser?.full_name} (${currentUser?.role})`}>
              {userInitials}
            </div>
            <div className="profile-info">
              <strong>{currentUser?.full_name}</strong>
              <span>{currentUser?.role}</span>
            </div>
            <button
              type="button"
              className="dots-button"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      {(menuOpen || tabletExpanded) && (
        <div
          className="sidebar-backdrop"
          onClick={() => {
            setMenuOpen(false)
            setTabletExpanded(false)
          }}
          aria-hidden="true"
        />
      )}

      {/* MAIN AREA */}
      <main className="main-area">
        <header className="topbar">
          <button
            ref={mobileMenuBtnRef}
            type="button"
            className="mobile-menu"
            onClick={() => setMenuOpen(true)}
            aria-label="Open navigation menu"
            aria-expanded={menuOpen}
            aria-controls="ssems-sidebar"
          >
            <Menu size={22} />
          </button>

          <div className="breadcrumb">
            <span className="breadcrumb-root">Workspace</span>
            <span className="breadcrumb-sep">/</span>
            <strong>{active}</strong>
          </div>

          <div className="topbar-right">
            <label className="search-box">
              <Search size={17} />
              <input
                ref={searchInputRef}
                placeholder={`Search ${active.toLowerCase()}...`}
                value={search}
                onChange={e => setSearch(e.target.value)}
                aria-label={`Search ${active.toLowerCase()}`}
              />
              <kbd>Ctrl K</kbd>
            </label>

            <button
              type="button"
              className="icon-button mobile-search-toggle"
              onClick={() => {
                setMobileSearchOpen(prev => !prev)
                setTimeout(() => searchInputRef.current?.focus(), 50)
              }}
              aria-label="Toggle search"
              aria-expanded={mobileSearchOpen}
            >
              <Search size={19} />
            </button>

            <div className="notif-wrapper">
              <button
                type="button"
                className="icon-button notification"
                onClick={() => {
                  setNotifOpen(prev => !prev)
                  loadNotifications()
                }}
                title="Notifications"
                aria-label="Notifications"
                aria-expanded={notifOpen}
              >
                <Bell size={19} />
                {unreadCount > 0 && <span className="notif-count">{unreadCount}</span>}
              </button>

              {notifOpen && (
                <div className="notif-dropdown" role="region" aria-label="Notifications">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                    <strong style={{ fontSize: 13 }}>Notifications</strong>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        className="text-button"
                        onClick={async () => {
                          await markAllNotificationsRead()
                          await loadNotifications()
                        }}
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  {notifications.length === 0 ? (
                    <p style={{ fontSize: 12, color: '#8d91a4', margin: '12px 0' }}>
                      No notifications yet.
                    </p>
                  ) : (
                    notifications.map(n => (
                      <div
                        key={n.notification_id}
                        className={`notif-item ${n.is_read ? '' : 'unread'}`}
                        onClick={async () => {
                          if (!n.is_read) {
                            await markNotificationRead(n.notification_id)
                            await loadNotifications()
                          }
                        }}
                        style={{ cursor: n.is_read ? 'default' : 'pointer' }}
                      >
                        <strong style={{ fontSize: 12 }}>{n.title}</strong>
                        <span style={{ fontSize: 11, color: '#555b70' }}>{n.message}</span>
                        <small style={{ fontSize: 10, color: '#999eae' }}>
                          {formatDate(n.created_at)}
                        </small>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            <button
              type="button"
              className="top-avatar"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              {userInitials}
            </button>
          </div>
        </header>

        {mobileSearchOpen && (
          <div className="mobile-search-bar">
            <Search size={16} />
            <input
              placeholder={`Search ${active.toLowerCase()}...`}
              value={search}
              onChange={e => setSearch(e.target.value)}
              aria-label={`Search ${active.toLowerCase()}`}
              autoFocus
            />
            {search && (
              <button
                type="button"
                className="icon-button"
                onClick={() => setSearch('')}
                aria-label="Clear search"
              >
                <X size={16} />
              </button>
            )}
          </div>
        )}

        <div className="page-content">
          {/* PAGE HEADER */}
          <section className="welcome-row">
            <div>
              <div className="eyebrow">
                <span className="live-dot" />
                CAMPUS MANAGEMENT · {currentUser?.role?.toUpperCase()}
              </div>

              <h1>
                {active === 'Overview' ? `Welcome back, ${firstName}` : active}
              </h1>

              <p>
                {active === 'Overview'
                  ? "Here's what's happening across your campus today."
                  : `Manage and explore ${active.toLowerCase()} in SSEMS.`}
              </p>
            </div>

            {active === 'Events' && hasPerm(currentUser, 'EVENT_CREATE') && (
              <button className="primary-button" onClick={openCreateEventForm}>
                <Plus size={18} /> Create event
              </button>
            )}
            {active === 'Societies' && currentUser?.is_admin && (
              <button className="primary-button" onClick={openCreateSocietyForm}>
                <Plus size={18} /> Add society
              </button>
            )}
            {active === 'Overview' && (
              <button className="primary-button" onClick={() => setActive('Events')}>
                <CalendarDays size={16} /> Browse events
              </button>
            )}
          </section>

          {/* OVERVIEW */}
          {active === 'Overview' && (
            <>
              <section className="stats-grid">
                <StatCard
                  icon={<CalendarDays />}
                  label={currentUser?.role === 'Student' ? 'Published Events' : 'Total Events'}
                  value={stats.total_events}
                  change="In database"
                  color="purple"
                  onAction={() => setActive('Events')}
                />
                <StatCard
                  icon={<Users />}
                  label={currentUser?.role === 'Student' ? 'My Societies' : 'Total Members'}
                  value={stats.total_members}
                  change="Approved memberships"
                  color="blue"
                  onAction={() =>
                    setActive(hasPerm(currentUser, 'MEMBERSHIP_MANAGE') ? 'Members' : 'My Societies')
                  }
                />
                <StatCard
                  icon={<Building2 />}
                  label={currentUser?.role === 'Student' ? 'Joined Societies' : 'Active Societies'}
                  value={String(stats.active_societies ?? 0).padStart(2, '0')}
                  change="Currently active"
                  color="orange"
                  onAction={() => setActive('Societies')}
                />
                <StatCard
                  icon={<Ticket />}
                  label={currentUser?.role === 'Student' ? 'My Registrations' : 'Registrations'}
                  value={stats.total_registrations}
                  change="Active registrations"
                  color="green"
                  onAction={() =>
                    setActive(
                      hasPerm(currentUser, 'REGISTRATION_VIEW')
                        ? 'Registrations'
                        : 'My Registrations'
                    )
                  }
                />
              </section>

              <section className="content-grid">
                <div className="panel events-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Upcoming events</h3>
                      <p>Keep track of what&apos;s coming up</p>
                    </div>
                    <button className="text-button" onClick={() => setActive('Events')}>
                      View all <ArrowUpRight size={15} />
                    </button>
                  </div>

                  <div className="event-list">
                    {filteredDashboardEvents.map((event, index) => {
                      const eventDate = new Date(event.start_datetime)
                      return (
                        <div className="event-row" key={event.event_id}>
                          <div className={`event-date ${index % 2 === 0 ? 'purple' : 'blue'}`}>
                            <span>
                              {eventDate.toLocaleDateString('en-GB', { month: 'short' })}
                            </span>
                            <strong>
                              {eventDate.toLocaleDateString('en-GB', { day: '2-digit' })}
                            </strong>
                          </div>

                          <div className="event-details">
                            <strong>{event.title}</strong>
                            <span>{event.society_name || 'Society not assigned'}</span>
                            <div className="event-meta">
                              <span>
                                <Clock3 size={13} />
                                {formatTime(event.start_datetime)}
                              </span>
                              <span>
                                <MapPin size={13} />
                                {event.venue_name || 'Venue not listed'}
                              </span>
                            </div>
                          </div>

                          <div className="event-end">
                            <span className={`status ${(event.status || '').toLowerCase()}`}>
                              {event.status}
                            </span>
                            <small>{event.registered || 0} registered</small>
                          </div>
                        </div>
                      )
                    })}

                    {filteredDashboardEvents.length === 0 && (
                      <div className="empty-state">No matching upcoming events found.</div>
                    )}
                  </div>

                  <button className="bottom-link" onClick={() => setActive('Events')}>
                    Explore all events <ArrowRight size={16} />
                  </button>
                </div>

                <div className="panel activity-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Campus activity</h3>
                      <p>Role overview ({currentUser?.role})</p>
                    </div>
                  </div>

                  <div className="quick-stat">
                    <div className="quick-icon purple">
                      <UserCheck size={18} />
                    </div>
                    <div>
                      <strong>{stats.pending_approvals ?? 0}</strong>
                      <span>
                        {currentUser?.role === 'Student' || currentUser?.role === 'Event Team'
                          ? 'Open assigned tasks'
                          : 'Pending approvals'}
                      </span>
                    </div>
                  </div>

                  <div className="quick-stat">
                    <div className="quick-icon blue">
                      <CalendarCheck size={18} />
                    </div>
                    <div>
                      <strong>{upcomingEvents.length}</strong>
                      <span>Upcoming events</span>
                    </div>
                  </div>

                  <div className="quick-stat">
                    <div className="quick-icon green">
                      <CheckCircle2 size={18} />
                    </div>
                    <div>
                      <strong>{stats.total_registrations ?? 0}</strong>
                      <span>Active registrations</span>
                    </div>
                  </div>
                </div>
              </section>
            </>
          )}

          {/* EVENTS */}
          {active === 'Events' && (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading" style={{ marginBottom: 22 }}>
                <div>
                  <h3>Events</h3>
                  <p>Browse and manage campus society events.</p>
                </div>
                <button
                  className="secondary-button"
                  onClick={loadEvents}
                  disabled={eventsLoading}
                >
                  <RefreshCw size={15} /> Refresh
                </button>
              </div>

              {eventMessage && <MessageBox type="success">{eventMessage}</MessageBox>}
              {eventsError && <MessageBox type="error">{eventsError}</MessageBox>}

              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 22 }}>
                <div className="filter-input">
                  <Search size={17} />
                  <input
                    value={eventSearch}
                    onChange={e => setEventSearch(e.target.value)}
                    placeholder="Search events..."
                  />
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Filter size={17} />
                  <select
                    value={eventStatusFilter}
                    onChange={e => setEventStatusFilter(e.target.value)}
                    className="filter-select"
                  >
                    <option value="">All statuses</option>
                    {hasPerm(currentUser, 'EVENT_CREATE') && <option value="DRAFT">Draft</option>}
                    <option value="PUBLISHED">Published</option>
                    {hasPerm(currentUser, 'EVENT_CREATE') && (
                      <option value="CANCELLED">Cancelled</option>
                    )}
                    <option value="COMPLETED">Completed</option>
                  </select>
                </div>
              </div>

              {eventsLoading ? (
                <p style={{ padding: 25 }}>Loading events...</p>
              ) : eventList.length === 0 ? (
                <div className="empty-state" style={{ padding: 40 }}>
                  <CalendarDays size={32} />
                  <h3>No events found</h3>
                  <p>Try adjusting your search or filter settings.</p>
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Event</th>
                        <th>Society &amp; Venue</th>
                        <th>Date &amp; Time</th>
                        <th>Capacity</th>
                        <th>Status</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {eventList.map(event => (
                        <tr key={event.event_id}>
                          <td>
                            <strong>{event.title}</strong>
                            <div className="table-subtext">
                              {event.category_name || 'Uncategorized'}
                            </div>
                          </td>
                          <td>
                            <div>{event.society_name || '—'}</div>
                            <div className="table-subtext">{event.venue_name || 'No venue'}</div>
                          </td>
                          <td>
                            <div>{formatDate(event.start_datetime)}</div>
                            <small>{formatTime(event.start_datetime)}</small>
                          </td>
                          <td>
                            {event.registered ?? 0} / {event.capacity}
                          </td>
                          <td>
                            <span className={`status ${(event.status || '').toLowerCase()}`}>
                              {event.status}
                            </span>
                          </td>
                          <td>
                            <div className="table-actions">
                              {event.status === 'PUBLISHED' && (
                                event.my_registration_status &&
                                event.my_registration_status !== 'CANCELLED' ? (
                                  <span
                                    className={`status ${event.my_registration_status.toLowerCase()}`}
                                  >
                                    {event.my_registration_status}
                                  </span>
                                ) : (
                                  <button onClick={() => handleStudentRegister(event)}>
                                    Register
                                  </button>
                                )
                              )}

                              {canOperateEvent(event) && (
                                <button onClick={() => setOpsEvent(event)}>
                                  Team &amp; Guests
                                </button>
                              )}

                              {canManageSocietyEvent(event) && (
                                <>
                                  <button
                                    className="icon-button"
                                    title="Edit event"
                                    onClick={() => openEditEventForm(event)}
                                  >
                                    <Pencil size={15} />
                                  </button>
                                  {event.status === 'DRAFT' && (
                                    <button
                                      onClick={() =>
                                        handleEventStatusChange(event.event_id, 'PUBLISHED')
                                      }
                                    >
                                      Publish
                                    </button>
                                  )}
                                  {event.status === 'PUBLISHED' && (
                                    <button
                                      className="danger-text"
                                      onClick={() =>
                                        handleEventStatusChange(event.event_id, 'CANCELLED')
                                      }
                                    >
                                      Cancel
                                    </button>
                                  )}
                                  {(event.status === 'PUBLISHED' ||
                                    event.status === 'CANCELLED') && (
                                    <button
                                      onClick={() =>
                                        handleEventStatusChange(event.event_id, 'COMPLETED')
                                      }
                                    >
                                      Complete
                                    </button>
                                  )}
                                </>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="table-footer">Total events displayed: {eventList.length}</div>
            </section>
          )}

          {/* SOCIETIES */}
          {active === 'Societies' && (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading" style={{ marginBottom: 22 }}>
                <div>
                  <h3>Societies</h3>
                  <p>Browse active university societies or manage society profiles.</p>
                </div>
                <button
                  className="secondary-button"
                  onClick={loadSocieties}
                  disabled={societiesLoading}
                >
                  <RefreshCw size={15} /> Refresh
                </button>
              </div>

              {societyMessage && <MessageBox type="success">{societyMessage}</MessageBox>}
              {societiesError && <MessageBox type="error">{societiesError}</MessageBox>}

              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 22 }}>
                <div className="filter-input">
                  <Search size={17} />
                  <input
                    value={societySearch}
                    onChange={e => setSocietySearch(e.target.value)}
                    placeholder="Search societies..."
                  />
                </div>

                {currentUser?.is_admin && (
                  <select
                    value={societyStatusFilter}
                    onChange={e => setSocietyStatusFilter(e.target.value)}
                    className="filter-select"
                  >
                    <option value="">All statuses</option>
                    <option value="ACTIVE">Active</option>
                    <option value="INACTIVE">Inactive</option>
                  </select>
                )}
              </div>

              {societiesLoading ? (
                <p style={{ padding: 25 }}>Loading societies...</p>
              ) : societyList.length === 0 ? (
                <div className="empty-state" style={{ padding: 40 }}>
                  <Building2 size={34} />
                  <h3>No societies found</h3>
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Society</th>
                        <th>Contact Email</th>
                        <th>Members / Events</th>
                        <th>Status</th>
                        <th>My Membership</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {societyList.map(society => (
                        <tr key={society.society_id}>
                          <td>
                            <div className="society-name-cell">
                              <div className="society-table-icon">
                                <Building2 size={18} />
                              </div>
                              <div>
                                <strong>{society.society_name}</strong>
                                <div className="table-subtext">
                                  {society.description || 'No description provided'}
                                </div>
                              </div>
                            </div>
                          </td>
                          <td>
                            {society.contact_email ? (
                              <span className="email-cell">
                                <Mail size={14} /> {society.contact_email}
                              </span>
                            ) : (
                              '—'
                            )}
                          </td>
                          <td>
                            {society.total_members ?? 0} members · {society.total_events ?? 0} events
                          </td>
                          <td>
                            <span className={`status ${society.status?.toLowerCase()}`}>
                              {society.status}
                            </span>
                          </td>
                          <td>
                            {society.my_membership_status ? (
                              <span
                                className={`status ${society.my_membership_status.toLowerCase()}`}
                              >
                                {society.my_membership_status}
                              </span>
                            ) : (
                              'Not joined'
                            )}
                          </td>
                          <td>
                            <div className="table-actions">
                              {society.status === 'ACTIVE' &&
                                (!society.my_membership_status ||
                                  ['REJECTED', 'LEFT'].includes(society.my_membership_status)) && (
                                  <button onClick={() => handleApplySociety(society)}>
                                    Apply to Join
                                  </button>
                                )}

                              {currentUser?.is_admin && (
                                <>
                                  <button
                                    className="icon-button"
                                    title="Edit society"
                                    onClick={() => openEditSocietyForm(society)}
                                  >
                                    <Pencil size={15} />
                                  </button>
                                  <button
                                    className="icon-button"
                                    title={
                                      society.status === 'ACTIVE' ? 'Deactivate' : 'Activate'
                                    }
                                    onClick={() => handleSocietyStatusChange(society)}
                                  >
                                    <Power
                                      size={15}
                                      color={society.status === 'ACTIVE' ? '#dc2626' : '#059669'}
                                    />
                                  </button>
                                </>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="table-footer">
                Total societies displayed: {societyList.length}
              </div>
            </section>
          )}

          {/* STUDENT & EVENT TEAM SELF-SERVICE VIEWS */}
          {active === 'My Registrations' && <MyRegistrationsView globalSearch={search} />}
          {active === 'My Societies' && <MySocietiesView globalSearch={search} />}
          {active === 'My Tasks' && <MyTasksView />}

          {/* MEMBERS & POSITIONS MANAGEMENT */}
          {active === 'Members' && (
            <div style={{ display: 'grid', gap: 20 }}>
              <section className="panel" style={{ padding: 24 }}>
                <div className="panel-heading" style={{ marginBottom: 22 }}>
                  <div>
                    <h3>Members Management</h3>
                    <p>Manage society memberships, approvals and team roles.</p>
                  </div>
                  <button
                    className="secondary-button"
                    onClick={loadMembers}
                    disabled={membersLoading || !selectedSocietyId}
                  >
                    <RefreshCw size={15} /> Refresh
                  </button>
                </div>

                {memberMessage && <MessageBox type="success">{memberMessage}</MessageBox>}
                {membersError && <MessageBox type="error">{membersError}</MessageBox>}

                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 22 }}>
                  <div style={{ minWidth: 220 }}>
                    <label style={{ display: 'block', marginBottom: 7, fontWeight: 600 }}>
                      Select society
                    </label>
                    <select
                      className="filter-select"
                      style={{ width: '100%', minWidth: 220 }}
                      value={selectedSocietyId}
                      onChange={e => setSelectedSocietyId(e.target.value)}
                    >
                      <option value="">Select a society</option>
                      {societyList
                        .filter(
                          s =>
                            currentUser?.is_admin ||
                            (currentUser?.president_society_ids || []).includes(s.society_id)
                        )
                        .map(society => (
                          <option key={society.society_id} value={society.society_id}>
                            {society.society_name}
                          </option>
                        ))}
                    </select>
                  </div>

                  <div style={{ minWidth: 220 }}>
                    <label style={{ display: 'block', marginBottom: 7, fontWeight: 600 }}>
                      Search members
                    </label>
                    <div className="filter-input">
                      <Search size={17} />
                      <input
                        value={memberSearch}
                        onChange={e => setMemberSearch(e.target.value)}
                        placeholder="Name, email or roll number..."
                      />
                    </div>
                  </div>

                  <div>
                    <label style={{ display: 'block', marginBottom: 7, fontWeight: 600 }}>
                      Membership status
                    </label>
                    <select
                      value={memberStatusFilter}
                      onChange={e => setMemberStatusFilter(e.target.value)}
                      className="filter-select"
                    >
                      <option value="">All statuses</option>
                      <option value="PENDING">Pending</option>
                      <option value="APPROVED">Approved</option>
                      <option value="REJECTED">Rejected</option>
                      <option value="LEFT">Left</option>
                    </select>
                  </div>
                </div>

                {membersLoading ? (
                  <p style={{ padding: 25 }}>Loading members...</p>
                ) : !selectedSocietyId ? (
                  <div className="empty-state" style={{ padding: 40 }}>
                    <Building2 size={34} />
                    <h3>Select a society</h3>
                  </div>
                ) : memberList.length === 0 ? (
                  <div className="empty-state" style={{ padding: 40 }}>
                    <Users size={34} />
                    <h3>No members found</h3>
                  </div>
                ) : (
                  <div style={{ overflowX: 'auto' }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Student</th>
                          <th>Roll Number</th>
                          <th>Department</th>
                          <th>Society Role</th>
                          <th>Joined</th>
                          <th>Status</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {memberList.map(member => (
                          <tr key={member.membership_id}>
                            <td>
                              <strong>{member.full_name}</strong>
                              <div className="table-subtext">{member.email}</div>
                            </td>
                            <td>{member.roll_number || '—'}</td>
                            <td>{member.department || '—'}</td>
                            <td>{member.society_roles || 'Member'}</td>
                            <td>{formatDate(member.joined_at)}</td>
                            <td>
                              <span
                                className={`status ${(member.membership_status || '').toLowerCase()}`}
                              >
                                {member.membership_status}
                              </span>
                            </td>
                            <td>
                              <div className="table-actions">
                                <button
                                  className="icon-button"
                                  title="View member details"
                                  onClick={() => openMemberDetails(member)}
                                  disabled={memberDetailsLoading}
                                >
                                  <Eye size={15} />
                                </button>
                                {member.membership_status === 'PENDING' && (
                                  <>
                                    <button
                                      onClick={() => handleMemberStatusChange(member, 'APPROVED')}
                                    >
                                      Approve
                                    </button>
                                    <button
                                      className="danger-text"
                                      onClick={() => handleMemberStatusChange(member, 'REJECTED')}
                                    >
                                      Reject
                                    </button>
                                  </>
                                )}
                                {member.membership_status === 'APPROVED' && (
                                  <>
                                    {currentUser?.is_admin && (
                                      <button
                                        onClick={() =>
                                          (member.society_roles || '').includes('President')
                                            ? handleRevokeMemberRole(member, 'President')
                                            : handleAssignMemberRole(member, 'President')
                                        }
                                      >
                                        {(member.society_roles || '').includes('President')
                                          ? '- President'
                                          : '+ President'}
                                      </button>
                                    )}
                                    <button
                                      onClick={() =>
                                        (member.society_roles || '').includes('Event Team')
                                          ? handleRevokeMemberRole(member, 'Event Team')
                                          : handleAssignMemberRole(member, 'Event Team')
                                      }
                                    >
                                      {(member.society_roles || '').includes('Event Team')
                                        ? '- Event Team'
                                        : '+ Event Team'}
                                    </button>
                                  </>
                                )}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                <div className="table-footer">Total members displayed: {memberList.length}</div>
              </section>

              {selectedSocietyId && (
                <section className="panel" style={{ padding: 24 }}>
                  <div className="panel-heading" style={{ marginBottom: 16 }}>
                    <div>
                      <h3>Society Positions (Office Bearers)</h3>
                      <p>Assign formal office titles for this society.</p>
                    </div>
                  </div>
                  <form
                    onSubmit={handleAddPosition}
                    className="modal-form-grid"
                    style={{ marginBottom: 18 }}
                  >
                    <FormField label="Approved member">
                      <select
                        value={positionForm.user_id}
                        onChange={e =>
                          setPositionForm({ ...positionForm, user_id: e.target.value })
                        }
                        required
                      >
                        <option value="">Choose member</option>
                        {memberList
                          .filter(m => m.membership_status === 'APPROVED')
                          .map(m => (
                            <option key={m.user_id} value={m.user_id}>
                              {m.full_name} ({m.roll_number || m.email})
                            </option>
                          ))}
                      </select>
                    </FormField>
                    <FormField label="Position title">
                      <input
                        value={positionForm.position_title}
                        onChange={e =>
                          setPositionForm({ ...positionForm, position_title: e.target.value })
                        }
                        placeholder="e.g. General Secretary"
                        required
                      />
                    </FormField>
                    <FormField label="Start date">
                      <input
                        type="date"
                        value={positionForm.start_date}
                        onChange={e =>
                          setPositionForm({ ...positionForm, start_date: e.target.value })
                        }
                        required
                      />
                    </FormField>
                    <div style={{ display: 'flex', alignItems: 'flex-end' }}>
                      <button type="submit" className="primary-button">
                        <Plus size={15} /> Assign Position
                      </button>
                    </div>
                  </form>

                  <div style={{ overflowX: 'auto' }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Member</th>
                          <th>Title</th>
                          <th>Start Date</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {positionsList.map(pos => (
                          <tr key={pos.position_id}>
                            <td>
                              <strong>{pos.full_name}</strong>
                              <span className="table-subtext">{pos.roll_number || pos.email}</span>
                            </td>
                            <td>{pos.position_title}</td>
                            <td>{formatDate(pos.start_date)}</td>
                            <td>
                              <div className="table-actions">
                                <button
                                  className="danger-text"
                                  onClick={() => handleDeletePosition(pos.position_id)}
                                >
                                  Remove
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                        {positionsList.length === 0 && (
                          <tr>
                            <td colSpan="4" style={{ textAlign: 'center', padding: 18 }}>
                              No formal positions recorded yet.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </div>
          )}

          {/* REGISTRATIONS MANAGEMENT */}
          {active === 'Registrations' && (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading" style={{ marginBottom: 22 }}>
                <div>
                  <h3>Registrations Management</h3>
                  <p>View student registrations across permitted events.</p>
                </div>
                <button
                  className="secondary-button"
                  onClick={loadRegistrations}
                  disabled={registrationsLoading}
                >
                  <RefreshCw size={15} /> Refresh
                </button>
              </div>

              {registrationsError && <MessageBox type="error">{registrationsError}</MessageBox>}

              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 22 }}>
                <select
                  className="filter-select"
                  value={registrationEventFilter}
                  onChange={e => setRegistrationEventFilter(e.target.value)}
                >
                  <option value="">All events</option>
                  {registrationEventOptions.map(event => (
                    <option key={event.event_id} value={event.event_id}>
                      {event.title}
                    </option>
                  ))}
                </select>

                <select
                  className="filter-select"
                  value={registrationStatusFilter}
                  onChange={e => setRegistrationStatusFilter(e.target.value)}
                >
                  <option value="">All statuses</option>
                  <option value="REGISTERED">Registered</option>
                  <option value="WAITLISTED">Waitlisted</option>
                  <option value="CANCELLED">Cancelled</option>
                </select>
              </div>

              {registrationsLoading ? (
                <p style={{ padding: 25 }}>Loading registrations...</p>
              ) : filteredRegistrations.length === 0 ? (
                <div className="empty-state" style={{ padding: 40 }}>
                  <Ticket size={34} />
                  <h3>No registrations found</h3>
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Roll Number</th>
                        <th>Event</th>
                        <th>Society</th>
                        <th>Registered On</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRegistrations.map(registration => (
                        <tr key={registration.registration_id}>
                          <td>
                            <strong>{registration.full_name}</strong>
                            <div className="table-subtext">{registration.email}</div>
                          </td>
                          <td>{registration.roll_number || '—'}</td>
                          <td>{registration.event_title || '—'}</td>
                          <td>{registration.society_name || '—'}</td>
                          <td>{formatDate(registration.registered_at)}</td>
                          <td>
                            <span
                              className={`status ${(registration.registration_status || '').toLowerCase()}`}
                            >
                              {registration.registration_status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="table-footer">
                Total registrations displayed: {filteredRegistrations.length}
              </div>
            </section>
          )}

          {/* ATTENDANCE MANAGEMENT */}
          {active === 'Attendance' && (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading" style={{ marginBottom: 22 }}>
                <div>
                  <h3>Attendance Management</h3>
                  <p>Record and update attendance for registered students.</p>
                </div>
                <button
                  className="secondary-button"
                  onClick={() => loadEventAttendance(selectedAttendanceEventId)}
                  disabled={attendanceLoading || !selectedAttendanceEventId}
                >
                  <RefreshCw size={15} /> Refresh
                </button>
              </div>

              {attendanceMessage && <MessageBox type="success">{attendanceMessage}</MessageBox>}
              {attendanceError && <MessageBox type="error">{attendanceError}</MessageBox>}

              <div style={{ marginBottom: 22, maxWidth: 420 }}>
                <label style={{ display: 'block', marginBottom: 7, fontWeight: 600, fontSize: 13 }}>
                  Select event
                </label>
                <select
                  className="filter-select"
                  style={{ width: '100%' }}
                  value={selectedAttendanceEventId}
                  onChange={e => setSelectedAttendanceEventId(e.target.value)}
                >
                  <option value="">Select an event</option>
                  {attendanceEventList.map(event => (
                    <option key={event.event_id} value={event.event_id}>
                      {event.title}
                    </option>
                  ))}
                </select>
              </div>

              {!selectedAttendanceEventId ? (
                <div className="empty-state" style={{ padding: 40 }}>
                  <CalendarDays size={34} />
                  <h3>No events available</h3>
                </div>
              ) : attendanceLoading ? (
                <p style={{ padding: 25 }}>Loading attendance...</p>
              ) : attendanceList.length === 0 ? (
                <div className="empty-state" style={{ padding: 40 }}>
                  <UserCheck size={34} />
                  <h3>No registered participants</h3>
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Student</th>
                        <th>Roll Number</th>
                        <th>Email</th>
                        <th>Attendance Status</th>
                        <th>Remarks</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {attendanceList.map(row => {
                        const draft = attendanceDrafts[row.registration_id] || {}
                        return (
                          <tr key={row.registration_id}>
                            <td><strong>{row.full_name}</strong></td>
                            <td>{row.roll_number || '—'}</td>
                            <td>{row.email || '—'}</td>
                            <td>
                              <select
                                className="filter-select"
                                value={draft.attendance_status || ''}
                                onChange={e =>
                                  updateAttendanceDraft(
                                    row.registration_id,
                                    'attendance_status',
                                    e.target.value
                                  )
                                }
                              >
                                <option value="">Not marked</option>
                                <option value="PRESENT">Present</option>
                                <option value="ABSENT">Absent</option>
                                <option value="LATE">Late</option>
                                <option value="EXCUSED">Excused</option>
                              </select>
                            </td>
                            <td>
                              <input
                                type="text"
                                className="auth-input"
                                value={draft.remarks || ''}
                                maxLength={255}
                                placeholder="Optional remarks"
                                onChange={e =>
                                  updateAttendanceDraft(
                                    row.registration_id,
                                    'remarks',
                                    e.target.value
                                  )
                                }
                                style={{ minWidth: 150, minHeight: 34 }}
                              />
                            </td>
                            <td>
                              <button
                                className="primary-button"
                                disabled={
                                  attendanceSavingId === row.registration_id ||
                                  !draft.attendance_status
                                }
                                onClick={() => handleSaveAttendance(row.registration_id)}
                              >
                                {attendanceSavingId === row.registration_id ? 'Saving...' : 'Save'}
                              </button>
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="table-footer">
                Registered participants: {attendanceList.length}
              </div>
            </section>
          )}

          {/* RESOURCES MANAGEMENT */}
          {active === 'Resources' && (
            <section className="panel" style={{ padding: 24 }}>
              <div className="panel-heading" style={{ marginBottom: 22 }}>
                <div>
                  <h3>Resources Management</h3>
                  <p>Manage inventory, resource availability and event allocations.</p>
                </div>
                <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                  <button className="primary-button" onClick={openAllocationForm}>
                    <Plus size={16} /> Allocate Resource
                  </button>
                  {currentUser?.is_admin && (
                    <button className="primary-button" onClick={openCreateResourceForm}>
                      <Plus size={16} /> Add Resource
                    </button>
                  )}
                </div>
              </div>

              {resourceMessage && <MessageBox type="success">{resourceMessage}</MessageBox>}
              {resourcesError && <MessageBox type="error">{resourcesError}</MessageBox>}

              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 22 }}>
                <div className="filter-input" style={{ minWidth: 220 }}>
                  <Search size={17} />
                  <input
                    value={resourceSearch}
                    onChange={e => setResourceSearch(e.target.value)}
                    placeholder="Search resources..."
                  />
                </div>

                <select
                  className="filter-select"
                  value={resourceStatusFilter}
                  onChange={e => setResourceStatusFilter(e.target.value)}
                >
                  <option value="">All statuses</option>
                  <option value="AVAILABLE">Available</option>
                  <option value="UNAVAILABLE">Unavailable</option>
                </select>

                <button
                  className="secondary-button"
                  onClick={() => {
                    loadResources()
                    loadResourceAllocations()
                  }}
                  disabled={resourcesLoading || allocationsLoading}
                >
                  <RefreshCw size={15} /> Refresh
                </button>
              </div>

              <h3 style={{ marginBottom: 14 }}>Resource Inventory</h3>
              {resourcesLoading ? (
                <p style={{ padding: 25 }}>Loading resources...</p>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Resource</th>
                        <th>Type</th>
                        <th>Total</th>
                        <th>Available</th>
                        <th>Active Reserved</th>
                        <th>Status</th>
                        {currentUser?.is_admin && <th>Actions</th>}
                      </tr>
                    </thead>
                    <tbody>
                      {resourceList.map(resource => (
                        <tr key={resource.resource_id}>
                          <td><strong>{resource.resource_name}</strong></td>
                          <td>{resource.resource_type || '—'}</td>
                          <td>{resource.quantity_total}</td>
                          <td>{resource.quantity_available}</td>
                          <td>{resource.active_reserved_quantity ?? 0}</td>
                          <td>
                            <span
                              className={`status ${(resource.resource_status || '').toLowerCase()}`}
                            >
                              {resource.resource_status}
                            </span>
                          </td>
                          {currentUser?.is_admin && (
                            <td>
                              <button
                                className="icon-button"
                                title="Edit resource"
                                onClick={() => openEditResourceForm(resource)}
                              >
                                <Pencil size={15} />
                              </button>
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div style={{ marginTop: 32 }}>
                <h3 style={{ marginBottom: 14 }}>Resource Allocation History</h3>
                {allocationsLoading ? (
                  <p style={{ padding: 20 }}>Loading allocations...</p>
                ) : allocationList.length === 0 ? (
                  <div className="empty-state" style={{ padding: 30 }}>
                    <Package size={32} />
                    <h3>No allocations yet</h3>
                  </div>
                ) : (
                  <div style={{ overflowX: 'auto' }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Resource</th>
                          <th>Event</th>
                          <th>Quantity</th>
                          <th>Start</th>
                          <th>End</th>
                          <th>Status</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {allocationList.map(allocation => (
                          <tr key={allocation.allocation_id}>
                            <td>{allocation.resource_name}</td>
                            <td>{allocation.event_title}</td>
                            <td>{allocation.quantity}</td>
                            <td>{formatDate(allocation.allocation_start)}</td>
                            <td>{formatDate(allocation.allocation_end)}</td>
                            <td>
                              <span
                                className={`status ${(allocation.allocation_status || '').toLowerCase()}`}
                              >
                                {allocation.allocation_status}
                              </span>
                            </td>
                            <td>
                              {allocation.allocation_status === 'RESERVED' && (
                                <div className="table-actions">
                                  <button
                                    onClick={() =>
                                      handleAllocationStatusChange(
                                        allocation.allocation_id,
                                        'RETURNED'
                                      )
                                    }
                                  >
                                    Return
                                  </button>
                                  <button
                                    className="danger-text"
                                    onClick={() =>
                                      handleAllocationStatusChange(
                                        allocation.allocation_id,
                                        'RELEASED'
                                      )
                                    }
                                  >
                                    Release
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
              </div>
            </section>
          )}

          {/* REPORTS */}
          {active === 'Reports' && (
            <div style={{ display: 'grid', gap: 24 }}>
              <div className="section-heading">
                <div>
                  <h2>Reports &amp; Analytics</h2>
                  <p>Performance overview of societies and university events.</p>
                </div>
                <button
                  className="secondary-button"
                  onClick={loadReports}
                  disabled={reportsLoading}
                >
                  <RefreshCw size={16} />
                  {reportsLoading ? 'Refreshing...' : 'Refresh reports'}
                </button>
              </div>

              {reportsError && <MessageBox type="error">{reportsError}</MessageBox>}

              {reportsLoading && !reportSummary ? (
                <div className="panel" style={{ padding: 30, textAlign: 'center' }}>
                  Loading reports...
                </div>
              ) : (
                <>
                  <div className="stats-grid">
                    {[
                      { label: 'Total Events', value: reportSummary?.total_events ?? 0, icon: CalendarDays },
                      { label: 'Published Events', value: reportSummary?.published_events ?? 0, icon: BarChart3 },
                      { label: 'Active Societies', value: reportSummary?.active_societies ?? 0, icon: Users },
                      { label: 'Total Members', value: reportSummary?.total_members ?? 0, icon: UserCheck },
                      { label: 'Active Registrations', value: reportSummary?.total_registrations ?? 0, icon: Ticket },
                      { label: 'Present / Late Attendance', value: reportSummary?.total_attendance ?? 0, icon: CheckCircle2 },
                    ].map((item, index) => {
                      const Icon = item.icon
                      return (
                        <div className="panel" key={index} style={{ padding: 20 }}>
                          <div
                            style={{
                              display: 'flex',
                              justifyContent: 'space-between',
                              alignItems: 'center',
                              marginBottom: 16,
                            }}
                          >
                            <span style={{ color: 'var(--muted)', fontSize: 13 }}>{item.label}</span>
                            <Icon size={20} />
                          </div>
                          <h2 style={{ fontSize: 28, margin: 0 }}>
                            {Number(item.value).toLocaleString()}
                          </h2>
                        </div>
                      )
                    })}
                  </div>

                  <div className="panel" style={{ padding: 24 }}>
                    <h3>Monthly Registration Trend</h3>
                    {monthlyRegistrations.length === 0 ? (
                      <p style={{ color: 'var(--muted)', padding: 20 }}>
                        No registration data available yet.
                      </p>
                    ) : (
                      <div style={{ display: 'grid', gap: 16, marginTop: 20 }}>
                        {monthlyRegistrations.map((item, index) => {
                          const maximum = Math.max(
                            ...monthlyRegistrations.map(row => Number(row.total_registrations || 0)),
                            1
                          )
                          const percentage = (Number(item.total_registrations || 0) / maximum) * 100
                          return (
                            <div key={index}>
                              <div
                                style={{
                                  display: 'flex',
                                  justifyContent: 'space-between',
                                  marginBottom: 7,
                                  fontSize: 13,
                                }}
                              >
                                <span>{item.month}</span>
                                <strong>{item.total_registrations}</strong>
                              </div>
                              <div
                                style={{
                                  height: 10,
                                  background: 'var(--border)',
                                  borderRadius: 20,
                                  overflow: 'hidden',
                                }}
                              >
                                <div
                                  style={{
                                    width: `${percentage}%`,
                                    height: '100%',
                                    background: 'var(--primary)',
                                    borderRadius: 20,
                                  }}
                                />
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </div>

                  <div className="panel" style={{ padding: 24 }}>
                    <h3>Event Performance</h3>
                    <div style={{ overflowX: 'auto', marginTop: 16 }}>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Event</th>
                            <th>Society</th>
                            <th>Date</th>
                            <th>Capacity</th>
                            <th>Active Registrations</th>
                            <th>Attended</th>
                            <th>Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {eventReports.map(event => (
                            <tr key={event.event_id}>
                              <td>{event.title}</td>
                              <td>{event.society_name || '—'}</td>
                              <td>{formatDate(event.start_datetime)}</td>
                              <td>{event.capacity}</td>
                              <td>{event.total_registrations}</td>
                              <td>{event.total_attendance}</td>
                              <td>
                                <span className={`status ${(event.status || '').toLowerCase()}`}>
                                  {event.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  <div className="panel" style={{ padding: 24 }}>
                    <h3>Society Performance</h3>
                    <div style={{ overflowX: 'auto', marginTop: 16 }}>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Society</th>
                            <th>Status</th>
                            <th>Events</th>
                            <th>Members</th>
                            <th>Active Registrations</th>
                          </tr>
                        </thead>
                        <tbody>
                          {societyReports.map(society => (
                            <tr key={society.society_id}>
                              <td>{society.society_name}</td>
                              <td>
                                <span className={`status ${(society.status || '').toLowerCase()}`}>
                                  {society.status}
                                </span>
                              </td>
                              <td>{society.total_events}</td>
                              <td>{society.total_members}</td>
                              <td>{society.total_registrations}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {/* NEW ADMIN & OPERATIONS VIEWS */}
          {active === 'Finance' && <FinanceView />}
          {active === 'Approvals' && (
            <ApprovalsAndUsersView onDashboardRefresh={refreshDashboard} globalSearch={search} />
          )}
          {active === 'Venues' && <VenuesAndCategoriesView />}
          {active === 'Audit Logs' && <AuditLogsView />}
          {active === 'Settings' && <SettingsView user={currentUser} />}
          {active === 'Help' && <HelpView user={currentUser} />}

          <footer className="footer">
            <span>© 2026 SSEMS · Student Society Event Management System</span>
            <span>Built for campus communities ♥</span>
          </footer>
        </div>
      </main>

      {/* EVENT CREATE / EDIT MODAL */}
      {showEventForm && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setShowEventForm(false)
          }}
        >
          <form onSubmit={handleSaveEvent} className="panel modal-panel">
            <div className="modal-heading">
              <div>
                <h2>{editingEvent ? 'Update event' : 'Create new event'}</h2>
                <p>Enter the event details below.</p>
              </div>
              <button type="button" onClick={() => setShowEventForm(false)}>
                <X size={20} />
              </button>
            </div>

            {eventModalError && <MessageBox type="error">{eventModalError}</MessageBox>}

            <div className="modal-form-grid">
              <FormField label="Event title" full>
                <input
                  name="title"
                  value={eventForm.title}
                  onChange={handleEventFormChange}
                  placeholder="Enter event title"
                  minLength={3}
                  maxLength={180}
                  required
                />
              </FormField>

              <FormField label="Society">
                <select
                  name="society_id"
                  value={eventForm.society_id}
                  onChange={handleEventFormChange}
                  required
                >
                  <option value="">Select society</option>
                  {eventOptions.societies.map(society => (
                    <option key={society.society_id} value={society.society_id}>
                      {society.society_name}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField label="Category">
                <select
                  name="category_id"
                  value={eventForm.category_id}
                  onChange={handleEventFormChange}
                >
                  <option value="">Select category</option>
                  {eventOptions.categories.map(category => (
                    <option key={category.category_id} value={category.category_id}>
                      {category.category_name}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField label="Venue">
                <select
                  name="venue_id"
                  value={eventForm.venue_id}
                  onChange={handleEventFormChange}
                >
                  <option value="">Select venue</option>
                  {eventOptions.venues.map(venue => (
                    <option key={venue.venue_id} value={venue.venue_id}>
                      {venue.venue_name} (Cap: {venue.capacity})
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField label="Capacity">
                <input
                  type="number"
                  name="capacity"
                  min="1"
                  value={eventForm.capacity}
                  onChange={handleEventFormChange}
                  required
                />
              </FormField>

              <FormField label="Start date and time">
                <input
                  type="datetime-local"
                  name="start_datetime"
                  value={eventForm.start_datetime}
                  onChange={handleEventFormChange}
                  required
                />
              </FormField>

              <FormField label="End date and time">
                <input
                  type="datetime-local"
                  name="end_datetime"
                  value={eventForm.end_datetime}
                  onChange={handleEventFormChange}
                  required
                />
              </FormField>

              <FormField label="Registration deadline">
                <input
                  type="datetime-local"
                  name="registration_deadline"
                  value={eventForm.registration_deadline}
                  onChange={handleEventFormChange}
                />
              </FormField>

              <FormField label="Status">
                <select
                  name="status"
                  value={eventForm.status}
                  onChange={handleEventFormChange}
                >
                  <option value="DRAFT">Draft</option>
                  <option value="PUBLISHED">Published</option>
                  {editingEvent && <option value="CANCELLED">Cancelled</option>}
                  {editingEvent && <option value="COMPLETED">Completed</option>}
                </select>
              </FormField>

              <FormField label="Description" full>
                <textarea
                  name="description"
                  value={eventForm.description}
                  onChange={handleEventFormChange}
                  rows={4}
                  placeholder="Describe your event..."
                />
              </FormField>
            </div>

            <div className="modal-actions">
              <button type="button" onClick={() => setShowEventForm(false)}>
                Close
              </button>
              <button type="submit" disabled={savingEvent}>
                {savingEvent ? 'Saving...' : editingEvent ? 'Save changes' : 'Create event'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* EVENT OPERATIONS MODAL (TEAM / GUESTS / FEEDBACK) */}
      {opsEvent && (
        <EventOperationsModal
          event={opsEvent}
          user={currentUser}
          onClose={() => setOpsEvent(null)}
        />
      )}

      {/* SOCIETY CREATE / EDIT MODAL */}
      {showSocietyForm && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setShowSocietyForm(false)
          }}
        >
          <form onSubmit={handleSaveSociety} className="panel modal-panel" style={{ maxWidth: 560 }}>
            <div className="modal-heading">
              <div>
                <h2>{editingSociety ? 'Update society' : 'Add new society'}</h2>
                <p>Enter the society information below.</p>
              </div>
              <button type="button" onClick={() => setShowSocietyForm(false)}>
                <X size={20} />
              </button>
            </div>

            {societyModalError && <MessageBox type="error">{societyModalError}</MessageBox>}

            <div className="modal-form-grid">
              <FormField label="Society name" full>
                <input
                  name="society_name"
                  value={societyForm.society_name}
                  onChange={handleSocietyFormChange}
                  placeholder="e.g. Dawoodian Literary Society"
                  minLength={3}
                  maxLength={150}
                  required
                />
              </FormField>
              <FormField label="Contact email" full>
                <input
                  type="email"
                  name="contact_email"
                  value={societyForm.contact_email}
                  onChange={handleSocietyFormChange}
                  placeholder="society@university.edu.pk"
                  maxLength={190}
                />
              </FormField>
              <FormField label="Status">
                <select name="status" value={societyForm.status} onChange={handleSocietyFormChange}>
                  <option value="ACTIVE">Active</option>
                  <option value="INACTIVE">Inactive</option>
                </select>
              </FormField>
              <FormField label="Description" full>
                <textarea
                  name="description"
                  value={societyForm.description}
                  onChange={handleSocietyFormChange}
                  rows={4}
                  placeholder="Describe the society and its activities..."
                />
              </FormField>
            </div>

            <div className="modal-actions">
              <button type="button" onClick={() => setShowSocietyForm(false)}>
                Close
              </button>
              <button type="submit" disabled={savingSociety}>
                {savingSociety ? 'Saving...' : editingSociety ? 'Save changes' : 'Create society'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* MEMBER DETAILS MODAL */}
      {selectedMember && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setSelectedMember(null)
          }}
        >
          <div className="panel modal-panel" style={{ maxWidth: 560 }}>
            <div className="modal-heading">
              <div>
                <h2>Member details</h2>
                <p>Membership information and student profile.</p>
              </div>
              <button type="button" onClick={() => setSelectedMember(null)}>
                <X size={20} />
              </button>
            </div>

            <div style={{ display: 'grid', gap: 16, padding: '12px 0' }}>
              <DetailRow label="Full name" value={selectedMember.full_name} />
              <DetailRow label="Email" value={selectedMember.email} />
              <DetailRow label="Roll number" value={selectedMember.roll_number} />
              <DetailRow label="Department" value={selectedMember.department} />
              <DetailRow label="Program" value={selectedMember.program} />
              <DetailRow label="Semester" value={selectedMember.semester} />
              <DetailRow label="Membership status" value={selectedMember.membership_status} />
              <DetailRow label="Joined" value={formatDate(selectedMember.joined_at)} />
              <DetailRow label="Society roles" value={selectedMember.society_roles || 'Member'} />
            </div>

            <div className="modal-actions">
              <button type="button" className="primary-button" onClick={() => setSelectedMember(null)}>
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* RESOURCE CREATE / EDIT MODAL */}
      {showResourceModal && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setShowResourceModal(false)
          }}
        >
          <form onSubmit={handleSaveResource} className="panel modal-panel" style={{ maxWidth: 560 }}>
            <div className="modal-heading">
              <div>
                <h2>{editingResource ? 'Update resource' : 'Add new resource'}</h2>
                <p>Enter resource inventory details.</p>
              </div>
              <button type="button" onClick={() => setShowResourceModal(false)}>
                <X size={20} />
              </button>
            </div>

            {resourceModalError && <MessageBox type="error">{resourceModalError}</MessageBox>}

            <div className="modal-form-grid">
              <FormField label="Resource name" full>
                <input
                  name="resource_name"
                  value={resourceForm.resource_name}
                  onChange={handleResourceFormChange}
                  placeholder="e.g. Projector"
                  maxLength={150}
                  required
                />
              </FormField>
              <FormField label="Resource type">
                <input
                  name="resource_type"
                  value={resourceForm.resource_type}
                  onChange={handleResourceFormChange}
                  placeholder="e.g. AV Equipment"
                />
              </FormField>
              <FormField label="Total quantity">
                <input
                  type="number"
                  name="quantity_total"
                  min="1"
                  value={resourceForm.quantity_total}
                  onChange={handleResourceFormChange}
                  required
                />
              </FormField>
              <FormField label="Available quantity">
                <input
                  type="number"
                  name="quantity_available"
                  min="0"
                  value={resourceForm.quantity_available}
                  onChange={handleResourceFormChange}
                  required
                />
              </FormField>
              <FormField label="Resource status">
                <select
                  name="resource_status"
                  value={resourceForm.resource_status}
                  onChange={handleResourceFormChange}
                >
                  <option value="AVAILABLE">Available</option>
                  <option value="UNAVAILABLE">Unavailable</option>
                </select>
              </FormField>
            </div>

            <div className="modal-actions">
              <button type="button" onClick={() => setShowResourceModal(false)}>
                Cancel
              </button>
              <button type="submit" disabled={savingResource}>
                {savingResource ? 'Saving...' : editingResource ? 'Save changes' : 'Create resource'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* RESOURCE ALLOCATION MODAL */}
      {showAllocationModal && (
        <div
          className="modal-overlay"
          onClick={e => {
            if (e.target === e.currentTarget) setShowAllocationModal(false)
          }}
        >
          <form onSubmit={handleCreateAllocation} className="panel modal-panel" style={{ maxWidth: 560 }}>
            <div className="modal-heading">
              <div>
                <h2>Allocate resource</h2>
                <p>Assign an available resource to an event.</p>
              </div>
              <button type="button" onClick={() => setShowAllocationModal(false)}>
                <X size={20} />
              </button>
            </div>

            {allocationModalError && <MessageBox type="error">{allocationModalError}</MessageBox>}

            <div className="modal-form-grid">
              <FormField label="Select resource" full>
                <select
                  name="resource_id"
                  value={allocationForm.resource_id}
                  onChange={handleAllocationFormChange}
                  required
                >
                  <option value="">Choose a resource</option>
                  {resourceList
                    .filter(resource => resource.resource_status === 'AVAILABLE')
                    .map(resource => (
                      <option key={resource.resource_id} value={resource.resource_id}>
                        {resource.resource_name} — Available: {resource.quantity_available}
                      </option>
                    ))}
                </select>
              </FormField>
              <FormField label="Select event" full>
                <select
                  name="event_id"
                  value={allocationForm.event_id}
                  onChange={handleAllocationFormChange}
                  required
                >
                  <option value="">Choose an event</option>
                  {eventList
                    .filter(
                      e =>
                        (currentUser?.is_admin ||
                          (currentUser?.president_society_ids || []).includes(e.society_id)) &&
                        ['DRAFT', 'PUBLISHED'].includes(e.status)
                    )
                    .map(event => (
                      <option key={event.event_id} value={event.event_id}>
                        {event.title}
                      </option>
                    ))}
                </select>
              </FormField>
              <FormField label="Quantity">
                <input
                  type="number"
                  name="quantity"
                  min="1"
                  value={allocationForm.quantity}
                  onChange={handleAllocationFormChange}
                  required
                />
              </FormField>
              <FormField label="Allocation start">
                <input
                  type="datetime-local"
                  name="allocation_start"
                  value={allocationForm.allocation_start}
                  onChange={handleAllocationFormChange}
                  required
                />
              </FormField>
              <FormField label="Allocation end">
                <input
                  type="datetime-local"
                  name="allocation_end"
                  value={allocationForm.allocation_end}
                  onChange={handleAllocationFormChange}
                  required
                />
              </FormField>
            </div>

            <div className="modal-actions">
              <button type="button" onClick={() => setShowAllocationModal(false)}>
                Cancel
              </button>
              <button type="submit" disabled={savingAllocation}>
                {savingAllocation ? 'Allocating...' : 'Allocate resource'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}

export default App
