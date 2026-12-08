import faqData from '../../data/hotel-faq.json';

export const HOTEL_FAQ_NOTICE = faqData.notice;
export const HOTEL_FAQ_FACTS = faqData.facts;

export const DASHBOARD_TABS = [
    {
        id: 'overview',
        label: 'Overview',
        panelId: 'panel-overview',
        tabId: 'tab-overview',
    },
    {
        id: 'guest-assistant',
        label: 'Guest Assistant',
        panelId: 'panel-guest-assistant',
        tabId: 'tab-guest-assistant',
    },
    {
        id: 'voice-assistant',
        label: 'Voice Assistant',
        panelId: 'panel-voice-assistant',
        tabId: 'tab-voice-assistant',
    },
    {
        id: 'hotel-information',
        label: 'Hotel Information',
        panelId: 'panel-hotel-information',
        tabId: 'tab-hotel-information',
    },
];

const FAQ_KEYWORDS = {
    breakfast: ['breakfast', 'morning meal', 'dining', 'eat'],
    checkin: ['check-in', 'check in', 'checkin', 'arrival', 'get into my room'],
    checkout: ['check-out', 'check out', 'checkout', 'departure', 'leave'],
    wifi: ['wi-fi', 'wifi', 'internet', 'network', 'wireless'],
    reception: ['reception', 'front desk', 'night', 'midnight', '24/7', 'desk'],
};

const SENSITIVE_RULES = [
    {
        type: 'refund',
        keywords: ['refund', 'money back', 'reimburse', 'chargeback'],
        label: 'Refund Request Escalated',
        reply:
            'Refund requests require verification by our front office team and cannot be processed automatically. Your request is being escalated to Reception (24/7) for human review.',
    },
    {
        type: 'booking',
        keywords: [
            'change booking',
            'modify booking',
            'reschedule',
            'extend stay',
            'cancel booking',
            'booking change',
            'room upgrade',
            'reservation',
            'booking',
        ],
        label: 'Booking Modification Requires Human Approval',
        reply:
            'Booking modifications require human approval from our Reservations / Front Desk team. Please contact Reception so a team member can review and confirm your reservation changes.',
    },
    {
        type: 'payment',
        keywords: ['payment', 'credit card', 'debit card', 'billing', 'invoice', 'overcharge', 'charge'],
        label: 'Payment Concern Escalated',
        reply:
            'Payment and billing concerns involve sensitive account details and must be handled directly by Reception. I am routing your concern to human support at the front desk.',
    },
    {
        type: 'complaint',
        keywords: ['complaint', 'unhappy', 'terrible', 'dirty', 'broken', 'noise', 'issue with room', 'manager'],
        label: 'Guest Concern Routed to Human Support',
        reply:
            'I am sorry you experienced an issue during your stay. Complaints are routed directly to our Duty Manager and Reception team (available 24/7) so a staff member can assist you promptly.',
    },
];

const HOUSEKEEPING_ITEMS = [
    { keywords: ['towel', 'towels'], item: 'Extra Towels' },
    { keywords: ['pillow', 'pillows'], item: 'Extra Pillow' },
    { keywords: ['blanket', 'blankets'], item: 'Extra Blanket' },
    { keywords: ['water', 'water bottle', 'bottles'], item: 'Drinking Water' },
    { keywords: ['toiletries', 'soap', 'shampoo', 'toothbrush'], item: 'Toiletries Kit' },
    { keywords: ['housekeeping', 'clean room', 'room cleaning'], item: 'Room Cleaning' },
];

const SIMULATED_TOOL_DEFINITIONS = {
    create_housekeeping_request: {
        name: 'create_housekeeping_request',
        requiredArgs: ['item', 'quantity'],
        requiresConfirmation: true,
    },
};

export function validateToolCall(toolName, args) {
    const tool = SIMULATED_TOOL_DEFINITIONS[toolName];
    if (!tool) {
        return { valid: false, error: `Unknown tool: "${toolName}".` };
    }
    if (!args || typeof args !== 'object') {
        return { valid: false, error: 'Tool arguments must be a valid object.' };
    }
    for (const field of tool.requiredArgs) {
        const value = args[field];
        if (value === undefined || value === null || String(value).trim() === '') {
            return {
                valid: false,
                error: `Missing required argument "${field}" for ${toolName}.`,
            };
        }
    }
    if (typeof args.quantity !== 'number' || args.quantity < 1 || args.quantity > 5) {
        return {
            valid: false,
            error: 'Quantity must be a number between 1 and 5.',
        };
    }
    return { valid: true, tool };
}

export function executeSimulatedTool(toolName, args, { confirmed = false } = {}) {
    const validation = validateToolCall(toolName, args);
    if (!validation.valid) {
        return {
            success: false,
            status: 'validation_failed',
            message: validation.error,
        };
    }

    if (validation.tool.requiresConfirmation && !confirmed) {
        return {
            success: false,
            status: 'awaiting_confirmation',
            message: 'Guest confirmation is required before executing this simulated housekeeping request.',
        };
    }

    const randomCode = Math.floor(1000 + Math.random() * 9000);
    return {
        success: true,
        status: 'pending',
        isDemo: true,
        ticketId: `DEMO-HK-${randomCode}`,
        toolName,
        args,
        message: `Demonstration housekeeping ticket DEMO-HK-${randomCode} created for ${args.quantity} × ${args.item} (Status: Pending — simulated local prototype).`,
    };
}

function matchFaqFact(normalizedText) {
    for (const [factId, keywords] of Object.entries(FAQ_KEYWORDS)) {
        if (keywords.some((kw) => normalizedText.includes(kw))) {
            return HOTEL_FAQ_FACTS.find((fact) => fact.id === factId) || null;
        }
    }
    return null;
}

function matchHousekeepingItem(normalizedText) {
    for (const entry of HOUSEKEEPING_ITEMS) {
        if (entry.keywords.some((kw) => normalizedText.includes(kw))) {
            return entry.item;
        }
    }
    return null;
}

export function analyzeGuestMessage(rawMessage) {
    const text = rawMessage.trim();
    const normalized = text.toLowerCase();

    // 1. Check sensitive requests first (escalation / human approval)
    for (const rule of SENSITIVE_RULES) {
        if (rule.keywords.some((kw) => normalized.includes(kw))) {
            return {
                kind: 'escalation',
                escalationLabel: rule.label,
                escalationType: rule.type,
                reply: rule.reply,
            };
        }
    }

    // 2. Check simulated housekeeping tool-calling trigger
    const housekeepingItem = matchHousekeepingItem(normalized);
    if (housekeepingItem) {
        const quantityMatch = normalized.match(/\b([1-5])\b/);
        const quantity = quantityMatch ? Number(quantityMatch[1]) : 1;
        return {
            kind: 'tool_confirmation',
            toolName: 'create_housekeeping_request',
            args: {
                item: housekeepingItem,
                quantity,
            },
            reply: `I can submit a demonstration housekeeping request for ${quantity} × ${housekeepingItem}. Would you like me to go ahead and confirm this request?`,
        };
    }

    // 3. Local keyword-based FAQ matching from data/hotel-faq.json
    const matchedFact = matchFaqFact(normalized);
    if (matchedFact) {
        return {
            kind: 'faq',
            factId: matchedFact.id,
            category: matchedFact.category,
            reply: `${matchedFact.text} (Matched from local sample FAQ data.)`,
        };
    }

    // 4. Safe fallback directing guest to Reception
    return {
        kind: 'fallback',
        reply:
            'I do not have verified hotel information for that question in the sample FAQ dataset. Please contact Reception (available 24/7) for accurate assistance.',
    };
}
