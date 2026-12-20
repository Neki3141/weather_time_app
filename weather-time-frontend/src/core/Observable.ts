/**
 * Base class for objects whose state React should follow (TokenStore, Router).
 *
 * This is the "observer pattern": listeners subscribe, the object calls notify()
 * when its state changes. `version` goes up on each change, so React's
 * useSyncExternalStore can tell that something changed (see hooks/useObservable).
 */
export abstract class Observable {
  private listeners = new Set<() => void>()
  private _version = 0

  /** Returns a function that unsubscribes. Arrow function → `this` stays bound when React calls it. */
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => { this.listeners.delete(listener) }
  }

  get version(): number {
    return this._version
  }

  protected notify(): void {
    this._version++
    for (const listener of this.listeners) listener()
  }
}
