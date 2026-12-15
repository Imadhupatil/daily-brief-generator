import { useGeolocation } from '../lib/useGeolocation'

// A sensible single-user default (see README's "Scaling" section for how
// this becomes a per-user saved preference instead of a hardcoded one).
export const DEFAULT_CITY = 'Pune'

const DENY_REASON_LABEL: Record<string, string> = {
  permission: 'Location permission denied',
  unavailable: 'Location unavailable (check your device/OS location settings)',
  timeout: 'Location request timed out',
  unsupported: "Your browser doesn't support location",
}

export interface Settings {
  city: string
  interests: string
  tone: string
}

interface Props {
  settings: Settings
  onChange: (settings: Settings) => void
  coords: { lat: number; lon: number } | null
  disabled?: boolean
}

const TONES = ['professional', 'casual', 'friendly', 'enthusiastic']

export function SettingsBar({ settings, onChange, coords, disabled }: Props) {
  const { status: geoStatus, denyReason, detect } = useGeolocation()
  const usingCurrentLocation = geoStatus === 'granted' && coords !== null

  return (
    <div
      className="flex flex-col gap-3 rounded-2xl border p-4 sm:flex-row sm:items-center sm:gap-3"
      style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
    >
      <div className="flex min-w-0 flex-1 items-center gap-2">
        <input
          className="field"
          disabled={disabled || usingCurrentLocation}
          value={usingCurrentLocation ? 'Current location ✓' : settings.city}
          onChange={(e) => onChange({ ...settings, city: e.target.value })}
          placeholder="City"
        />
        <button
          type="button"
          onClick={detect}
          disabled={disabled || geoStatus === 'detecting'}
          title="Use my current location"
          className="shrink-0 rounded-xl border px-3 py-2.5 text-sm transition disabled:cursor-not-allowed disabled:opacity-50"
          style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}
        >
          {geoStatus === 'detecting' ? '…' : '📍'}
        </button>
      </div>

      <input
        className="field sm:flex-1"
        disabled={disabled}
        value={settings.interests}
        onChange={(e) => onChange({ ...settings, interests: e.target.value })}
        placeholder="Interests (comma-separated)"
      />

      <select
        className="field sm:w-40"
        disabled={disabled}
        value={settings.tone}
        onChange={(e) => onChange({ ...settings, tone: e.target.value })}
      >
        {TONES.map((t) => (
          <option key={t} value={t}>
            {t[0].toUpperCase() + t.slice(1)}
          </option>
        ))}
      </select>

      {geoStatus === 'denied' && denyReason && (
        <p className="text-xs sm:basis-full" style={{ color: 'var(--text-muted)' }}>
          {DENY_REASON_LABEL[denyReason]} — using the city above instead.
        </p>
      )}
    </div>
  )
}
