import { useState } from 'react';

const SUGGESTED_QUESTIONS = [
    'What time is breakfast?',
    'Is Wi-Fi available?',
    'Can I get an extra towel?',
];

function AssistantSection({ onAskInChat }) {
    const [quickQuestion, setQuickQuestion] = useState('');

    const handleSubmit = (event) => {
        event.preventDefault();
        const trimmed = quickQuestion.trim();
        if (!trimmed) {
            return;
        }
        onAskInChat(trimmed);
        setQuickQuestion('');
    };

    return (
        <section
            className="dashboard-section"
            id="ask-niwara"
            aria-labelledby="assistant-title"
        >
            <div className="section-title-group">
                <span className="eyebrow">PERSONAL ASSISTANCE</span>
                <h2 id="assistant-title">Ask Niwara</h2>
                <p>Have a question? Your virtual guest assistant is here to help.</p>
            </div>

            <div className="assistant-card">
                <div className="assistant-heading">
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
                    <div className="assistant-heading-content">
                        <h3>How can we help you today?</h3>
                        <p>Ask about hotel facilities, services and your stay.</p>
                    </div>
                </div>

                <form className="assistant-form" onSubmit={handleSubmit}>
                    <label htmlFor="guest-question" className="assistant-input-label">
                        Your question
                    </label>
                    <div className="assistant-input-row">
                        <input
                            type="text"
                            id="guest-question"
                            name="guestQuestion"
                            className="assistant-input"
                            placeholder="Ask anything about your stay..."
                            value={quickQuestion}
                            onChange={(event) => setQuickQuestion(event.target.value)}
                        />
                        <button type="submit" className="assistant-button">
                            <span>Send Question</span>
                            <span className="btn-arrow" aria-hidden="true">→</span>
                        </button>
                    </div>
                </form>

                <ul className="assistant-suggestions" aria-label="Suggested guest questions">
                    {SUGGESTED_QUESTIONS.map((topic) => (
                        <li key={topic}>
                            <button
                                type="button"
                                className="suggestion-chip"
                                onClick={() => onAskInChat(topic)}
                            >
                                {topic}
                            </button>
                        </li>
                    ))}
                </ul>
            </div>
        </section>
    );
}

export default AssistantSection;
