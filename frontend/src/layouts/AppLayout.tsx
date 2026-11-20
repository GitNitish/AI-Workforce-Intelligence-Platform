import {
  NavLink,
  Outlet,
  useNavigate,
} from 'react-router-dom'
import { useState } from 'react'
import '../App.css'

import { useAuth } from '../auth/useAuth'

type IconName =
  | 'dashboard'
  | 'analytics'
  | 'employees'
  | 'projects'
  | 'requirements'
  | 'recommendations'
  | 'assistant'
  | 'allocations'
  | 'notifications'
  | 'logout'
  | 'login'

const navigationItems: {
  to: string
  label: string
  icon: IconName
}[] = [
  { to: '/', label: 'Dashboard', icon: 'dashboard' },
  { to: '/analytics', label: 'Analytics', icon: 'analytics' },
  { to: '/employees', label: 'Employees', icon: 'employees' },
  { to: '/projects', label: 'Projects', icon: 'projects' },
  { to: '/requirements', label: 'Requirements', icon: 'requirements' },
  { to: '/recommendations', label: 'Recommendations', icon: 'recommendations' },
  { to: '/assistant', label: 'Assistant', icon: 'assistant' },
]

function AppIcon({ name }: { name: IconName }) {
  const common = {
    width: 18,
    height: 18,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.8,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true as const,
  }

  switch (name) {
    case 'dashboard':
      return (
        <svg {...common}>
          <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
          <rect x="13.5" y="3.5" width="7" height="4" rx="1.2" />
          <rect x="13.5" y="10.5" width="7" height="10" rx="1.5" />
          <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
        </svg>
      )
    case 'analytics':
      return (
        <svg {...common}>
          <path d="M4 19.5h16" />
          <path d="M6.5 16V10M12 16V5M17.5 16v-3.5" />
        </svg>
      )
    case 'employees':
      return (
        <svg {...common}>
          <circle cx="9" cy="8" r="3" />
          <path d="M3.5 19c.4-3.1 2.2-4.8 5.5-4.8s5.1 1.7 5.5 4.8" />
          <path d="M16 5.5a3 3 0 0 1 0 5.8M17 14.5c2.1.5 3.3 2 3.5 4.5" />
        </svg>
      )
    case 'projects':
      return (
        <svg {...common}>
          <path d="M4 7.5h6l2 2h8v9.5H4z" />
          <path d="M4 7.5V5h6l2 2.5" />
        </svg>
      )
    case 'requirements':
      return (
        <svg {...common}>
          <path d="M7 3.5h8l4 4V20H7z" />
          <path d="M15 3.5V8h4M10 12h6M10 16h6" />
        </svg>
      )
    case 'recommendations':
      return (
        <svg {...common}>
          <path d="m12 3 2.1 5.1L19 10l-4.9 1.9L12 17l-2.1-5.1L5 10l4.9-1.9z" />
          <path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9z" />
        </svg>
      )
    case 'assistant':
      return (
        <svg {...common}>
          <path d="M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18l-1.8-5.4L4.5 10.8 10.2 9z" />
          <path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7z" />
        </svg>
      )
    case 'allocations':
      return (
        <svg {...common}>
          <rect x="4" y="4" width="16" height="16" rx="2" />
          <path d="M9 4v16M15 4v16" />
        </svg>
      )
    case 'notifications':
      return (
        <svg {...common}>
          <path d="M18 9a6 6 0 0 0-12 0c0 7-2.5 7-2.5 9h17C20.5 16 18 16 18 9Z" />
          <path d="M10 21h4" />
        </svg>
      )
    case 'logout':
      return (
        <svg {...common}>
          <path d="M10 4H5.5A1.5 1.5 0 0 0 4 5.5v13A1.5 1.5 0 0 0 5.5 20H10" />
          <path d="M14 8l4 4-4 4M18 12H9" />
        </svg>
      )
    case 'login':
      return (
        <svg {...common}>
          <path d="M14 4h4.5A1.5 1.5 0 0 1 20 5.5v13a1.5 1.5 0 0 1-1.5 1.5H14" />
          <path d="m10 8-4 4 4 4M6 12h9" />
        </svg>
      )
  }
}

function getUserInitial(username: string): string {
  return username.charAt(0).toUpperCase()
}

function AppLayout() {
  const { user, logout, hasPermission } = useAuth()
  const navigate = useNavigate()

  const [isUserMenuOpen, setIsUserMenuOpen] =
    useState(false)

  const isAdmin = user?.role?.toLowerCase() === 'admin'

  const canViewAllocations =
    hasPermission('allocation.read')

  const username = user?.username ?? 'Guest'
  const role = user?.role ?? 'Guest'
  const userInitial = getUserInitial(username)

  function handleLogout(): void {
    logout()
    setIsUserMenuOpen(false)
    navigate('/login', { replace: true })
  }

  return (
    <div className="app-shell">
      <div className="main-area">
        <header className="topbar">
          <div className="brand">
            <div className="brand-mark">W</div>

            <div>
              <div className="brand-name">WorkForceIQ</div>
              <div className="brand-subtitle">
                Workforce Intelligence
              </div>
            </div>
          </div>

          <div className="topbar-actions">
            <div
              className="environment-badge"
              aria-label="Environment: local"
              title="Local environment"
            >
              LOCAL
            </div>

            <button
              type="button"
              className="notification-button"
              aria-label="Notifications"
              title="Notifications"
            >
              <AppIcon name="notifications" />
              <span className="notification-dot" aria-hidden="true" />
            </button>

            <div className="user-context">
              <button
                type="button"
                className="user-context-button"
                aria-expanded={isUserMenuOpen}
                aria-haspopup="menu"
                aria-label={
                  user
                    ? `Account menu for ${username}`
                    : 'Guest account'
                }
                onClick={() =>
                  setIsUserMenuOpen(
                    (isOpen) => !isOpen,
                  )
                }
              >
                <div className="user-avatar" aria-hidden="true">
                  {userInitial}
                </div>

                <div className="user-details">
                  <strong>{username}</strong>
                  <span>{role}</span>
                </div>

                <span className="user-chevron" aria-hidden="true">
                  {isUserMenuOpen ? '⌃' : '⌄'}
                </span>
              </button>

              {isUserMenuOpen && (
                <div className="user-menu" role="menu">
                  <div className="user-menu-header">
                    <strong>{username}</strong>
                    <span>{role}</span>
                  </div>

                  {user ? (
                    <button
                      type="button"
                      className="user-menu-item"
                      role="menuitem"
                      onClick={handleLogout}
                    >
                      <AppIcon name="logout" />
                      <span>Logout</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="user-menu-item"
                      role="menuitem"
                      onClick={() => {
                        setIsUserMenuOpen(false)
                        navigate('/login')
                      }}
                    >
                      <AppIcon name="login" />
                      <span>Admin Login</span>
                    </button>
                  )}

                  {isAdmin && (
                    <div className="user-menu-header">
                      <span>
                        Administrator access enabled
                      </span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </header>

        <nav
          className="main-navigation"
          aria-label="Main navigation"
        >
          <div className="navigation-group">
            {navigationItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `nav-link${isActive ? ' active' : ''}`
                }
              >
                <span className="nav-icon" aria-hidden="true">
                  <AppIcon name={item.icon} />
                </span>
                <span>{item.label}</span>
              </NavLink>
            ))}

            {canViewAllocations && (
              <NavLink
                to="/allocations"
                className={({ isActive }) =>
                  `nav-link${isActive ? ' active' : ''}`
                }
              >
                <span className="nav-icon" aria-hidden="true">
                  <AppIcon name="allocations" />
                </span>
                <span>Allocations</span>
              </NavLink>
            )}
          </div>
        </nav>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default AppLayout
