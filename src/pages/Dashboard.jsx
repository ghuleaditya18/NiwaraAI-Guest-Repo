import { useEffect, useRef, useState } from 'react';
import AssistantSection from '../components/AssistantSection.jsx';
import ChatWindow from '../components/ChatWindow.jsx';
import HotelInformation from '../components/HotelInformation.jsx';
import NavigationTabs from '../components/NavigationTabs.jsx';
import VoiceAssistant from '../components/VoiceAssistant.jsx';
import {
    analyzeGuestMessage,
    DASHBOARD_TABS,
    executeSimulatedTool,
} from '../utils/assistantEngine.js';

const INFORMATION_CARDS = [
    {
        category: 'CONNECTIVITY',
        title: 'Wi-Fi Access',
        description:
            'Need the network name or password? Our front desk team can assist you.',
        actionLabel: 'Get Wi-Fi details',
        prompt: 'Is Wi-Fi available?',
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
        prompt: 'What is the check-out time?',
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
        prompt: 'What time is breakfast?',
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

function createInitialMessages() {
    return [
        {
            id: 'welcome-msg',
            sender: 'assistant',
            badge: 'Welcome',
            timestamp: 'Now',
            text: 'Welcome to The Regal Crown Guest Assistant. Ask about breakfast, check-in/check-out times, Wi-Fi, or try requesting an extra towel to preview our simulated housekeeping confirmation.',
        },
    ];
}

function getCurrentTimeLabel() {
    return new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
    });
}

function Dashboard() {
    const [activeTab, setActiveTab] = useState('overview');
    const [sidebarWidth, setSidebarWidth] = useState(236);
    const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
    const [isResizing, setIsResizing] = useState(false);

    const [messages, setMessages] = useState(createInitialMessages);
    const [pendingTool, setPendingTool] = useState(null);

    const mobileDrawerRef = useRef(null);
    const messageIdRef = useRef(1);

    const nextMessageId = (prefix) => {
        messageIdRef.current += 1;
        return `${prefix}-${messageIdRef.current}`;
    };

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

    const handleSelectTab = (tabId) => {
        setActiveTab(tabId);
        if (mobileDrawerRef.current?.open) {
            mobileDrawerRef.current.open = false;
        }
    };

    const handleConfirmTool = (toolToExecute) => {
        if (!toolToExecute) {
            return;
        }
        const result = executeSimulatedTool(
            toolToExecute.toolName,
            toolToExecute.args,
            { confirmed: true }
        );

        setPendingTool(null);

        if (result.success) {
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('ticket'),
                    sender: 'system',
                    variant: 'ticket',
                    badge: 'Simulated Tool Result',
                    timestamp: getCurrentTimeLabel(),
                    text: result.message,
                    ticket: result,
                },
            ]);
        } else {
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('error'),
                    sender: 'system',
                    variant: 'escalation',
                    badge: 'Validation Error',
                    timestamp: getCurrentTimeLabel(),
                    text: result.message,
                },
            ]);
        }
    };

    const handleCancelTool = (toolToCancel) => {
        if (!toolToCancel) {
            return;
        }
        setPendingTool(null);
        setMessages((prev) => [
            ...prev,
            {
                id: nextMessageId('cancel'),
                sender: 'assistant',
                badge: 'Cancelled',
                timestamp: getCurrentTimeLabel(),
                text: `Okay, I cancelled the simulated housekeeping request for ${toolToCancel.args.item}. Let me know if you need anything else.`,
            },
        ]);
    };

    const handleSendMessage = (rawText) => {
        const trimmed = rawText.trim();
        if (!trimmed) {
            return;
        }

        const timeLabel = getCurrentTimeLabel();
        const guestMsg = {
            id: nextMessageId('guest'),
            sender: 'guest',
            timestamp: timeLabel,
            text: trimmed,
        };

        const normalized = trimmed.toLowerCase();

        // Allow text confirmation/cancellation when a tool call is awaiting confirmation
        if (pendingTool) {
            if (['yes', 'confirm', 'go ahead', 'please do', 'ok', 'okay'].includes(normalized)) {
                setMessages((prev) => [...prev, guestMsg]);
                handleConfirmTool(pendingTool);
                return;
            }
            if (['no', 'cancel', 'stop', 'never mind', 'nevermind'].includes(normalized)) {
                setMessages((prev) => [...prev, guestMsg]);
                handleCancelTool(pendingTool);
                return;
            }
        }

        const analysis = analyzeGuestMessage(trimmed);

        if (analysis.kind === 'tool_confirmation') {
            const pendingId = nextMessageId('pending');
            const newPending = {
                id: pendingId,
                toolName: analysis.toolName,
                args: analysis.args,
            };
            setPendingTool(newPending);
            setMessages((prev) => [
                ...prev,
                guestMsg,
                {
                    id: nextMessageId('assistant'),
                    sender: 'assistant',
                    variant: 'confirmation',
                    badge: 'Confirmation Required',
                    timestamp: timeLabel,
                    text: analysis.reply,
                    pendingTool: newPending,
                },
            ]);
            return;
        }

        if (analysis.kind === 'escalation') {
            setPendingTool(null);
            setMessages((prev) => [
                ...prev,
                guestMsg,
                {
                    id: nextMessageId('escalation'),
                    sender: 'system',
                    variant: 'escalation',
                    badge: analysis.escalationLabel,
                    timestamp: timeLabel,
                    text: analysis.reply,
                },
            ]);
            return;
        }

        setMessages((prev) => [
            ...prev,
            guestMsg,
            {
                id: nextMessageId('assistant'),
                sender: 'assistant',
                badge: analysis.kind === 'faq' ? `FAQ · ${analysis.category}` : 'Fallback',
                timestamp: timeLabel,
                text: analysis.reply,
            },
        ]);
    };

    const handleAskInChat = (promptText) => {
        setActiveTab('guest-assistant');
        handleSendMessage(promptText);
    };

    const handleResetChat = () => {
        setPendingTool(null);
        setMessages(createInitialMessages());
    };

    const currentTabMeta =
        DASHBOARD_TABS.find((tab) => tab.id === activeTab) || DASHBOARD_TABS[0];

    return (
        <div
            className={`app-shell${isResizing ? ' is-resizing' : ''}`}
            style={{ '--sidebar-width': `${isSidebarCollapsed ? 76 : sidebarWidth}px` }}
        >
            <a href="#main-content" className="skip-link">
                Skip to main content
            </a>

            {/* SIDEBAR */}
            <aside
                className={`sidebar${isSidebarCollapsed ? ' is-collapsed' : ''}`}
                aria-label="Primary sidebar"
            >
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
                            <svg
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2"
                                aria-hidden="true"
                            >
                                <path d="M4 6h16M4 12h16M4 18h16" />
                            </svg>
                        </button>

                        <details className="mobile-nav-drawer" ref={mobileDrawerRef}>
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
                                <NavigationTabs
                                    activeTab={activeTab}
                                    onSelectTab={handleSelectTab}
                                    orientation="vertical"
                                    idPrefix="mobile-"
                                />
                            </nav>
                        </details>
                    </div>

                    <nav
                        id="sidebar-navigation"
                        className="sidebar-navigation"
                        aria-label="Dashboard navigation"
                    >
                        <p className="sidebar-label">WORKSPACE</p>
                        <NavigationTabs
                            activeTab={activeTab}
                            onSelectTab={handleSelectTab}
                            orientation="vertical"
                        />
                    </nav>
                </div>

                <div className="sidebar-bottom">
                    <div className="sidebar-help">
                        <h3>Need assistance?</h3>
                        <p>Our front desk team is available 24/7 to help with your stay.</p>
                        <button
                            type="button"
                            className="sidebar-help-link"
                            onClick={() => handleAskInChat('Is reception available at night?')}
                        >
                            <span>Ask Front Desk</span>
                            <span className="btn-arrow" aria-hidden="true">→</span>
                        </button>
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
                {/* TOP HEADER */}
                <header className="topbar">
                    <div className="topbar-property">
                        <span>YOUR PROPERTY</span>
                        <strong>The Regal Crown</strong>
                    </div>
                    <div className="topbar-right">
                        <div className="portal-badge">
                            <span className="portal-dot" aria-hidden="true"></span>
                            <span>{currentTabMeta.label}</span>
                        </div>
                    </div>
                </header>

                {/* MAIN DASHBOARD */}
                <main className="dashboard-content" id="main-content">
                    <section className="page-heading" aria-labelledby="page-title">
                        <span className="eyebrow">{currentTabMeta.label.toUpperCase()}</span>
                        <h1 id="page-title">Guest Dashboard</h1>
                        <p>
                            Everything you need to make your stay comfortable and memorable.
                        </p>
                    </section>

                    <div
                        role="tabpanel"
                        id={currentTabMeta.panelId}
                        aria-labelledby={currentTabMeta.tabId}
                        className="tab-panel-content"
                    >
                        {activeTab === 'overview' && (
                            <>
                                {/* WELCOME SECTION */}
                                <section
                                    className="welcome-banner"
                                    aria-labelledby="welcome-heading"
                                >
                                    <div className="welcome-content">
                                        <span className="eyebrow">WELCOME TO THE REGAL CROWN</span>
                                        <h2 id="welcome-heading">Make yourself at home.</h2>
                                        <p>
                                            Discover hotel information, explore available services
                                            and get assistance throughout your stay.
                                        </p>
                                        <div className="welcome-actions">
                                            <button
                                                type="button"
                                                className="welcome-action"
                                                onClick={() => handleSelectTab('guest-assistant')}
                                            >
                                                <span>Ask Niwara</span>
                                                <span className="btn-arrow" aria-hidden="true">→</span>
                                            </button>
                                            <button
                                                type="button"
                                                className="welcome-secondary-action"
                                                onClick={() => handleSelectTab('hotel-information')}
                                            >
                                                <span>Quick Essentials</span>
                                                <span className="btn-arrow" aria-hidden="true">→</span>
                                            </button>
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
                                        {INFORMATION_CARDS.map(
                                            ({
                                                category,
                                                title,
                                                description,
                                                actionLabel,
                                                prompt,
                                                icon,
                                            }) => (
                                                <article className="info-card" key={title}>
                                                    <div className="info-card-top">
                                                        <div
                                                            className="info-icon"
                                                            aria-hidden="true"
                                                        >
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
                                                        <span className="info-category">
                                                            {category}
                                                        </span>
                                                    </div>

                                                    <div className="info-card-content">
                                                        <h3>{title}</h3>
                                                        <p>{description}</p>
                                                    </div>

                                                    <button
                                                        type="button"
                                                        className="info-card-action"
                                                        onClick={() => handleAskInChat(prompt)}
                                                    >
                                                        <span>{actionLabel}</span>
                                                        <span
                                                            className="btn-arrow"
                                                            aria-hidden="true"
                                                        >
                                                            →
                                                        </span>
                                                    </button>
                                                </article>
                                            )
                                        )}
                                    </div>
                                </section>

                                {/* OVERVIEW ASSISTANT PREVIEW */}
                                <AssistantSection onAskInChat={handleAskInChat} />
                            </>
                        )}

                        {activeTab === 'guest-assistant' && (
                            <ChatWindow
                                messages={messages}
                                pendingTool={pendingTool}
                                onSendMessage={handleSendMessage}
                                onConfirmTool={handleConfirmTool}
                                onCancelTool={handleCancelTool}
                                onResetChat={handleResetChat}
                            />
                        )}

                        {activeTab === 'voice-assistant' && <VoiceAssistant />}

                        {activeTab === 'hotel-information' && (
                            <HotelInformation onAskInChat={handleAskInChat} />
                        )}
                    </div>
                </main>

                {/* FOOTER */}
                <footer className="dashboard-footer" id="front-desk">
                    <div className="footer-content">
                        <strong>Need personal assistance?</strong>
                        <p>Reception is available 24/7 for help with your stay.</p>
                    </div>

                    <button
                        type="button"
                        className="footer-contact"
                        onClick={() => handleSelectTab('overview')}
                    >
                        <span>Back to Overview</span>
                        <span aria-hidden="true">↑</span>
                    </button>
                </footer>
            </div>
        </div>
    );
}

export default Dashboard;
