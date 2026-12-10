function MessageBubble({
    message,
    isLatestPending,
    isBusy = false,
    onConfirmTool,
    onCancelTool,
}) {
    const {
        sender,
        text,
        badge,
        timestamp,
        variant,
        ticket,
        pendingTool,
        supportingDocuments,
        viaVoice,
    } = message;

    const isGuest = sender === 'guest';
    const senderLabel = isGuest ? 'Guest' : sender === 'system' ? 'Concierge Update' : 'Niwara';

    const bubbleClassName = [
        'message-bubble',
        isGuest ? 'is-guest' : 'is-assistant',
        variant ? `variant-${variant}` : '',
    ]
        .filter(Boolean)
        .join(' ');

    return (
        <article className={bubbleClassName} aria-label={`${senderLabel} message`}>
            <div className="message-meta">
                {viaVoice && (
                    <span className="message-voice-icon" title="Voice message" aria-label="Voice">
                        <svg
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2"
                            aria-hidden="true"
                        >
                            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                        </svg>
                    </span>
                )}
                <span className="message-sender">{senderLabel}</span>
                {badge && (
                    <span className={`message-badge${variant === 'success' ? ' is-success' : ''}`}>
                        {variant === 'success' && (
                            <svg
                                viewBox="0 0 16 16"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2.2"
                                aria-hidden="true"
                                className="badge-check-icon"
                            >
                                <path d="M3.5 8.5l3 3 6-6.5" />
                            </svg>
                        )}
                        {badge}
                    </span>
                )}
                {timestamp && <span className="message-time">{timestamp}</span>}
            </div>

            <p className="message-text">{text}</p>

            {supportingDocuments && supportingDocuments.length > 0 && (
                <div className="message-sources">
                    Source: {supportingDocuments.map((doc) => doc.title).join(', ')}
                </div>
            )}

            {ticket && (
                <div className="ticket-card" aria-label="Housekeeping request summary">
                    <div className="ticket-row">
                        <span className="ticket-label">Reference</span>
                        <strong className="ticket-id">{ticket.reference_code}</strong>
                    </div>
                    <div className="ticket-row">
                        <span className="ticket-label">Request</span>
                        <span>
                            {ticket.quantity} × {ticket.item || ticket.description}
                        </span>
                    </div>
                    <div className="ticket-row">
                        <span className="ticket-label">Status</span>
                        <span className="ticket-status">{ticket.status}</span>
                    </div>
                </div>
            )}

            {pendingTool && isLatestPending && (
                <div className="confirmation-actions">
                    <button
                        type="button"
                        className="confirm-tool-btn"
                        disabled={isBusy}
                        onClick={() => onConfirmTool(pendingTool)}
                    >
                        Confirm Request
                    </button>
                    <button
                        type="button"
                        className="cancel-tool-btn"
                        disabled={isBusy}
                        onClick={() => onCancelTool(pendingTool)}
                    >
                        Cancel
                    </button>
                </div>
            )}
        </article>
    );
}

export default MessageBubble;
