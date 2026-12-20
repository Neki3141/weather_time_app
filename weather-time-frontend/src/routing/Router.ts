import { Observable } from '../core/Observable'

type BrowserWindow = Pick<Window, 'location' | 'history' | 'addEventListener'>

/**
 * A tiny router for our two pages, using the browser History API.
 *
 * navigate() changes the address bar without reloading the page; the Back button
 * fires "popstate". Both notify React, which then shows the matching page.
 */
export class Router extends Observable {
  private win: BrowserWindow

  constructor(win: BrowserWindow = window) {
    super()
    this.win = win
    win.addEventListener('popstate', () => this.notify())
  }

  get path(): string {
    return this.win.location.pathname
  }

  navigate(path: string, opts: { replace?: boolean } = {}): void {
    if (path === this.path) return
    if (opts.replace) this.win.history.replaceState(null, '', path)
    else this.win.history.pushState(null, '', path)
    this.notify()
  }
}
