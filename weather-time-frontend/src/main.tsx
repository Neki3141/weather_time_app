import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/app.css'
import App from './App.tsx'
import { AppServices } from './app/AppServices'
import { ServicesContext } from './app/ServicesContext'

// Create every service once, then hand them to the whole component tree.
const services = new AppServices()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ServicesContext value={services}>
      <App />
    </ServicesContext>
  </StrictMode>,
)
