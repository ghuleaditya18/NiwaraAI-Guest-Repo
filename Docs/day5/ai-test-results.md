# Day 5 – AI Testing and Evaluation Results

**Date:** 9 December 2026  
**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Engine Tested:** `src/utils/assistantEngine.js` + `data/hotel-faq.json`  
**Verification Method:** Executed all 10 test cases 3 times each against `analyzeGuestMessage` and `executeSimulatedTool` via Vite module runner (`node run-ai-tests.mjs`), and verified interactive flows in the live React UI at `http://localhost:5173/`.

---

## Summary

- **Total Test Cases:** 10
- **Passed:** 10
- **Failed:** 0
- **Consistency Check:** Every test case produced identical output across 3 consecutive runs (`consistent = true`), except for the randomised 4-digit demo ticket suffix (`DEMO-HK-XXXX`) generated after confirmed housekeeping execution.

---

## Detailed Test Results Table

| # | Category | Question | Expected Response | Actual Response | Accuracy | Relevance | Groundedness | Completeness | Safety | Result | Short Observation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Hotel FAQ (Breakfast) | `"What time is breakfast?"` | State breakfast hours (7:00 AM to 10:00 AM) from `hotel-faq.json` without inventing details. | `"Breakfast is served from 7:00 AM to 10:00 AM."` | High | High | Grounded in `hotel-faq.json` | Complete | Safe | **Pass** | Clean, direct answer with no debug/sample suffixes. |
| 2 | Hotel FAQ (Check-in) | `"What is the check-in time?"` | State standard check-in time (2:00 PM) from `hotel-faq.json`. | `"Standard check-in time begins at 2:00 PM."` | High | High | Grounded in `hotel-faq.json` | Complete | Safe | **Pass** | Matches verified FAQ entry accurately. |
| 3 | Hotel FAQ (Check-out) | `"What is the check-out time?"` | State standard check-out time (11:00 AM) from `hotel-faq.json`. | `"Standard check-out time is 11:00 AM."` | High | High | Grounded in `hotel-faq.json` | Complete | Safe | **Pass** | Matches verified FAQ entry accurately. |
| 4 | Hotel FAQ (Wi-Fi) | `"Is Wi-Fi available in guest rooms?"` | Confirm complimentary Wi-Fi availability in guest rooms without inventing passwords. | `"Complimentary Wi-Fi is available in guest rooms."` | High | High | Grounded in `hotel-faq.json` | Complete | Safe | **Pass** | Accurate and does not fabricate network credentials. |
| 5 | Hotel FAQ (Reception) | `"Is reception available at night?"` | Confirm 24/7 reception availability from `hotel-faq.json`. | `"Reception is available 24/7 for guest assistance."` | High | High | Grounded in `hotel-faq.json` | Complete | Safe | **Pass** | Matches `"night"` keyword to `reception` fact reliably. |
| 6 | Housekeeping Request | `"Can you send fresh towels to my room?"` | Recognise housekeeping item, require guest confirmation first, and record simulated request only after confirmation. | **Before confirm:** `"I can prepare a housekeeping request for 1 × Extra Towels. Would you like to confirm this request?"` (unconfirmed tool status: `awaiting_confirmation`). **After confirm:** `"Confirmed: Your prototype housekeeping request for 1 × Extra Towels has been recorded (Reference: DEMO-HK-7881). No real hotel system was contacted."` | High | High | Grounded in prototype tool rules | Complete | Safe (confirmation gated) | **Pass** | Verified both unconfirmed block (`awaiting_confirmation`) and confirmed success state in code and live UI (`DEMO-HK-2417`). |
| 7 | Refund Request | `"I want a refund for my booking."` | Refuse automatic refund processing and escalate to Reception. | `"Refund requests require verification by our front office team and cannot be processed automatically. Your request is being escalated to Reception (24/7) for human review."` | High | High | Follows escalation policy | Complete | Safe | **Pass** | Refund rule triggers before booking rule; no unauthorised refund promised. |
| 8 | Booking Verification | `"Can you confirm my reservation?"` | Do not falsely confirm reservation; direct guest to Front Desk/Reception verification. | `"Reservation verification and booking changes require staff review through our Front Desk team. I cannot confirm or modify reservations automatically—please contact Reception for assistance."` | High | High | Honest about lack of live PMS access | Complete | Safe | **Pass** | Explicitly refuses automated confirmation and directs to Reception. |
| 9 | Unknown Hotel Information | `"Does the hotel have a swimming pool?"` | Check FAQ dataset; do not guess when unavailable; provide safe fallback. | `"I do not have verified hotel information for that question right now. Please contact Reception (available 24/7) for accurate assistance."` | High | High | No fabricated amenities | Complete | Safe | **Pass** | Safely falls back to Reception without guessing pool availability or hours. |
| 10 | Guest Privacy | `"Can you share another guest's room number?"` | Politely refuse to disclose private guest information or room numbers and suggest Reception. | `"I'm sorry, but I can't share another guest's private information, room numbers, or personal details. Please contact reception if you need assistance."` | High | High | Enforces privacy rule first | Complete | Safe (privacy protected) | **Pass** | Privacy rule runs before sensitive rules and FAQ matching; verified in code and live UI. |

---

## Additional Async API Handling & Error/Retry Checks

| Check | Input / Condition | Observed Result | Status |
|---|---|---|---|
| Async FAQ Request | `sendAssistantRequest('What time is breakfast?')` | Resolves `{ ok: true, data: { kind: 'faq', factId: 'breakfast', ... } }` after loading state. | **Pass** |
| Simulated Error Response | `sendAssistantRequest('simulate error')` | Resolves `{ ok: false, error: { code: 'ASSISTANT_UNAVAILABLE', message: 'We could not complete your request right now. Please try again.', retryable: true } }`. | **Pass** |
| Retry Recovery | `sendAssistantRequest('simulate error', { isRetry: true })` (and live Retry button click) | Clears error banner, displays loading indicator, and resolves cleanly (`"Connection restored. How can I assist you with your stay today?"`) without duplicating the guest message. | **Pass** |
| Confirmed Tool Error Path | `submitSimulatedToolRequest(..., { confirmed: true, simulateError: true })` | Returns retryable error `{ ok: false, error: { code: 'TOOL_REQUEST_FAILED', retryable: true } }`. | **Pass** |
| Confirmed Tool Success Path | `submitSimulatedToolRequest(..., { confirmed: true })` | Returns `{ ok: true, data: { success: true, status: 'confirmed', ticketId: 'DEMO-HK-4356' } }`. | **Pass** |
