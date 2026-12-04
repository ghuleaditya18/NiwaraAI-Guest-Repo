# Day 1 – NiwaraAI Guest Interface
## Layout Audit and Bug Log

**Date:** 4 December 2026  
**Project:** NiwaraAI Guest Interface  
**Technology:** React, Vite, HTML5, CSS3

### 1. Initial Observation

The project initially contained the default React + Vite starter page. The default demonstration content was removed, and the basic NiwaraAI Guest Interface was developed from scratch.

### 2. Issues Identified and Resolutions

| No. | Issue / Observation | Cause | Resolution | Status |
|---|---|---|---|---|
| 1 | Default Vite content displayed | Starter template | Replaced with NiwaraAI Guest Interface structure | Fixed |
| 2 | Inconsistent default browser spacing | Default browser styles | Implemented global CSS reset | Fixed |
| 3 | Header alignment | Required component alignment | Applied Flexbox | Fixed |
| 4 | Information card arrangement | Required responsive columns | Implemented CSS Grid | Fixed |
| 5 | Input and button alignment | Form layout requirements | Applied Flexbox | Fixed |
| 6 | Mobile horizontal overflow | Required verification | Tested at 375px; no overflow detected | Passed |
| 7 | HTML heading structure | Semantic HTML requirement | Verified exactly one H1 | Passed |
| 8 | Clickable div elements | Semantic HTML requirement | Verified no clickable div elements | Passed |

### 3. Responsive Layout Verification

Mobile viewport: 375px

| Test | Actual Result | Status |
|---|---|---|
| Viewport width | 375px | Passed |
| Document width | 375px | Passed |
| Horizontal overflow | False | Passed |
| Information cards | Single-column layout | Passed |
| Navigation | Wraps onto another row | Passed |
| Input and button | Fit within available width | Passed |

### 4. HTML Semantic Verification

- One H1 heading verified.
- Semantic header, nav, main, section and footer elements implemented.
- Buttons used for actions.
- Labels associated with input fields.
- No clickable div elements detected.

### 5. CSS Concepts Implemented

- CSS Box Model
- box-sizing: border-box
- CSS variables for spacing
- Flexbox for component alignment
- CSS Grid for information cards
- Gap-based spacing

### 6. Final Outcome

The initial NiwaraAI Guest Interface structure was successfully developed.

The desktop and mobile layouts were visually inspected, and the 375px horizontal overflow test passed.

The interface is ready for the next development stage: visual design and refinement on Day 2.