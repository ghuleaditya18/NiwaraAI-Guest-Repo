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
    'guest-assistant': (
        <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" />
    ),
    'voice-assistant': (
        <>
            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
            <line x1="12" y1="19" x2="12" y2="22" />
        </>
    ),
    'hotel-information': (
        <>
            <circle cx="12" cy="12" r="9" />
            <path d="M12 11v6" />
            <path d="M12 7h.01" />
        </>
    ),
};

function NavigationTabs({ activeTab, onSelectTab, orientation = 'vertical', idPrefix = '' }) {
    const handleKeyDown = (event, index) => {
        const isVertical = orientation === 'vertical';
        const prevKey = isVertical ? 'ArrowUp' : 'ArrowLeft';
        const nextKey = isVertical ? 'ArrowDown' : 'ArrowRight';

        let targetIndex = null;
        if (event.key === nextKey) {
            targetIndex = (index + 1) % DASHBOARD_TABS.length;
        } else if (event.key === prevKey) {
            targetIndex = (index - 1 + DASHBOARD_TABS.length) % DASHBOARD_TABS.length;
        } else if (event.key === 'Home') {
            targetIndex = 0;
        } else if (event.key === 'End') {
            targetIndex = DASHBOARD_TABS.length - 1;
        }

        if (targetIndex !== null) {
            event.preventDefault();
            const targetTab = DASHBOARD_TABS[targetIndex];
            onSelectTab(targetTab.id);
            document.getElementById(`${idPrefix}${targetTab.tabId}`)?.focus();
        }
    };

    return (
        <div
            className="sidebar-nav-links"
            role="tablist"
            aria-label="Dashboard sections"
            aria-orientation={orientation}
        >
            {DASHBOARD_TABS.map((tab, index) => {
                const isActive = activeTab === tab.id;
                return (
                    <button
                        key={tab.id}
                        id={`${idPrefix}${tab.tabId}`}
                        type="button"
                        role="tab"
                        aria-selected={isActive}
                        aria-controls={tab.panelId}
                        tabIndex={isActive ? 0 : -1}
                        className={`sidebar-nav-link ${isActive ? 'active' : ''}`}
                        title={tab.label}
                        onClick={() => onSelectTab(tab.id)}
                        onKeyDown={(event) => handleKeyDown(event, index)}
                    >
                        <svg
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.8"
                            aria-hidden="true"
                        >
                            {TAB_ICONS[tab.id]}
                        </svg>
                        <span>{tab.label}</span>
                    </button>
                );
            })}
        </div>
    );
}

export default NavigationTabs;
