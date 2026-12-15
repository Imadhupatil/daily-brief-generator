import { useCallback, useState } from 'react'

export type GeolocationStatus = 'idle' | 'detecting' | 'granted' | 'denied'
export type GeolocationDenyReason = 'permission' | 'unavailable' | 'timeout' | 'unsupported'

export interface GeolocationResult {
  status: GeolocationStatus
  coords: { lat: number; lon: number } | null
  denyReason: GeolocationDenyReason | null
  detect: () => void
}

function toDenyReason(code: number): GeolocationDenyReason {
  if (code === 1) return 'permission'
  if (code === 2) return 'unavailable'
  return 'timeout'
}

/**
 * Requests the browser's Geolocation permission only when detect() is
 * called (e.g. from a "Use my current location" button) rather than on
 * every mount - a default location means the permission prompt no longer
 * fires on its own each time the page loads.
 */
export function useGeolocation(): GeolocationResult {
  const [status, setStatus] = useState<GeolocationStatus>('idle')
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null)
  const [denyReason, setDenyReason] = useState<GeolocationDenyReason | null>(null)

  const detect = useCallback(() => {
    setStatus('detecting')

    if (!('geolocation' in navigator)) {
      setDenyReason('unsupported')
      setStatus('denied')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoords({ lat: position.coords.latitude, lon: position.coords.longitude })
        setStatus('granted')
      },
      (err) => {
        // eslint-disable-next-line no-console
        console.warn('Geolocation failed:', err.code, err.message)
        setDenyReason(toDenyReason(err.code))
        setStatus('denied')
      },
      // Generous timeout: the permission prompt itself counts against
      // this, so a short timeout can fire before the person even
      // finishes clicking "Allow".
      { timeout: 25000, maximumAge: 0 },
    )
  }, [])

  return { status, coords, denyReason, detect }
}
