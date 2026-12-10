import { DASHBOARD_TABS } from '../utils/assistantEngine.js';

const TAB_ICONS = {
    overview: (
        <>
            <rect x="3" y="3" width="8" height="8" rx="1.5" />
            <rect x="13" y="3" width="8" height="5" rx="1.5" />
            <rect x="13" y="10" width="8" height="11" rx="1.5" />
            <rect x="3" y="13" width="8" height="8" rx="1.5" />
        </>
    ),
};

function NavigationTabs({ activeSection, onSelectSection }) {
    return (
        <div className="sidebar-nav-links">
            {DASHBOARD_TABS.filter((section) => section.id === 'overview').map((section) => {
                const isActive = activeSection === section.id;
                return (
                    <button
                        key={section.id}
                        type="button"
                        aria-current={isActive ? 'location' : undefined}
                        className={`sidebar-nav-link ${isActive ? 'active' : ''}`}
                        title={section.label}
                        onClick={() => onSelectSection(section.id, section.sectionId)}
                    >
                        <svg
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.8"
                            aria-hidden="true"
                        >
                            {TAB_ICONS[section.id]}
                        </svg>
                        <span>{section.label}</span>
                    </button>
                );
            })}
        </div>
    );
}

export default NavigationTabs;
