import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useGeolocation } from './useGeolocation'

function mockGeolocation(errorCode: number) {
  vi.stubGlobal('navigator', {
    geolocation: {
      getCurrentPosition: (
        _success: PositionCallback,
        error: PositionErrorCallback,
      ) => {
        error({ code: errorCode, message: 'simulated', PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3 } as GeolocationPositionError)
      },
    },
  })
}

describe('useGeolocation', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('does not request permission until detect() is called', () => {
    mockGeolocation(1)
    const { result } = renderHook(() => useGeolocation())
    expect(result.current.status).toBe('idle')
  })

  it('reports a permission-specific reason when the user denies access', async () => {
    mockGeolocation(1) // PERMISSION_DENIED
    const { result } = renderHook(() => useGeolocation())
    act(() => result.current.detect())
    await waitFor(() => expect(result.current.status).toBe('denied'))
    expect(result.current.denyReason).toBe('permission')
  })

  it('reports an unavailable-specific reason when the OS/device has no location provider', async () => {
    mockGeolocation(2) // POSITION_UNAVAILABLE
    const { result } = renderHook(() => useGeolocation())
    act(() => result.current.detect())
    await waitFor(() => expect(result.current.status).toBe('denied'))
    expect(result.current.denyReason).toBe('unavailable')
  })

  it('reports a timeout-specific reason when the request times out', async () => {
    mockGeolocation(3) // TIMEOUT
    const { result } = renderHook(() => useGeolocation())
    act(() => result.current.detect())
    await waitFor(() => expect(result.current.status).toBe('denied'))
    expect(result.current.denyReason).toBe('timeout')
  })
})
