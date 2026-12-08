import { useState } from 'react';

function ChatInput({
    inputId = 'chat-message-input',
    label = 'Message Niwara Assistant',
    placeholder = 'Ask about breakfast, check-in, Wi-Fi, extra towels, or reception...',
    onSend,
}) {
    const [draft, setDraft] = useState('');

    const handleSubmit = (event) => {
        event.preventDefault();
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
            <div className="assistant-input-row">
                <input
                    id={inputId}
                    name="chatMessage"
                    type="text"
                    className="assistant-input"
                    placeholder={placeholder}
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    autoComplete="off"
                />
                <button
                    type="submit"
                    className="assistant-button"
                    disabled={!draft.trim()}
                >
                    <span>Send</span>
                    <span className="btn-arrow" aria-hidden="true">→</span>
                </button>
            </div>
        </form>
    );
}

export default ChatInput;
