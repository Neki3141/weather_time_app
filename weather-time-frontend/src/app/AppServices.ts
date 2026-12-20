import { ApiClient } from '../api/ApiClient'
import { AuthService } from '../auth/AuthService'
import { TokenStore } from '../auth/TokenStore'
import { Router } from '../routing/Router'
import { HealthService } from '../services/HealthService'
import { SettingsService } from '../services/SettingsService'
import { PlacesService } from '../services/PlacesService'
import { DisplayService } from '../services/DisplayService'

/**
 * Builds every service once and wires them together.
 *
 * This is "dependency injection" by hand: each class gets what it needs through
 * its constructor, and this is the only place that decides which object goes where.
 */
export class AppServices {
  readonly tokens = new TokenStore(sessionStorage)
  readonly api = new ApiClient(this.tokens)
  readonly router = new Router()
  readonly auth = new AuthService(this.api, this.tokens)
  readonly health = new HealthService()
  readonly settings = new SettingsService(this.api)
  readonly places = new PlacesService(this.api)
  readonly display = new DisplayService(this.api)
}
