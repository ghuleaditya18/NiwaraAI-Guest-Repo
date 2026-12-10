import { useCallback, useEffect, useRef, useState } from 'react';
import ChatWindow from '../components/ChatWindow.jsx';
import HotelInformation from '../components/HotelInformation.jsx';
import NavigationTabs from '../components/NavigationTabs.jsx';
import {
    extractApiErrorMessage,
    fetchHotelProfile,
    fetchKnowledgeDocuments,
    sendAssistantChat,
    submitServiceRequest,
} from '../services/api.js';
import { VOICE_DEMO_SCRIPT } from '../utils/assistantEngine.js';

function getCurrentTimeLabel() {
    return new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
    });
}

function createSessionId() {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
        return `guest-${crypto.randomUUID()}`;
    }
    return `guest-${Date.now()}`;
}

function Dashboard() {
    const [activeSection, setActiveSection] = useState('overview');
    const [sidebarWidth, setSidebarWidth] = useState(236);
    const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
    const [isResizing, setIsResizing] = useState(false);

    const [hotelProfile, setHotelProfile] = useState(null);
    const [knowledgeItems, setKnowledgeItems] = useState([]);
    const [isHotelLoading, setIsHotelLoading] = useState(true);
    const [hotelError, setHotelError] = useState(null);

    const [messages, setMessages] = useState([]);
    const [pendingTool, setPendingTool] = useState(null);
    const [isLoading, setIsLoading] = useState(false);
    const [errorState, setErrorState] = useState(null);
    const [voiceStatus, setVoiceStatus] = useState('idle');

    const mobileDrawerRef = useRef(null);
    const messageIdRef = useRef(0);
    const isLoadingRef = useRef(false);
    const requestSeqRef = useRef(0);
    const abortControllerRef = useRef(null);
    const sessionIdRef = useRef(createSessionId());
    const voiceTimerRef = useRef(null);
    const voiceStepRef = useRef(0);
    const voiceSessionRef = useRef(0);

    const nextMessageId = (prefix) => {
        messageIdRef.current += 1;
        return `${prefix}-${messageIdRef.current}`;
    };

    const clearVoiceTimer = () => {
        if (voiceTimerRef.current) {
            clearTimeout(voiceTimerRef.current);
            voiceTimerRef.current = null;
        }
    };

    const fetchAndApplyHotelData = useCallback(async (signal) => {
        try {
            const [hotelData, knowledgeData] = await Promise.all([
                fetchHotelProfile({ signal }),
                fetchKnowledgeDocuments(null, { signal }),
            ]);
            if (signal?.aborted) {
                return;
            }
            setHotelProfile(hotelData);
            setKnowledgeItems(knowledgeData.items || []);
            setHotelError(null);
        } catch (error) {
            const msg = extractApiErrorMessage(
                error,
                'Could not connect to the Niwara backend to load hotel details.'
            );
            if (msg !== null) {
                setHotelError(msg);
            }
        } finally {
            if (!signal?.aborted) {
                setIsHotelLoading(false);
            }
        }
    }, []);

    const handleRetryHotelLoad = useCallback(() => {
        setIsHotelLoading(true);
        setHotelError(null);
        fetchAndApplyHotelData();
    }, [fetchAndApplyHotelData]);

    useEffect(() => {
        const controller = new AbortController();
        Promise.all([
            fetchHotelProfile({ signal: controller.signal }),
            fetchKnowledgeDocuments(null, { signal: controller.signal }),
        ])
            .then(([hotelData, knowledgeData]) => {
                if (controller.signal.aborted) {
                    return;
                }
                setHotelProfile(hotelData);
                setKnowledgeItems(knowledgeData.items || []);
                setHotelError(null);
            })
            .catch((error) => {
                const msg = extractApiErrorMessage(
                    error,
                    'Could not connect to the Niwara backend to load hotel details.'
                );
                if (msg !== null) {
                    setHotelError(msg);
                }
            })
            .finally(() => {
                if (!controller.signal.aborted) {
                    setIsHotelLoading(false);
                }
            });
        return () => {
            controller.abort();
        };
    }, []);

    useEffect(() => {
        return () => {
            clearVoiceTimer();
            abortControllerRef.current?.abort();
        };
    }, []);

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

    const scrollToSection = (sectionKey, elementId, { focusInput = false } = {}) => {
        setActiveSection(sectionKey);
        if (mobileDrawerRef.current?.open) {
            mobileDrawerRef.current.open = false;
        }
        const target = document.getElementById(elementId);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
        if (focusInput) {
            setTimeout(() => {
                document.getElementById('chat-message-input')?.focus({ preventScroll: true });
            }, 250);
        }
    };

    const handlePauseVoice = () => {
        voiceSessionRef.current += 1;
        clearVoiceTimer();
        setVoiceStatus('idle');
    };

    const handleStopLoading = () => {
        if (!isLoadingRef.current) {
            return;
        }
        requestSeqRef.current += 1;
        abortControllerRef.current?.abort();
        abortControllerRef.current = null;
        isLoadingRef.current = false;
        setIsLoading(false);
    };

    const scheduleVoiceStep = (sessionId, index) => {
        if (sessionId !== voiceSessionRef.current) {
            return;
        }
        if (index >= VOICE_DEMO_SCRIPT.length) {
            setVoiceStatus('idle');
            return;
        }

        const entry = VOICE_DEMO_SCRIPT[index];
        const delay = entry.sender === 'guest' ? 450 : 750;

        voiceTimerRef.current = setTimeout(() => {
            if (sessionId !== voiceSessionRef.current) {
                return;
            }
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('voice'),
                    sender: entry.sender,
                    variant: entry.variant,
                    badge: entry.badge,
                    timestamp: getCurrentTimeLabel(),
                    text: entry.text,
                    viaVoice: true,
                },
            ]);
            voiceStepRef.current = index + 1;

            if (index + 1 >= VOICE_DEMO_SCRIPT.length) {
                voiceTimerRef.current = setTimeout(() => {
                    if (sessionId === voiceSessionRef.current) {
                        setVoiceStatus('idle');
                    }
                }, 600);
                return;
            }

            const pauseBeforeNext = entry.sender === 'guest' ? 200 : 900;
            voiceTimerRef.current = setTimeout(() => {
                scheduleVoiceStep(sessionId, index + 1);
            }, pauseBeforeNext);
        }, delay);
    };

    const handleStartVoice = () => {
        if (voiceStatus !== 'idle') {
            return;
        }
        if (isLoadingRef.current) {
            handleStopLoading();
        }
        setErrorState(null);

        if (voiceStepRef.current >= VOICE_DEMO_SCRIPT.length) {
            voiceStepRef.current = 0;
        }

        const sessionId = ++voiceSessionRef.current;
        clearVoiceTimer();
        setVoiceStatus('connecting');

        voiceTimerRef.current = setTimeout(() => {
            if (sessionId !== voiceSessionRef.current) {
                return;
            }
            setVoiceStatus('active');
            scheduleVoiceStep(sessionId, voiceStepRef.current);
        }, 450);
    };

    const appendBackendResponse = (data) => {
        const replyTime = getCurrentTimeLabel();

        if (data.kind === 'tool_confirmation' && data.pending_action) {
            const pendingId = nextMessageId('pending');
            const newPending = {
                id: pendingId,
                request_type: data.pending_action.request_type,
                item: data.pending_action.item,
                quantity: data.pending_action.quantity,
                description: data.pending_action.description,
            };
            setPendingTool(newPending);
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('assistant'),
                    sender: 'assistant',
                    variant: 'confirmation',
                    badge: 'Please Confirm',
                    timestamp: replyTime,
                    text: data.reply,
                    pendingTool: newPending,
                },
            ]);
            return;
        }

        if (data.kind === 'escalation' || data.kind === 'privacy') {
            setPendingTool(null);
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('escalation'),
                    sender: 'system',
                    variant: 'escalation',
                    badge: data.escalation_label,
                    timestamp: replyTime,
                    text: data.reply,
                },
            ]);
            return;
        }

        setMessages((prev) => [
            ...prev,
            {
                id: nextMessageId('assistant'),
                sender: 'assistant',
                timestamp: replyTime,
                text: data.reply,
                supportingDocuments: data.supporting_documents || [],
            },
        ]);
    };

    const runServiceRequestSubmission = async (toolToExecute) => {
        if (!toolToExecute || isLoadingRef.current) {
            return;
        }

        const seq = ++requestSeqRef.current;
        const controller = new AbortController();
        abortControllerRef.current = controller;
        isLoadingRef.current = true;
        setIsLoading(true);
        setErrorState(null);

        try {
            const created = await submitServiceRequest(
                {
                    sessionId: sessionIdRef.current,
                    requestType: toolToExecute.request_type,
                    item: toolToExecute.item,
                    quantity: toolToExecute.quantity,
                    description: toolToExecute.description,
                    guestConfirmed: true,
                },
                { signal: controller.signal }
            );

            if (seq !== requestSeqRef.current) {
                return;
            }

            setPendingTool(null);
            setMessages((prev) => [
                ...prev,
                {
                    id: nextMessageId('ticket'),
                    sender: 'system',
                    variant: 'success',
                    badge: 'Confirmed',
                    timestamp: getCurrentTimeLabel(),
                    text: created.message,
                    ticket: created,
                },
            ]);
        } catch (error) {
            if (seq !== requestSeqRef.current) {
                return;
            }
            const errorMessage = extractApiErrorMessage(
                error,
                'Unable to submit your service request right now. Please try again.'
            );
            if (errorMessage !== null) {
                setErrorState({
                    message: errorMessage,
                    retryable: true,
                    retryAction: { type: 'tool', tool: toolToExecute },
                });
            }
        } finally {
            if (seq === requestSeqRef.current) {
                isLoadingRef.current = false;
                setIsLoading(false);
                abortControllerRef.current = null;
            }
        }
    };

    const handleConfirmTool = (toolToExecute) => {
        runServiceRequestSubmission(toolToExecute);
    };

    const handleCancelTool = (toolToCancel) => {
        if (!toolToCancel || isLoadingRef.current) {
            return;
        }
        setErrorState(null);
        setPendingTool(null);
        setMessages((prev) => [
            ...prev,
            {
                id: nextMessageId('cancel'),
                sender: 'assistant',
                badge: 'Cancelled',
                timestamp: getCurrentTimeLabel(),
                text: `Okay, I cancelled the housekeeping request for ${toolToCancel.item}. Let me know if you need anything else.`,
            },
        ]);
    };

    const processGuestMessage = async (
        trimmed,
        { skipAppendGuest = false } = {}
    ) => {
        if (!trimmed || isLoadingRef.current) {
            return;
        }

        if (voiceStatus !== 'idle') {
            handlePauseVoice();
        }

        const normalized = trimmed.toLowerCase();
        const timeLabel = getCurrentTimeLabel();

        if (!skipAppendGuest) {
            const guestMsg = {
                id: nextMessageId('guest'),
                sender: 'guest',
                timestamp: timeLabel,
                text: trimmed,
            };
            setMessages((prev) => [...prev, guestMsg]);
        }

        setErrorState(null);

        if (!skipAppendGuest && pendingTool) {
            if (['yes', 'confirm', 'go ahead', 'please do', 'ok', 'okay'].includes(normalized)) {
                runServiceRequestSubmission(pendingTool);
                return;
            }
            if (['no', 'cancel', 'stop', 'never mind', 'nevermind'].includes(normalized)) {
                handleCancelTool(pendingTool);
                return;
            }
        }

        const seq = ++requestSeqRef.current;
        const controller = new AbortController();
        abortControllerRef.current = controller;
        isLoadingRef.current = true;
        setIsLoading(true);

        try {
            const responseData = await sendAssistantChat(
                {
                    message: trimmed,
                    sessionId: sessionIdRef.current,
                },
                { signal: controller.signal }
            );

            if (seq !== requestSeqRef.current) {
                return;
            }

            appendBackendResponse(responseData);
        } catch (error) {
            if (seq !== requestSeqRef.current) {
                return;
            }
            const errorMessage = extractApiErrorMessage(
                error,
                'Unable to reach the assistant service. Please try again.'
            );
            if (errorMessage !== null) {
                setErrorState({
                    message: errorMessage,
                    retryable: true,
                    retryAction: { type: 'message', text: trimmed },
                });
            }
        } finally {
            if (seq === requestSeqRef.current) {
                isLoadingRef.current = false;
                setIsLoading(false);
                abortControllerRef.current = null;
            }
        }
    };

    const handleSendMessage = (rawText) => {
        const trimmed = rawText.trim();
        if (!trimmed || isLoadingRef.current) {
            return;
        }
        processGuestMessage(trimmed);
    };

    const handleRetry = () => {
        if (isLoadingRef.current || !errorState?.retryAction) {
            return;
        }
        const action = errorState.retryAction;
        if (action.type === 'tool') {
            runServiceRequestSubmission(action.tool);
            return;
        }
        processGuestMessage(action.text, { skipAppendGuest: true });
    };

    const handleAskInChat = (promptText) => {
        scrollToSection('guest-assistant', 'guest-assistant');
        if (!isLoadingRef.current) {
            handleSendMessage(promptText);
        }
    };

    const handleResetChat = () => {
        requestSeqRef.current += 1;
        abortControllerRef.current?.abort();
        abortControllerRef.current = null;
        handlePauseVoice();
        voiceStepRef.current = 0;
        isLoadingRef.current = false;
        setIsLoading(false);
        setErrorState(null);
        setPendingTool(null);
        setMessages([]);
    };

    const hotelDisplayName = (hotelProfile?.name || 'The Regal Crown').toUpperCase();
    const receptionStatusText = hotelProfile?.reception_hours
        ? `${hotelProfile.reception_hours} Concierge Ready`
        : '24/7 Concierge Ready';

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
                                    activeSection={activeSection}
                                    onSelectSection={scrollToSection}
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
                            activeSection={activeSection}
                            onSelectSection={scrollToSection}
                        />
                    </nav>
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
                <main className="dashboard-content" id="main-content">
                    <section
                        className="page-heading"
                        id="overview-top"
                        aria-labelledby="page-title"
                    >
                        <span className="eyebrow">OVERVIEW</span>
                        <h1 id="page-title">Guest Dashboard</h1>
                        <p>
                            Everything you need to make your stay comfortable and memorable.
                        </p>
                    </section>

                    <div className="tab-panel-content">
                        {/* WELCOME SECTION */}
                        <section
                            className="welcome-banner"
                            aria-labelledby="welcome-heading"
                        >
                            <div className="welcome-content">
                                <span className="eyebrow">WELCOME TO {hotelDisplayName}</span>
                                <h2 id="welcome-heading">Make yourself at home.</h2>
                                <p>
                                    {hotelProfile?.description ||
                                        'Discover hotel information, explore available services and get assistance throughout your stay.'}
                                </p>
                                <div className="welcome-actions">
                                    <button
                                        type="button"
                                        className="welcome-action"
                                        onClick={() =>
                                            scrollToSection('guest-assistant', 'guest-assistant', {
                                                focusInput: true,
                                            })
                                        }
                                    >
                                        <span>Ask Niwara</span>
                                        <span className="btn-arrow" aria-hidden="true">→</span>
                                    </button>
                                    <button
                                        type="button"
                                        className="welcome-secondary-action"
                                        onClick={() =>
                                            scrollToSection('hotel-information', 'hotel-information')
                                        }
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
                                    <span>{receptionStatusText}</span>
                                </div>
                            </div>
                        </section>

                        {/* HOTEL INFORMATION */}
                        <HotelInformation
                            hotelProfile={hotelProfile}
                            knowledgeItems={knowledgeItems}
                            isLoading={isHotelLoading}
                            error={hotelError}
                            onRetry={handleRetryHotelLoad}
                            onAskInChat={handleAskInChat}
                        />

                        {/* GUEST ASSISTANT (CHAT + VOICE) */}
                        <ChatWindow
                            messages={messages}
                            pendingTool={pendingTool}
                            isLoading={isLoading}
                            errorState={errorState}
                            voiceStatus={voiceStatus}
                            onSendMessage={handleSendMessage}
                            onConfirmTool={handleConfirmTool}
                            onCancelTool={handleCancelTool}
                            onRetry={handleRetry}
                            onResetChat={handleResetChat}
                            onStartVoice={handleStartVoice}
                            onPauseVoice={handlePauseVoice}
                            onStopLoading={handleStopLoading}
                        />
                    </div>
                </main>
            </div>
        </div>
    );
}

export default Dashboard;
