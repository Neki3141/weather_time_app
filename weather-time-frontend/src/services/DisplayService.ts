import type { ApiClient } from '../api/ApiClient'
import type { DisplayPayload } from '../api/types'

/** GET /api/display: the exact contract v1 JSON the Arduino gets (an admin token works too). */
export class DisplayService {
  private api: ApiClient

  constructor(api: ApiClient) {
    this.api = api
  }

  get(): Promise<DisplayPayload> {
    return this.api.get<DisplayPayload>('/api/display')
  }
}
