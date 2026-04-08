import { useEffect, useState } from 'react'
import { Button, DataTable, Input, Panel, Select, StatusBadge } from '../components/ui'
import { fetchStaff } from '../services/erpApi'

const blankStaff = { name: '', email: '', role: 'agent' }

export function StaffManagementPage({ users: initialUsers, setUsers, agencyId }) {
  const [form, setForm] = useState(blankStaff)
  const [users, setLocalUsers] = useState(initialUsers || [])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadStaff()
  }, [])

  const loadStaff = async () => {
    setLoading(true)
    try {
      const data = await fetchStaff()
      setLocalUsers(data || [])
      if (setUsers) setUsers(data || [])
    } catch (err) {
      console.error("Failed to load staff:", err)
    } finally {
      setLoading(false)
    }
  }

  const staffMembers = users.filter((user) => user.agency_id === agencyId && user.role !== 'super_admin')

  const inviteStaff = async () => {
    if (!form.name || !form.email) return
    // In a real app, we'd call an API to create a staff member
    // Since we're using FAKE_USERS_DB in the backend for now, we'll just log it
    console.log("Inviting staff member:", form)
    setForm(blankStaff)
    // await loadStaff() // Reload after creation
  }

  return (
    <div className="grid gap-6 xl:grid-cols-3">
      <div className="xl:col-span-2">
        <Panel title="Staff Management">
          <DataTable
            headers={['Name', 'Email', 'Role', 'Agency']}
            rows={staffMembers.map((user) => (
              <tr key={user.id} className="border-b border-slate-100 dark:border-slate-800">
                <td className="px-2 py-3">{user.name}</td>
                <td className="px-2 py-3">{user.email}</td>
                <td className="px-2 py-3"><StatusBadge value={user.role === 'agency_admin' ? 'vip' : 'active'} /></td>
                <td className="px-2 py-3 text-xs">{user.agency_id}</td>
              </tr>
            ))}
          />
        </Panel>
      </div>
      <Panel title="Invite Staff">
        <div className="space-y-3">
          <Input placeholder="Full name" value={form.name} onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))} />
          <Input placeholder="Email" value={form.email} onChange={(e) => setForm((prev) => ({ ...prev, email: e.target.value }))} />
          <Select value={form.role} onChange={(e) => setForm((prev) => ({ ...prev, role: e.target.value }))}>
            <option value="agent">Agent</option>
            <option value="agency_admin">Agency Admin</option>
            <option value="finance">Finance</option>
          </Select>
          <Button onClick={inviteStaff} className="w-full">Create Account</Button>
        </div>
      </Panel>
    </div>
  )
}
