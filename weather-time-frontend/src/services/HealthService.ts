/** Is the backend up? GET /health needs no login, so it does not use ApiClient. */
export class HealthService {
  private fetchFn: typeof fetch

  constructor(fetchFn: typeof fetch = (...args) => fetch(...args)) {
    this.fetchFn = fetchFn
  }

  async check(): Promise<boolean> {
    try {
      const response = await this.fetchFn('/health')
      if (!response.ok) return false
      const body = await response.json()
      return body.ok === true
    } catch {
      return false   // server off / no network
    }
  }
}
