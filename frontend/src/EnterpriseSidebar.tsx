import { useEffect, useState } from 'react'
import { NAV_SECTIONS, type NavSectionId, type ModuleStatus } from './nav'

interface Props {
  collapsed: boolean
  section: NavSectionId
  itemId: string | null
  onToggleCollapsed: () => void
  onNavigate: (section: NavSectionId, itemId?: string) => void
}

const STATUS_LABEL: Record<ModuleStatus, string> = {
  live: 'Live',
  partial: 'Beta',
  planned: 'Soon',
}

export function EnterpriseSidebar({
  collapsed,
  section,
  itemId,
  onToggleCollapsed,
  onNavigate,
}: Props) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>(() => ({
    [section]: true,
  }))

  useEffect(() => {
    setExpanded((e) => (e[section] ? e : { ...e, [section]: true }))
  }, [section])

  const active = section

  return (
    <nav className={`ent-sidebar ${collapsed ? 'collapsed' : ''}`}>
      <div className="ent-sidebar-head">
        {!collapsed && (
          <div>
            <div className="ent-product">PipeFlow Nexus</div>
            <div className="ent-edition">Enterprise PLM</div>
          </div>
        )}
        <button
          type="button"
          className="ent-collapse"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          onClick={onToggleCollapsed}
        >
          {collapsed ? '»' : '«'}
        </button>
      </div>

      <div className="ent-nav-scroll">
        {NAV_SECTIONS.map((sec) => {
          const isOpen = !!expanded[sec.id]
          const isActive = active === sec.id
          return (
            <div key={sec.id} className={`ent-section ${isActive ? 'active' : ''}`}>
              <button
                type="button"
                className="ent-section-btn"
                title={sec.label}
                onClick={() => {
                  const first = sec.items[0]?.id
                  if (isActive && isOpen) {
                    // Same section already open → collapse
                    setExpanded((e) => ({ ...e, [sec.id]: false }))
                  } else {
                    setExpanded((e) => ({ ...e, [sec.id]: true }))
                    onNavigate(sec.id, first)
                  }
                }}
              >
                <span className="ent-icon">{sec.icon}</span>
                {!collapsed && (
                  <>
                    <span className="ent-label">{sec.label}</span>
                    <span className={`ent-badge ${sec.status}`}>{STATUS_LABEL[sec.status]}</span>
                  </>
                )}
              </button>
              {!collapsed && isOpen && (
                <ul className="ent-items">
                  {sec.items.map((item) => (
                    <li key={item.id}>
                      <button
                        type="button"
                        className={
                          isActive && itemId === item.id ? 'ent-item active' : 'ent-item'
                        }
                        onClick={(ev) => {
                          ev.stopPropagation()
                          setExpanded((e) => ({ ...e, [sec.id]: true }))
                          onNavigate(sec.id, item.id)
                        }}
                      >
                        {item.label}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )
        })}
      </div>
    </nav>
  )
}
