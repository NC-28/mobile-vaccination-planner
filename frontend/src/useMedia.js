import { useCallback, useSyncExternalStore } from 'react'

// the width where the layout changes, as in values.css
export const PHONE = '(max-width: 719px)'

// whether a media query fits now
export default function useMedia(query) {
  const subscribe = useCallback((listener) => {
    const media = window.matchMedia(query)
    media.addEventListener('change', listener)
    return () => media.removeEventListener('change', listener)
  }, [query])
  return useSyncExternalStore(subscribe, () => window.matchMedia(query).matches)
}
