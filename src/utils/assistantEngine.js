/**
 * UI navigation metadata and voice demo preview script.
 * Hotel knowledge, assistant logic, and service request persistence now live in the FastAPI backend.
 */

export const DASHBOARD_TABS = [
    {
        id: 'overview',
        label: 'Overview',
        sectionId: 'overview-top',
    },
    {
        id: 'hotel-information',
        label: 'Hotel Information',
        sectionId: 'hotel-information',
    },
    {
        id: 'guest-assistant',
        label: 'Guest Assistant',
        sectionId: 'guest-assistant',
    },
];

export const VOICE_DEMO_SCRIPT = [
    {
        id: 'voice-1',
        sender: 'guest',
        text: 'What time is breakfast?',
    },
    {
        id: 'voice-2',
        sender: 'assistant',
        text: 'Breakfast is served from 7:00 AM to 10:00 AM.',
    },
    {
        id: 'voice-3',
        sender: 'guest',
        text: 'Can I get an extra towel?',
    },
    {
        id: 'voice-4',
        sender: 'assistant',
        text: 'I can prepare a housekeeping request for 1 × Extra Towels. Would you like to confirm this request?',
    },
    {
        id: 'voice-5',
        sender: 'guest',
        text: 'I want a refund.',
    },
    {
        id: 'voice-6',
        sender: 'system',
        variant: 'escalation',
        badge: 'Front Desk Support',
        text: 'Refund requests require verification by our front office team and cannot be processed automatically. Your request is being escalated to Reception (24/7) for human review.',
    },
];
