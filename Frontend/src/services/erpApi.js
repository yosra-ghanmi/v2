import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
})

// --- REQUEST INTERCEPTOR: Inject JWT Token ---
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
}, (error) => {
  return Promise.reject(error)
})

// --- RESPONSE INTERCEPTOR: Global Error Handling ---
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const originalRequest = error.config
    
    // Handle 401 Unauthorized (Expired token)
    if (error.response?.status === 401 && !originalRequest._retry) {
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      window.location.href = '/login'
    }

    // Extract message from Business Central error passed by FastAPI
    const message = error.response?.data?.detail || error.response?.data?.message || 'A system error occurred'
    
    // In a real app, use a toast library like react-toastify here
    console.error('ERP API Error:', message)
    
    return Promise.reject(new Error(message))
  }
)

// --- AUTH ---
export const login = async (username, password) => {
  const formData = new FormData()
  formData.append('username', username)
  formData.append('password', password)
  
  const { data } = await api.post('/token', formData)
  localStorage.setItem('token', data.access_token)
  localStorage.setItem('role', data.role)
  return data
}

export const logout = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('role')
}

export const generateItinerary = async (travelOfferId) => {
  const { data } = await api.post('/api/generate-itinerary', { travelOfferId })
  return data
}

// --- ERP SERVICES WITH PAGINATION ---

export const fetchClients = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/clients', { 
    params: { top: pageSize, skip } 
  })
  return data.clients
}

export const createClient = async (clientData) => {
  const { data } = await api.post('/api/clients', clientData)
  return data
}

export const fetchBookings = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/bookings', { 
    params: { top: pageSize, skip } 
  })
  return data.bookings
}

export const createBooking = async (bookingData) => {
  const { data } = await api.post('/api/bookings', bookingData)
  return data
}

// Invoicing
export const fetchQuotes = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/quotes', { params: { top: pageSize, skip } })
  return data.quotes
}

export const createQuote = async (payload) => {
  const { data } = await api.post('/api/quotes', payload)
  return data
}

export const fetchInvoices = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/invoices', { params: { top: pageSize, skip } })
  return data.invoices
}

// Inventory / Services
export const fetchServices = async (page = 1, pageSize = 50) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/services', { params: { top: pageSize, skip } })
  return data.services
}

export const updateService = async (id, payload) => {
  const { data } = await api.patch(`/api/services/${id}`, payload)
  return data
}

// AI
export const generateAIItinerary = async (payload) => {
  const { data } = await api.post('/api/generate-itinerary', payload)
  return data
}

// Payments
export const fetchPayments = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/payments', { 
    params: { top: pageSize, skip } 
  })
  return data.payments
}

export const createPayment = async (paymentData) => {
  const { data } = await api.post('/api/payments', paymentData)
  return data
}

// Expenses
export const fetchExpenses = async (page = 1, pageSize = 20) => {
  const skip = (page - 1) * pageSize
  const { data } = await api.get('/api/expenses', { 
    params: { top: pageSize, skip } 
  })
  return data.expenses
}

export const createExpense = async (expenseData) => {
  const { data } = await api.post('/api/expenses', expenseData)
  return data
}

<<<<<<< HEAD
export const syncOffers = async () => {
  const { data } = await api.get('/api/sync-offers')
  return data.offers
}

// Staff
export const fetchStaff = async () => {
  const { data } = await api.get('/api/staff')
  return data.staff
}

// Financials
export const fetchFinancialSummary = async () => {
  const { data } = await api.get('/api/financial/summary')
  return data
=======
// Services
export const fetchServices = async () => {
  const { data } = await api.get('/api/services')
  return data.services
>>>>>>> e174f9fb38b67c6127b32fa476cf9c9a777a50fe
}
