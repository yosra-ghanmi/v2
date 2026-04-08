import { useEffect, useMemo, useState } from 'react'
import { Bot, Sparkles, UserRound } from 'lucide-react'
import { Button, Input, Panel, Select } from '../components/ui'
import { generateAIItinerary } from '../services/erpApi'

const formatCurrency = (value) => `$${Math.round(value).toLocaleString()}`

export function AIPlannerPage({ onSaveAsTrip, onConvertToBooking, clients }) {
  const [form, setForm] = useState({ destination: 'Bali', budget: 2500, dates: 5, preference: 'adventure', clientId: clients[0]?.id ?? '' })
  const [chat, setChat] = useState([{ id: 1, role: 'assistant', content: 'Share destination, budget, days, and style. I can generate a full itinerary.' }])
  const [itinerary, setItinerary] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (clients.length > 0 && !form.clientId) {
      setForm(prev => ({ ...prev, clientId: clients[0].id }))
    }
  }, [clients])

  const generate = async () => {
    setBusy(true)
    setError(null)
    const userMsg = `Generate a ${form.dates}-day ${form.preference} itinerary for ${form.destination} with a budget of ${formatCurrency(form.budget)}.`
    setChat((prev) => [...prev, { id: Date.now(), role: 'user', content: userMsg }])
    
    try {
      const selectedClient = clients.find(c => c.id === form.clientId) || clients[0]
      
      const payload = {
        client: selectedClient,
        reservation: { reservationNo: `AI-${Date.now()}`, status: 'Draft' },
        services: [], // Could fetch relevant services from BC based on destination
        days: form.dates,
        budget: form.budget,
        theme: form.preference,
        preferences: `Destination: ${form.destination}`
      }

      const result = await generateAIItinerary(payload)
      setItinerary(result)
      setChat((prev) => [...prev, { id: Date.now() + 2, role: 'assistant', content: result.summary || "Here is your custom itinerary." }])
    } catch (err) {
      setError(err.message)
      setChat((prev) => [...prev, { id: Date.now() + 2, role: 'assistant', content: `Error: ${err.message}` }])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-3">
      <Panel title="Itinerary Input">
        <div className="space-y-3">
          <Select value={form.clientId} onChange={(e) => setForm((prev) => ({ ...prev, clientId: e.target.value }))}>
            <option value="">Select client</option>
            {clients.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </Select>
          <Input value={form.destination} onChange={(e) => setForm((prev) => ({ ...prev, destination: e.target.value }))} placeholder="Destination" />
          <Input type="number" value={form.budget} onChange={(e) => setForm((prev) => ({ ...prev, budget: Number(e.target.value) }))} placeholder="Budget" />
          <Input type="number" value={form.dates} onChange={(e) => setForm((prev) => ({ ...prev, dates: Number(e.target.value) }))} placeholder="Days" />
          <Select value={form.preference} onChange={(e) => setForm((prev) => ({ ...prev, preference: e.target.value }))}>
            <option value="luxury">Luxury</option>
            <option value="adventure">Adventure</option>
            <option value="family">Family</option>
            <option value="culture">Culture</option>
          </Select>
          {error && <p className="text-xs text-rose-500">{error}</p>}
          <Button onClick={generate} className="w-full" disabled={busy || !form.clientId}>{busy ? 'Generating...' : 'Generate Plan'}</Button>
        </div>
      </Panel>

      <Panel title="AI Chat Interface">
        <div className="h-[460px] space-y-3 overflow-auto rounded-xl bg-slate-100 p-3 dark:bg-slate-800">
          {chat.map((message) => (
            <div key={message.id} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[90%] rounded-xl px-3 py-2 text-sm ${message.role === 'user' ? 'bg-brand-600 text-white' : 'bg-white text-slate-700 dark:bg-slate-900 dark:text-slate-200'}`}>
                <div className="mb-1 flex items-center gap-2 text-[11px] opacity-80">
                  {message.role === 'user' ? <UserRound className="h-3 w-3" /> : <Bot className="h-3 w-3" />}
                  {message.role}
                </div>
                {message.content}
              </div>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="Generated Itinerary">
        {!itinerary ? <p className="text-sm text-slate-500">Generate plan to preview editable itinerary.</p> : (
          <div className="space-y-3 text-sm">
            <div className="rounded-xl bg-slate-100 p-3 dark:bg-slate-800">
              <p className="font-medium text-slate-800 dark:text-slate-100">{itinerary.summary}</p>
            </div>
            <div>
              <p className="mb-2 font-medium">Daily Plan</p>
              <div className="max-h-60 space-y-2 overflow-auto">
                {itinerary.days.map((day) => (
                  <div key={day.day} className="rounded-lg border border-slate-200 p-2 dark:border-slate-700">
                    <p className="font-medium">Day {day.day}: {day.theme}</p>
                    <ul className="text-xs">
                      {day.items.map((item, idx) => (
                        <li key={idx} className="mt-1 border-t border-slate-100 pt-1 first:mt-0 first:border-0 dark:border-slate-800">
                          <span className="font-semibold text-brand-600 dark:text-brand-400">{item.time}</span> - {item.title}
                          <p className="text-[10px] text-slate-500">{item.description}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
            <div className="grid gap-2 md:grid-cols-2">
              <Button variant="success" onClick={() => onSaveAsTrip(itinerary, form)}>Save as Trip</Button>
              <Button onClick={() => onConvertToBooking(itinerary, form, form.clientId)}>Convert to Booking</Button>
            </div>
            <p className="text-xs text-slate-500"><Sparkles className="mr-1 inline h-3 w-3" />Itinerary generated from real Business Central data via AI.</p>
          </div>
        )}
      </Panel>
    </div>
  )
}
