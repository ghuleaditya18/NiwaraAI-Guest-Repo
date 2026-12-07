import AssistantSection from '../components/AssistantSection.jsx';
import { useEffect, useState } from 'react';

const INFORMATION_CARDS = [
    {
        category: 'CONNECTIVITY',
        title: 'Wi-Fi Access',
        description:
            'Need the network name or password? Our front desk team can assist you.',
        actionLabel: 'Get Wi-Fi details',
        href: '#ask-niwara',
        icon: (
            <>
                <path d="M2 8.8a15 15 0 0 1 20 0" />
                <path d="M5 12a10.5 10.5 0 0 1 14 0" />
                <path d="M8.5 15.5a5.5 5.5 0 0 1 7 0" />
                <circle cx="12" cy="19" r="1" />
            </>
        ),
    },
    {
        category: 'DEPARTURE',
        title: 'Check-out Details',
        description:
            'Check your booking details or contact reception for your confirmed departure time.',
        actionLabel: 'Contact reception',
        href: '#front-desk',
        icon: (
            <>
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
            </>
        ),
    },
    {
        category: 'DINING',
        title: 'Breakfast',
        description:
            'Looking for breakfast timings and dining information? Please contact reception.',
        actionLabel: 'Dining information',
        href: '#ask-niwara',
        icon: (
            <>
                <path d="M4 10h16" />
                <path d="M5 10v9h14v-9" />
                <path d="M8 10c0-3 2-5 4-5s4 2 4 5" />
                <path d="M2 21h20" />
            </>
        ),
    },
];

function NavigationLinks() {
    return (
        <ul className="sidebar-nav-links">
            <li>
                <a href="#overview" className="sidebar-nav-link active" aria-current="page">
                    <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                        aria-hidden="true"
                    >
                        <rect x="3" y="3" width="8" height="8" rx="1.5" />
                        <rect x="13" y="3" width="8" height="5" rx="1.5" />
                        <rect x="13" y="10" width="8" height="11" rx="1.5" />
                        <rect x="3" y="13" width="8" height="8" rx="1.5" />
                    </svg>
                    <span>Overview</span>
                </a>
            </li>
        </ul>
    );
}

function Dashboard() {
    const [sidebarWidth, setSidebarWidth] = useState(236);
    const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
    const [isResizing, setIsResizing] = useState(false);

    useEffect(() => {
        if (!isResizing) return undefined;

        const handlePointerMove = (event) => {
            setIsSidebarCollapsed(false);
            setSidebarWidth(Math.min(320, Math.max(180, event.clientX)));
        };
        const handlePointerUp = () => setIsResizing(false);

        window.addEventListener('pointermove', handlePointerMove);
        window.addEventListener('pointerup', handlePointerUp);
        return () => {
            window.removeEventListener('pointermove', handlePointerMove);
            window.removeEventListener('pointerup', handlePointerUp);
        };
    }, [isResizing]);

    const handleResizerKeyDown = (event) => {
        if (event.key === 'ArrowLeft') {
            event.preventDefault();
            setIsSidebarCollapsed(false);
            setSidebarWidth((width) => Math.max(180, width - 12));
        } else if (event.key === 'ArrowRight') {
            event.preventDefault();
            setIsSidebarCollapsed(false);
            setSidebarWidth((width) => Math.min(320, width + 12));
        }
    };

    return (
        <div className={`app-shell${isResizing ? ' is-resizing' : ''}`} style={{ '--sidebar-width': `${isSidebarCollapsed ? 76 : sidebarWidth}px` }}>
            <a href="#overview" className="skip-link">
                Skip to main content
            </a>

            {/* SIDEBAR */}
            <aside className={`sidebar${isSidebarCollapsed ? ' is-collapsed' : ''}`} aria-label="Primary sidebar">
                <div className="sidebar-top">
                    <div className="sidebar-header">
                        <div className="sidebar-brand">
                            <div className="sidebar-logo" aria-hidden="true">
                                N
                            </div>
                            <div className="sidebar-brand-text">
                                <strong>NIWARA</strong>
                                <span>GUEST EXPERIENCE</span>
                            </div>
                        </div>

                        <button
                            type="button"
                            className="sidebar-collapse-button"
                            onClick={() => setIsSidebarCollapsed((collapsed) => !collapsed)}
                            aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                            aria-expanded={!isSidebarCollapsed}
                            aria-controls="sidebar-navigation"
                            title={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                        >
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                                <path d={isSidebarCollapsed ? 'M9 18l6-6-6-6' : 'M15 18l-6-6 6-6'} />
                            </svg>
                        </button>

                        <details className="mobile-nav-drawer">
                            <summary className="mobile-nav-summary">
                                <svg
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2"
                                    aria-hidden="true"
                                >
                                    <path d="M4 7h16" />
                                    <path d="M4 12h16" />
                                    <path d="M4 17h16" />
                                </svg>
                                <span>Menu</span>
                            </summary>
                            <nav className="mobile-nav-panel" aria-label="Mobile navigation">
                                <NavigationLinks />
                            </nav>
                        </details>
                    </div>

                    <nav id="sidebar-navigation" className="sidebar-navigation" aria-label="Dashboard navigation">
                        <p className="sidebar-label">WORKSPACE</p>
                        <NavigationLinks />
                    </nav>
                </div>

                <div className="sidebar-bottom">
                    <div className="sidebar-help">
                        <h3>Need assistance?</h3>
                        <p>Our front desk team is available to help with your stay.</p>
                        <a href="#front-desk" className="sidebar-help-link">
                            <span>Contact Front Desk</span>
                            <span className="btn-arrow" aria-hidden="true">→</span>
                        </a>
                    </div>
                </div>
                <button
                    type="button"
                    className="sidebar-resizer"
                    onPointerDown={(event) => {
                        event.preventDefault();
                        setIsResizing(true);
                    }}
                    onDoubleClick={() => {
                        setIsSidebarCollapsed(false);
                        setSidebarWidth(236);
                    }}
                    onKeyDown={handleResizerKeyDown}
                    role="separator"
                    aria-label="Resize sidebar"
                    aria-orientation="vertical"
                    aria-valuemin={180}
                    aria-valuemax={320}
                    aria-valuenow={sidebarWidth}
                    title="Drag to resize sidebar; double-click to reset"
                />
            </aside>

            {/* MAIN COLUMN */}
            <div className="main-column">
                {/* MAIN DASHBOARD */}
                <main className="dashboard-content" id="overview">
                    {/* PAGE HEADING */}
                    <section className="page-heading" aria-labelledby="page-title">
                        <span className="eyebrow">OVERVIEW </span>
                        <h1 id="page-title">Guest Dashboard</h1>
                        <p>
                            Everything you need to make your stay comfortable and memorable.
                        </p>
                    </section>

                    {/* WELCOME SECTION */}
                    <section className="welcome-banner" aria-labelledby="welcome-heading">
                        <div className="welcome-content">
                            <span className="eyebrow">WELCOME TO THE REGAL CROWN</span>
                            <h2 id="welcome-heading">Make yourself at home.</h2>
                            <p>
                                Discover hotel information, explore available services and get
                                assistance throughout your stay.
                            </p>
                            <div className="welcome-actions">
                                <a href="#ask-niwara" className="welcome-action">
                                    <span>Ask Niwara</span>
                                    <span className="btn-arrow" aria-hidden="true">→</span>
                                </a>
                                <a href="#hotel-information" className="welcome-secondary-action">
                                    <span>Quick Essentials</span>
                                    <span className="btn-arrow btn-arrow-down" aria-hidden="true">↓</span>
                                </a>
                            </div>
                        </div>

                        <div className="welcome-note">
                            <div className="welcome-note-header">
                                <div className="welcome-note-icon" aria-hidden="true">
                                    <svg
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.7"
                                        aria-hidden="true"
                                    >
                                        <path d="M12 3l2.3 5.7L20 11l-5.7 2.3L12 19l-2.3-5.7L4 11l5.7-2.3L12 3z" />
                                    </svg>
                                </div>
                                <span>YOUR GUEST COMPANION</span>
                            </div>
                            <p>A better stay begins with the right information.</p>
                            <div className="welcome-note-status">
                                <span className="welcome-note-dot" aria-hidden="true"></span>
                                <span>24/7 Concierge Ready</span>
                            </div>
                        </div>
                    </section>

                    {/* HOTEL INFORMATION CARDS */}
                    <section
                        className="dashboard-section"
                        id="hotel-information"
                        aria-labelledby="hotel-info-heading"
                    >
                        <div className="section-title-group">
                            <span className="eyebrow">HOTEL ESSENTIALS</span>
                            <h2 id="hotel-info-heading">Quick Information</h2>
                            <p>Useful details to help you during your stay.</p>
                        </div>

                        <div className="info-grid">
                            {INFORMATION_CARDS.map(({ category, title, description, actionLabel, href, icon }) => (
                                <article className="info-card" key={title}>
                                    <div className="info-card-top">
                                        <div className="info-icon" aria-hidden="true">
                                            <svg
                                                viewBox="0 0 24 24"
                                                fill="none"
                                                stroke="currentColor"
                                                strokeWidth="1.8"
                                                aria-hidden="true"
                                            >
                                                {icon}
                                            </svg>
                                        </div>
                                        <span className="info-category">{category}</span>
                                    </div>

                                    <div className="info-card-content">
                                        <h3>{title}</h3>
                                        <p>{description}</p>
                                    </div>

                                    <a href={href} className="info-card-action">
                                        <span>{actionLabel}</span>
                                        <span className="btn-arrow" aria-hidden="true">→</span>
                                    </a>
                                </article>
                            ))}
                        </div>
                    </section>

                    {/* ASSISTANT SECTION */}
                    <AssistantSection />
                </main>
            </div>
        </div>
    );
}

export default Dashboard;
