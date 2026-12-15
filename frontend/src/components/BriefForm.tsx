import { useState, type FormEvent } from 'react'
import { useGeolocation } from '../lib/useGeolocation'
import type { BriefRequest } from '../lib/types'

const TONES = ['professional', 'casual', 'friendly', 'enthusiastic']

interface Props {
  userName: string
  disabled?: boolean
  onSubmit: (request: Omit<BriefRequest, 'user_name'>) => void
}

const DENY_REASON_LABEL: Record<string, string> = {
  permission: 'Location permission denied — enter your city',
  unavailable: 'Location unavailable (check your device/OS location settings) — enter your city',
  timeout: 'Location request timed out — enter your city',
  unsupported: "Your browser doesn't support location — enter your city",
}

export function BriefForm({ userName, disabled, onSubmit }: Props) {
  const { status: geoStatus, coords, denyReason } = useGeolocation()
  const [city, setCity] = useState('')
  const [interests, setInterests] = useState('technology, business')
  const [tone, setTone] = useState(TONES[0])

  const location = geoStatus === 'granted' && coords ? coords : null
  const needsManualCity = geoStatus === 'denied'

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const resolvedLocation = location ?? { city: city.trim() }

    onSubmit({
      location: resolvedLocation,
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      interests: interests
        .split(',')
        .map((i) => i.trim())
        .filter(Boolean),
      tone,
    })
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-4 rounded-2xl border p-6 shadow-[var(--shadow)]"
      style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
    >
      <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
        Hey {userName} — let's put today's brief together.
      </p>

      <Field label="Location">
        {geoStatus === 'detecting' && (
          <p className="field text-left" style={{ color: 'var(--text-muted)' }}>
            Requesting your location…
          </p>
        )}
        {geoStatus === 'granted' && (
          <p className="field text-left" style={{ color: 'var(--text-muted)' }}>
            Using your current location ✓
          </p>
        )}
        {needsManualCity && (
          <input
            className="field"
            required
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder={denyReason ? DENY_REASON_LABEL[denyReason] : 'Enter your city'}
          />
        )}
      </Field>

      <Field label="Interests (comma-separated)">
        <input
          className="field"
          required
          value={interests}
          onChange={(e) => setInterests(e.target.value)}
          placeholder="technology, business, sports"
        />
      </Field>

      <Field label="Tone">
        <select className="field" value={tone} onChange={(e) => setTone(e.target.value)}>
          {TONES.map((t) => (
            <option key={t} value={t}>
              {t[0].toUpperCase() + t.slice(1)}
            </option>
          ))}
        </select>
      </Field>

      <button
        type="submit"
        disabled={disabled || geoStatus === 'detecting' || (needsManualCity && !city.trim())}
        className="mt-2 rounded-xl px-5 py-2.5 font-medium text-white transition disabled:cursor-not-allowed disabled:opacity-50"
        style={{ background: 'var(--accent)' }}
      >
        {disabled ? 'Generating…' : 'Generate my brief'}
      </button>
    </form>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      <span style={{ color: 'var(--text-muted)' }}>{label}</span>
      {children}
    </label>
  )
}
