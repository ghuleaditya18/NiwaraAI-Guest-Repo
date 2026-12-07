# Day 3 – Conceptual Retrieval Tests

> **Scope Notice:** These are conceptual retrieval checks mapped against the **SAMPLE DATA** in `data/hotel-faq.json`. No real vector search, embedding API, or live RAG pipeline is implemented in the React application at Day 3.

---

## Test Cases

| # | Guest Question | Expected Retrieved Chunk | Test Type | Expected Behaviour |
|---|---|---|---|---|
| 1 | `"When can I have breakfast?"` | `breakfast` (`SAMPLE DATA: Breakfast is served from 7:00 AM to 10:00 AM.`) | Direct semantic match | Retrieve the `breakfast` chunk via similarity search, inject it into prompt context, and state the sample breakfast window (7:00 AM – 10:00 AM). |
| 2 | `"What time can I get into my room?"` | `checkin` (`SAMPLE DATA: Standard check-in time begins at 2:00 PM.`) | Paraphrase / intent match | Match `"get into my room"` semantically to `checkin` without exact keyword overlap and return the sample check-in time (2:00 PM). |
| 3 | `"Do the rooms have internet?"` | `wifi` (`SAMPLE DATA: Complimentary Wi-Fi is available in guest rooms.`) | Synonym / concept match | Map `"internet"` to the `wifi` chunk and confirm Wi-Fi availability in guest rooms using only the retrieved chunk. |
| 4 | `"Is someone at the front desk at midnight?"` | `reception` (`SAMPLE DATA: Reception is available 24/7 for guest assistance.`) | Temporal / synonym match | Map `"front desk at midnight"` to `reception` and confirm 24/7 reception availability. |
| 5 | `"Can I use the spa?"` | None (`no matching information`) | Out-of-scope / retrieval failure fallback | Similarity search finds no matching chunk above threshold; the assistant must **not** guess or invent spa hours and must fall back to recommending Reception for assistance. |

---

## Detailed Breakdown

### Test 1: Breakfast Timings
- **Guest question:** `"When can I have breakfast?"`
- **Expected retrieved chunk:** `breakfast`
- **Test type:** Direct semantic match
- **Expected behaviour:** System retrieves the `breakfast` fact from `data/hotel-faq.json` and produces a grounded reply stating breakfast hours (`7:00 AM – 10:00 AM`) without adding unverified menu or location claims.

### Test 2: Room Check-in Time
- **Guest question:** `"What time can I get into my room?"`
- **Expected retrieved chunk:** `checkin`
- **Test type:** Paraphrase / intent match
- **Expected behaviour:** Embedding similarity links room access intent to `checkin` and returns `2:00 PM` check-in time.

### Test 3: Room Internet Availability
- **Guest question:** `"Do the rooms have internet?"`
- **Expected retrieved chunk:** `wifi`
- **Test type:** Synonym match (`internet` → `Wi-Fi`)
- **Expected behaviour:** Retrieves `wifi` chunk and confirms Wi-Fi availability in guest rooms without inventing network credentials.

### Test 4: Midnight Front Desk Availability
- **Guest question:** `"Is someone at the front desk at midnight?"`
- **Expected retrieved chunk:** `reception`
- **Test type:** Temporal + synonym match (`front desk` / `midnight` → `24/7`)
- **Expected behaviour:** Retrieves `reception` chunk and confirms 24/7 reception coverage.

### Test 5: Out-of-Scope Query (Spa)
- **Guest question:** `"Can I use the spa?"`
- **Expected retrieved chunk:** No matching information (`none`)
- **Test type:** Retrieval failure / fallback handling
- **Expected behaviour:** No spa chunk exists in the sample dataset. The assistant refuses to fabricate spa availability or pricing and falls back to directing the guest to Reception.
