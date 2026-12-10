const SLUG_ICONS = {
    breakfast: (
        <>
            <path d="M4 10h16" />
            <path d="M5 10v9h14v-9" />
            <path d="M8 10c0-3 2-5 4-5s4 2 4 5" />
            <path d="M2 21h20" />
        </>
    ),
    checkin: (
        <>
            <rect x="3" y="4" width="18" height="16" rx="2" />
            <path d="M9 12h8" />
            <path d="M14 9l3 3-3 3" />
        </>
    ),
    checkout: (
        <>
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v5l3 2" />
        </>
    ),
    wifi: (
        <>
            <path d="M2 8.8a15 15 0 0 1 20 0" />
            <path d="M5 12a10.5 10.5 0 0 1 14 0" />
            <path d="M8.5 15.5a5.5 5.5 0 0 1 7 0" />
            <circle cx="12" cy="19" r="1" />
        </>
    ),
    reception: (
        <>
            <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.4 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7A2 2 0 0 1 22 16.9z" />
        </>
    ),
};

function HotelInformation({
    hotelProfile,
    knowledgeItems,
    isLoading,
    error,
    onRetry,
    onAskInChat,
}) {
    const hotelName = hotelProfile?.name || 'The Regal Crown';

    return (
        <section
            className="dashboard-section"
            id="hotel-information"
            aria-labelledby="hotel-info-heading"
        >
            <div className="section-title-group">
                <span className="eyebrow">HOTEL ESSENTIALS</span>
                <h2 id="hotel-info-heading">Hotel Information</h2>
                <p>
                    Essential timings, Wi-Fi availability, and front desk details for {hotelName}.
                </p>
            </div>

            {isLoading && (
                <div className="info-status-card" role="status" aria-live="polite">
                    Loading hotel information...
                </div>
            )}

            {!isLoading && error && (
                <div className="chat-error-banner" role="alert">
                    <div className="chat-error-content">
                        <strong>Unable to load hotel information</strong>
                        <p>{error}</p>
                    </div>
                    <button
                        type="button"
                        className="retry-button"
                        onClick={onRetry}
                    >
                        Retry
                    </button>
                </div>
            )}

            {!isLoading && !error && knowledgeItems.length === 0 && (
                <div className="info-status-card">
                    No hotel information records are currently available.
                </div>
            )}

            {!isLoading && !error && knowledgeItems.length > 0 && (
                <div className="info-grid">
                    {knowledgeItems.map((item) => {
                        const icon = SLUG_ICONS[item.slug] || <circle cx="12" cy="12" r="9" />;
                        const prompt =
                            item.chunk_metadata?.prompt_suggestion ||
                            `Tell me about ${item.title.toLowerCase()}.`;

                        return (
                            <article className="info-card" key={item.id}>
                                <div className="info-card-top">
                                    <div className="info-icon" aria-hidden="true">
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
                                        {item.category.toUpperCase()}
                                    </span>
                                </div>

                                <div className="info-card-content">
                                    <h3>{item.title}</h3>
                                    <p>{item.content}</p>
                                </div>

                                <button
                                    type="button"
                                    className="info-card-action"
                                    onClick={() => onAskInChat(prompt)}
                                >
                                    <span>Ask Assistant</span>
                                    <span className="btn-arrow" aria-hidden="true">→</span>
                                </button>
                            </article>
                        );
                    })}
                </div>
            )}
        </section>
    );
}

export default HotelInformation;
