import { useState } from 'react';

function ChatInput({
    inputId = 'chat-message-input',
    label = 'Message Niwara Assistant',
    placeholder = 'Ask Niwara about your stay...',
    isLoading = false,
    voiceStatus = 'idle',
    onSend,
    onStartVoice,
    onPauseVoice,
    onStopLoading,
}) {
    const [draft, setDraft] = useState('');
    const isVoiceActive = voiceStatus !== 'idle';

    const handleSubmit = (event) => {
        event.preventDefault();
        if (isLoading || isVoiceActive) {
            return;
        }
        const trimmed = draft.trim();
        if (!trimmed) {
            return;
        }
        onSend(trimmed);
        setDraft('');
    };

    return (
        <form className="assistant-form" onSubmit={handleSubmit}>
            <label htmlFor={inputId} className="assistant-input-label">
                {label}
            </label>

            {isVoiceActive ? (
                <div
                    className="ai-composer-bar is-voice-active"
                    role="status"
                    aria-live="polite"
                >
                    <div className="voice-live-status">
                        <span className="voice-wave" aria-hidden="true">
                            <span></span>
                            <span></span>
                            <span></span>
                            <span></span>
                            <span></span>
                        </span>
                        <span className="voice-live-text">
                            {voiceStatus === 'connecting'
                                ? 'Connecting voice assistant...'
                                : 'Voice Assistant active (Demo)...'}
                        </span>
                    </div>

                    <button
                        type="button"
                        className="composer-action-btn is-pause"
                        onClick={onPauseVoice}
                        aria-label="Pause voice assistant"
                        title="Pause voice assistant"
                    >
                        <svg
                            viewBox="0 0 24 24"
                            fill="currentColor"
                            aria-hidden="true"
                        >
                            <rect x="6.5" y="5.5" width="3.8" height="13" rx="1.2" />
                            <rect x="13.7" y="5.5" width="3.8" height="13" rx="1.2" />
                        </svg>
                    </button>
                </div>
            ) : (
                <div className="ai-composer-bar">
                    <input
                        id={inputId}
                        name="chatMessage"
                        type="text"
                        className="ai-composer-input"
                        placeholder={placeholder}
                        value={draft}
                        disabled={isLoading}
                        onChange={(event) => setDraft(event.target.value)}
                        autoComplete="off"
                    />

                    <div className="ai-composer-controls">
                        <button
                            type="button"
                            className="composer-mic-btn"
                            onClick={onStartVoice}
                            disabled={isLoading}
                            aria-label="Start Voice Assistant"
                            title="Start Voice Assistant"
                        >
                            <svg
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="1.9"
                                aria-hidden="true"
                            >
                                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                                <line x1="12" y1="19" x2="12" y2="22" />
                            </svg>
                        </button>

                        {isLoading ? (
                            <button
                                type="button"
                                className="composer-action-btn is-pause"
                                onClick={onStopLoading}
                                aria-label="Pause response"
                                title="Pause response"
                            >
                                <svg
                                    viewBox="0 0 24 24"
                                    fill="currentColor"
                                    aria-hidden="true"
                                >
                                    <rect x="6.5" y="5.5" width="3.8" height="13" rx="1.2" />
                                    <rect x="13.7" y="5.5" width="3.8" height="13" rx="1.2" />
                                </svg>
                            </button>
                        ) : (
                            <button
                                type="submit"
                                className="composer-action-btn"
                                disabled={!draft.trim()}
                                aria-label="Send message"
                                title="Send message"
                            >
                                <svg
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="2.2"
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    aria-hidden="true"
                                >
                                    <path d="M12 19V5" />
                                    <path d="M5 12l7-7 7 7" />
                                </svg>
                            </button>
                        )}
                    </div>
                </div>
            )}
        </form>
    );
}

export default ChatInput;
