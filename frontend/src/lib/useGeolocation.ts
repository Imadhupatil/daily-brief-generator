import { useEffect, useRef, useState } from 'react'

export type GeolocationStatus = 'detecting' | 'granted' | 'denied'
export type GeolocationDenyReason = 'permission' | 'unavailable' | 'timeout' | 'unsupported'

export interface GeolocationResult {
  status: GeolocationStatus
  coords: { lat: number; lon: number } | null
  denyReason: GeolocationDenyReason | null
}

function toDenyReason(code: number): GeolocationDenyReason {
  if (code === 1) return 'permission'
  if (code === 2) return 'unavailable'
  return 'timeout'
}

/**
 * Requests the browser's Geolocation permission once, on mount. Falls
 * back to 'denied' (so the caller can show a manual city input instead)
 * whenever permission is refused or the API isn't available at all.
 * denyReason differentiates WHY, since "permission" (fixable in browser
 * or OS settings) and "unavailable"/"timeout" (a device/network issue)
 * call for different guidance to the person testing it.
 */
export function useGeolocation(): GeolocationResult {
  const [status, setStatus] = useState<GeolocationStatus>('detecting')
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null)
  const [denyReason, setDenyReason] = useState<GeolocationDenyReason | null>(null)
  // Guards against React StrictMode's double effect-invoke firing two
  // concurrent getCurrentPosition calls (and, in effect, two permission
  // prompts racing each other) in development.
  const requested = useRef(false)

  useEffect(() => {
    if (requested.current) return
    requested.current = true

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

  return { status, coords, denyReason }
}
