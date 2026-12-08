import { useEffect, useRef, useState } from 'react';

const SAMPLE_VOICE_SCRIPT = [
    {
        id: 'voice-1',
        speaker: 'Guest',
        text: 'What time is breakfast?',
        escalated: false,
    },
    {
        id: 'voice-2',
        speaker: 'Assistant',
        text: 'Breakfast is available from 7 AM to 10 AM.',
        escalated: false,
    },
    {
        id: 'voice-3',
        speaker: 'Guest',
        text: 'Can I get an extra towel?',
        escalated: false,
    },
    {
        id: 'voice-4',
        speaker: 'Assistant',
        text: 'I can submit a housekeeping request for you. Shall I go ahead?',
        escalated: false,
    },
    {
        id: 'voice-5',
        speaker: 'Guest',
        text: 'I want a refund.',
        escalated: false,
    },
    {
        id: 'voice-6',
        speaker: 'System',
        text: 'Escalating to reception.',
        escalated: true,
    },
];

const STATUS_LABELS = {
    idle: 'Ready to start simulated call',
    connecting: 'Connecting to Niwara Voice Demo...',
    connected: 'Connected · Simulated Voice Session',
    ended: 'Call Ended',
};

function VoiceAssistant() {
    const [callState, setCallState] = useState('idle');
    const [transcript, setTranscript] = useState([]);
    const [stepIndex, setStepIndex] = useState(0);
    const connectTimerRef = useRef(null);

    useEffect(() => {
        return () => {
            if (connectTimerRef.current) {
                clearTimeout(connectTimerRef.current);
            }
        };
    }, []);

    const startNewCall = () => {
        if (connectTimerRef.current) {
            clearTimeout(connectTimerRef.current);
        }
        setTranscript([]);
        setStepIndex(0);
        setCallState('connecting');

        connectTimerRef.current = setTimeout(() => {
            setCallState('connected');
            setTranscript([SAMPLE_VOICE_SCRIPT[0], SAMPLE_VOICE_SCRIPT[1]]);
            setStepIndex(2);
        }, 500);
    };

    const advanceConversation = () => {
        if (callState !== 'connected') {
            return;
        }
        if (stepIndex >= SAMPLE_VOICE_SCRIPT.length) {
            return;
        }
        const nextCount = Math.min(SAMPLE_VOICE_SCRIPT.length, stepIndex + 2);
        setTranscript(SAMPLE_VOICE_SCRIPT.slice(0, nextCount));
        setStepIndex(nextCount);
    };

    const endCall = () => {
        if (connectTimerRef.current) {
            clearTimeout(connectTimerRef.current);
            connectTimerRef.current = null;
        }
        setCallState('ended');
    };

    const handleMicAction = () => {
        if (callState === 'idle' || callState === 'ended') {
            startNewCall();
        } else if (callState === 'connected') {
            advanceConversation();
        }
    };

    const isEscalated = transcript.some((entry) => entry.escalated);
    const hasMoreTurns = callState === 'connected' && stepIndex < SAMPLE_VOICE_SCRIPT.length;
    const isCallActive = callState === 'connecting' || callState === 'connected';

    const micButtonLabel =
        callState === 'idle' || callState === 'ended'
            ? 'Start Simulated Call'
            : callState === 'connecting'
                ? 'Connecting...'
                : hasMoreTurns
                    ? 'Simulate Next Turn'
                    : 'Sample Call Complete';

    return (
        <section
            className="dashboard-section"
            id="voice-assistant-panel"
            aria-labelledby="voice-assistant-heading"
        >
            <div className="section-title-group">
                <span className="eyebrow">SIMULATED VOICE CONCIERGE</span>
                <h2 id="voice-assistant-heading">Voice Assistant</h2>
                <p>
                    Interactive voice-call UI simulation demonstrating call states, sample
                    transcripts, and human-support escalation. No audio or microphone access is used.
                </p>
            </div>

            <div className="voice-shell">
                <div className="voice-status-bar">
                    <div
                        className={`voice-status-pill state-${callState}`}
                        role="status"
                        aria-live="polite"
                    >
                        <span className="voice-status-dot" aria-hidden="true"></span>
                        <span>
                            <strong>Status:</strong> {callState.toUpperCase()} — {STATUS_LABELS[callState]}
                        </span>
                    </div>

                    {isEscalated && (
                        <div className="voice-escalation-badge" role="status">
                            <span aria-hidden="true">!</span>
                            <span>Human Support Escalation Active (Reception)</span>
                        </div>
                    )}
                </div>

                <div className="voice-controls">
                    <button
                        type="button"
                        className={`voice-mic-button state-${callState}`}
                        onClick={handleMicAction}
                        disabled={callState === 'connecting' || (callState === 'connected' && !hasMoreTurns)}
                        aria-label={micButtonLabel}
                    >
                        <span className="voice-mic-icon" aria-hidden="true">
                            <svg
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="1.9"
                                aria-hidden="true"
                            >
                                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                                <line x1="12" y1="19" x2="12" y2="22" />
                            </svg>
                        </span>
                        <span>{micButtonLabel}</span>
                    </button>

                    <button
                        type="button"
                        className="voice-end-button"
                        onClick={endCall}
                        disabled={!isCallActive}
                    >
                        End Call
                    </button>
                </div>

                <div
                    className="voice-transcript"
                    role="log"
                    aria-live="polite"
                    aria-label="Simulated voice call transcript"
                >
                    <div className="voice-transcript-header">
                        <h3>Call Transcript</h3>
                        <span>
                            {transcript.length} / {SAMPLE_VOICE_SCRIPT.length} turns
                        </span>
                    </div>

                    {transcript.length === 0 ? (
                        <p className="voice-empty-note">
                            {callState === 'connecting'
                                ? 'Establishing simulated voice connection...'
                                : 'Press "Start Simulated Call" to reset and begin the sample guest call.'}
                        </p>
                    ) : (
                        <ul className="voice-transcript-list">
                            {transcript.map((entry) => (
                                <li
                                    key={entry.id}
                                    className={`voice-line speaker-${entry.speaker.toLowerCase()}${entry.escalated ? ' is-escalated' : ''}`}
                                >
                                    <strong className="voice-speaker">{entry.speaker}:</strong>{' '}
                                    <span>{entry.text}</span>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
            </div>
        </section>
    );
}

export default VoiceAssistant;
