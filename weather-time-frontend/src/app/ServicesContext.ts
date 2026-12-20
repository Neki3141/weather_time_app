import { createContext, useContext } from 'react'
import type { AppServices } from './AppServices'

/** Gives every component access to the one AppServices object (set up in main.tsx). */
export const ServicesContext = createContext<AppServices | null>(null)

export function useServices(): AppServices {
  const services = useContext(ServicesContext)
  if (!services) throw new Error('useServices() must be used inside <ServicesContext>')
  return services
}
