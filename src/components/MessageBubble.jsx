function MessageBubble({ message, isLatestPending, onConfirmTool, onCancelTool }) {
    const {
        sender,
        text,
        badge,
        timestamp,
        variant,
        ticket,
        pendingTool,
    } = message;

    const isGuest = sender === 'guest';
    const senderLabel = isGuest ? 'Guest' : sender === 'system' ? 'System' : 'Niwara Assistant';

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
                <span className="message-sender">{senderLabel}</span>
                {badge && <span className="message-badge">{badge}</span>}
                {timestamp && <span className="message-time">{timestamp}</span>}
            </div>

            <p className="message-text">{text}</p>

            {ticket && (
                <div className="ticket-card" aria-label="Simulated housekeeping ticket">
                    <div className="ticket-row">
                        <span className="ticket-label">Ticket ID</span>
                        <strong className="ticket-id">{ticket.ticketId}</strong>
                    </div>
                    <div className="ticket-row">
                        <span className="ticket-label">Request</span>
                        <span>
                            {ticket.args.quantity} × {ticket.args.item}
                        </span>
                    </div>
                    <div className="ticket-row">
                        <span className="ticket-label">Status</span>
                        <span className="ticket-status">Pending (Simulated Demo)</span>
                    </div>
                </div>
            )}

            {pendingTool && isLatestPending && (
                <div className="confirmation-actions">
                    <button
                        type="button"
                        className="confirm-tool-btn"
                        onClick={() => onConfirmTool(pendingTool)}
                    >
                        Confirm Request
                    </button>
                    <button
                        type="button"
                        className="cancel-tool-btn"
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
