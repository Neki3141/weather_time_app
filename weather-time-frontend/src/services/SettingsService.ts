import type { ApiClient } from '../api/ApiClient'
import type { Settings, SettingsPatch } from '../api/types'

/** Display settings: layout (1|2), rotate and poll seconds, plus the configured places. */
export class SettingsService {
  private api: ApiClient

  constructor(api: ApiClient) {
    this.api = api
  }

  get(): Promise<Settings> {
    return this.api.get<Settings>('/api/settings')
  }

  /** Partial update: only the fields you pass change. Values must be numbers (the server rejects "2"). */
  update(patch: SettingsPatch): Promise<Omit<Settings, 'places'>> {
    return this.api.send('PATCH', '/api/settings', patch)
  }
}
