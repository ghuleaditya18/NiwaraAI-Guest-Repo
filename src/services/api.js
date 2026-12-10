import axios from 'axios';

const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

const apiClient = axios.create({
    baseURL: API_BASE_URL,
    timeout: 10000,
    headers: {
        'Content-Type': 'application/json',
    },
});

export function extractApiErrorMessage(error, fallbackMessage) {
    if (axios.isCancel(error) || error?.code === 'ERR_CANCELED') {
        return null;
    }
    const detail = error?.response?.data?.detail;
    if (typeof detail === 'string' && detail.trim()) {
        return detail;
    }
    if (Array.isArray(detail) && detail.length > 0 && detail[0]?.msg) {
        return detail[0].msg;
    }
    if (error?.code === 'ECONNABORTED') {
        return 'The request timed out. Please try again.';
    }
    if (!error?.response) {
        return fallbackMessage || 'Unable to connect to the backend service. Please try again.';
    }
    return fallbackMessage || 'Something went wrong while contacting the service.';
}

export async function fetchHealthStatus({ signal } = {}) {
    const response = await apiClient.get('/health', { signal });
    return response.data;
}

export async function fetchHotelProfile({ signal } = {}) {
    const response = await apiClient.get('/hotel', { signal });
    return response.data;
}

export async function fetchKnowledgeDocuments(category = null, { signal } = {}) {
    const params = category ? { category } : undefined;
    const response = await apiClient.get('/knowledge', { params, signal });
    return response.data;
}

export async function fetchKnowledgeDocumentById(documentId, { signal } = {}) {
    const response = await apiClient.get(`/knowledge/${documentId}`, { signal });
    return response.data;
}

export async function sendAssistantChat({ message, sessionId }, { signal } = {}) {
    const response = await apiClient.post(
        '/assistant/chat',
        {
            message,
            session_id: sessionId,
        },
        { signal }
    );
    return response.data;
}

export async function submitServiceRequest(
    { sessionId, requestType, item, quantity, description, guestConfirmed },
    { signal } = {}
) {
    const response = await apiClient.post(
        '/service-requests',
        {
            session_id: sessionId,
            request_type: requestType,
            item,
            quantity,
            description,
            guest_confirmed: guestConfirmed,
        },
        { signal }
    );
    return response.data;
}

export default apiClient;
