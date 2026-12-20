import { useSyncExternalStore } from 'react'
import type { Observable } from '../core/Observable'

/** Re-render the component whenever `o` calls notify(). */
export function useObservable(o: Observable): void {
  useSyncExternalStore(o.subscribe, () => o.version)
}
