import Card from '../../components/Card/Card'
import HealthBadge from '../../components/HealthBadge/HealthBadge'
import UserBar from '../../components/UserBar/UserBar'

/** The frame: header, server status, user, and one card per section (filled in Tasks 5–8). */
export default function DashboardPage() {
  return (
    <main>
      <h1>Weather Clock</h1>
      <HealthBadge />
      <UserBar />

      <Card title="Display">
        <p className="muted">Layout, rotate and poll go here.</p>
      </Card>

      <Card title="Places">
        <p className="muted">Places and city search go here.</p>
      </Card>

      <Card title="Preview">
        <p className="muted">The clock preview goes here.</p>
      </Card>
    </main>
  )
}
