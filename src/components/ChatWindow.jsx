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
    onSendMessage,
    onConfirmTool,
    onCancelTool,
    onResetChat,
}) {
    return (
        <section
            className="dashboard-section"
            id="guest-assistant-panel"
            aria-labelledby="guest-assistant-heading"
        >
            <div className="section-title-group">
                <span className="eyebrow">SIMULATED CONCIERGE CHAT</span>
                <h2 id="guest-assistant-heading">Guest Assistant</h2>
                <p>
                    Ask questions from the sample hotel FAQ, test a simulated housekeeping
                    confirmation, or see how sensitive requests escalate to Reception.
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
                            <p>Local FAQ &amp; Simulated Tool Prototype</p>
                        </div>
                    </div>

                    <button
                        type="button"
                        className="chat-reset-button"
                        onClick={onResetChat}
                    >
                        New Conversation
                    </button>
                </div>

                <div
                    className="chat-messages"
                    role="log"
                    aria-live="polite"
                    aria-relevant="additions"
                    aria-label="Guest assistant conversation history"
                >
                    {messages.map((message) => (
                        <MessageBubble
                            key={message.id}
                            message={message}
                            isLatestPending={
                                Boolean(pendingTool) &&
                                message.pendingTool?.id === pendingTool.id
                            }
                            onConfirmTool={onConfirmTool}
                            onCancelTool={onCancelTool}
                        />
                    ))}
                </div>

                <div className="chat-composer">
                    <div className="chat-quick-prompts" aria-label="Sample prompts">
                        {QUICK_PROMPTS.map((prompt) => (
                            <button
                                key={prompt}
                                type="button"
                                className="suggestion-chip"
                                onClick={() => onSendMessage(prompt)}
                            >
                                {prompt}
                            </button>
                        ))}
                    </div>

                    <ChatInput onSend={onSendMessage} />
                </div>
            </div>
        </section>
    );
}

export default ChatWindow;
