import { HOTEL_FAQ_FACTS, HOTEL_FAQ_NOTICE } from '../utils/assistantEngine.js';

const FACT_DETAILS = {
    breakfast: {
        title: 'Breakfast Timings',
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
    checkin: {
        title: 'Check-in Information',
        prompt: 'What is the check-in time?',
        icon: (
            <>
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <path d="M9 12h8" />
                <path d="M14 9l3 3-3 3" />
            </>
        ),
    },
    checkout: {
        title: 'Check-out Information',
        prompt: 'What is the check-out time?',
        icon: (
            <>
                <circle cx="12" cy="12" r="9" />
                <path d="M12 7v5l3 2" />
            </>
        ),
    },
    wifi: {
        title: 'Wi-Fi Availability',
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
    reception: {
        title: 'Reception Availability',
        prompt: 'Is reception available at night?',
        icon: (
            <>
                <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.4 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7A2 2 0 0 1 22 16.9z" />
            </>
        ),
    },
};

function HotelInformation({ onAskInChat }) {
    return (
        <section
            className="dashboard-section"
            id="hotel-information-panel"
            aria-labelledby="hotel-information-tab-heading"
        >
            <div className="section-title-group">
                <span className="eyebrow">PROPERTY DIRECTORY · THE REGAL CROWN</span>
                <h2 id="hotel-information-tab-heading">Hotel Information</h2>
                <p>Key guest details loaded directly from the project FAQ dataset.</p>
            </div>

            <div className="sample-notice-banner" role="note">
                <strong>Notice:</strong> {HOTEL_FAQ_NOTICE}
            </div>

            <div className="info-grid">
                {HOTEL_FAQ_FACTS.map((fact) => {
                    const meta = FACT_DETAILS[fact.id] || {
                        title: fact.category,
                        prompt: fact.text,
                        icon: <circle cx="12" cy="12" r="9" />,
                    };

                    return (
                        <article className="info-card" key={fact.id}>
                            <div className="info-card-top">
                                <div className="info-icon" aria-hidden="true">
                                    <svg
                                        viewBox="0 0 24 24"
                                        fill="none"
                                        stroke="currentColor"
                                        strokeWidth="1.8"
                                        aria-hidden="true"
                                    >
                                        {meta.icon}
                                    </svg>
                                </div>
                                <span className="info-category">{fact.category.toUpperCase()}</span>
                            </div>

                            <div className="info-card-content">
                                <h3>{meta.title}</h3>
                                <p>{fact.text}</p>
                            </div>

                            <button
                                type="button"
                                className="info-card-action"
                                onClick={() => onAskInChat(meta.prompt)}
                            >
                                <span>Ask Assistant</span>
                                <span className="btn-arrow" aria-hidden="true">→</span>
                            </button>
                        </article>
                    );
                })}
            </div>
        </section>
    );
}

export default HotelInformation;
