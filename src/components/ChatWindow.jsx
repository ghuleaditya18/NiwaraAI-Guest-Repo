import { useEffect, useRef } from 'react';
import ChatInput from './ChatInput.jsx';
import MessageBubble from './MessageBubble.jsx';

const QUICK_PROMPTS = [
    'What time is breakfast?',
    'What is the check-in time?',
    'Is Wi-Fi available?',
    'Can I get an extra towel?',
    'I want a refund.',
];

function ChatWindow({
    messages,
    pendingTool,
    isLoading,
    errorState,
    voiceStatus,
    onSendMessage,
    onConfirmTool,
    onCancelTool,
    onRetry,
    onResetChat,
    onStartVoice,
    onPauseVoice,
    onStopLoading,
}) {
    const messagesContainerRef = useRef(null);

    useEffect(() => {
        const container = messagesContainerRef.current;
        if (!container) {
            return;
        }
        container.scrollTop = container.scrollHeight;
    }, [messages, isLoading, errorState, voiceStatus]);

    const isVoiceActive = voiceStatus !== 'idle';
    const showEmptyState =
        messages.length === 0 && !isLoading && !errorState && !isVoiceActive;
    const canClear =
        messages.length > 0 || isLoading || Boolean(errorState) || isVoiceActive;

    return (
        <section
            className="dashboard-section"
            id="guest-assistant"
            aria-labelledby="guest-assistant-heading"
        >
            <div className="section-title-group">
                <span className="eyebrow">PERSONAL ASSISTANCE</span>
                <h2 id="guest-assistant-heading">Guest Assistant</h2>
                <p>
                    Chat or tap the microphone to ask about hotel services, housekeeping, or
                    reception.
                </p>
            </div>

            <div className="chat-shell">
                <div className="chat-header">
                    <div className="chat-header-info">
                        <div className="assistant-icon" aria-hidden="true">
                            <svg
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="1.8"
                                aria-hidden="true"
                            >
                                <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z" />
                            </svg>
                        </div>
                        <div>
                            <h3>Niwara Guest Concierge</h3>
                            <p>Available 24/7 for stay inquiries</p>
                        </div>
                    </div>

                    <button
                        type="button"
                        className="chat-reset-button"
                        onClick={onResetChat}
                        disabled={!canClear}
                    >
                        Clear Chat
                    </button>
                </div>

                <div
                    ref={messagesContainerRef}
                    className="chat-messages"
                    role="log"
                    aria-live="polite"
                    aria-relevant="additions"
                    aria-label="Guest assistant conversation history"
                >
                    {showEmptyState && (
                        <div className="chat-empty-state">
                            <div className="chat-empty-icon" aria-hidden="true">
                                <svg
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="1.7"
                                    aria-hidden="true"
                                >
                                    <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" />
                                </svg>
                            </div>
                            <h3>How can we help with your stay?</h3>
                            <p>
                                Type a question below or tap the microphone to preview the voice
                                assistant.
                            </p>
                        </div>
                    )}

                    {messages.map((message) => (
                        <MessageBubble
                            key={message.id}
                            message={message}
                            isLatestPending={
                                Boolean(pendingTool) &&
                                message.pendingTool?.id === pendingTool.id
                            }
                            isBusy={isLoading}
                            onConfirmTool={onConfirmTool}
                            onCancelTool={onCancelTool}
                        />
                    ))}

                    {isLoading && (
                        <div
                            className="typing-indicator"
                            role="status"
                            aria-live="polite"
                            aria-label="Niwara is typing"
                        >
                            <span className="typing-dots" aria-hidden="true">
                                <span></span>
                                <span></span>
                                <span></span>
                            </span>
                            <span className="typing-label">Niwara is typing...</span>
                        </div>
                    )}

                    {errorState && !isLoading && (
                        <div className="chat-error-banner" role="alert">
                            <div className="chat-error-content">
                                <strong>Unable to complete request</strong>
                                <p>{errorState.message}</p>
                            </div>
                            {errorState.retryable && (
                                <button
                                    type="button"
                                    className="retry-button"
                                    onClick={onRetry}
                                    disabled={isLoading}
                                >
                                    Retry
                                </button>
                            )}
                        </div>
                    )}
                </div>

                <div className="chat-composer">
                    <div className="chat-quick-prompts" aria-label="Quick questions">
                        {QUICK_PROMPTS.map((prompt) => (
                            <button
                                key={prompt}
                                type="button"
                                className="suggestion-chip"
                                disabled={isLoading || isVoiceActive}
                                onClick={() => onSendMessage(prompt)}
                            >
                                {prompt}
                            </button>
                        ))}
                    </div>

                    <ChatInput
                        onSend={onSendMessage}
                        isLoading={isLoading}
                        voiceStatus={voiceStatus}
                        onStartVoice={onStartVoice}
                        onPauseVoice={onPauseVoice}
                        onStopLoading={onStopLoading}
                    />
                </div>
            </div>
        </section>
    );
}

export default ChatWindow;
