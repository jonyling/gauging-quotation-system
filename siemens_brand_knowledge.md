# Siemens Brand Knowledge

**Purpose**  
This file captures tacit knowledge and portfolio expertise for Siemens process instrumentation and related products that GA actively quotes/supplies.  
It serves as the **gold-standard example** for the Hermes offline catalog-maintenance agent.  
High-quality content here enables reliable drafting of product catalogs, selection logic, accessories, and pseudo-pricing for Siemens and (later) other brands.

**Two-layer approach**  
1. This human-friendly `.md` file (interview notes + structure)  
2. Derived structured data: `siemens_catalog.csv` + pseudo-price list (for RAG, quoting support, and agent use)

---

## 1. Brand Role For Gauging

**What Siemens products does GA usually quote/supply?**  
**Which product lines are strategic vs occasional?**

**Guiding questions:**
- Which Siemens portfolios or divisions does GA actively work with on a regular basis? (e.g. SITRANS Process Instrumentation, SIPART, SIWAREX, etc.)
- Which families or series are considered **core/strategic** for GA’s business?
- Are there any lines that are quoted only occasionally or for specific project types?
- Any notable positioning or advantages GA highlights when offering Siemens vs competitors?

**Answers / Notes:**

---

## 2. Main Product Families

**Example structure:**
- SITRANS P: pressure / differential pressure
- SITRANS F: flow
- SITRANS L: level
- SITRANS T: temperature
- SIPART PS2: valve positioner
- SIWAREX: weighing / load cells

**Guiding questions:**
- List the main Siemens product families relevant to GA, with a short one-line description of what each measures or does.
- For each family, note the most commonly quoted series or model ranges (e.g. SITRANS P320/P420, MAG 5100W, LR radar series, etc.).
- Are there clear “go-to” or default families/series for common customer requests?

**Answers / Notes:**

---

## 3. Applications

**For each family (or key products), describe where it is typically used.**

**Common application areas mentioned:**
- FPSO
- Tank farms / terminals
- Chemical plants
- Water / wastewater
- Utilities
- Skid metering
- Custody transfer
- Hazardous area (Zone 0/1/2, Class I Div 1/2, etc.)
- Hygienic processes
- Others relevant to GA

**Guiding questions:**
- For each major family, what are the typical industries and specific applications?
- Any families that are particularly strong or frequently used in certain sectors (e.g. oil & gas, water, chemical)?
- Any notable use-case patterns or “this family shines in X application because…” insights?

**Answers / Notes:**

---

## 4. Product Selection Rules

**Example rules:**
- If customer asks for pressure transmitter → start with SITRANS P320/P420
- If hygienic flow → consider MAG 1100F
- If water/wastewater magflow → consider MAG 5100W
- If ultrasonic level → consider LUT/LU 5100 family
- If radar level → consider LR series

**Guiding questions:**
- What are your common decision rules or “if customer needs X, I usually recommend Y” patterns?
- How do you choose between different technologies within a category (e.g. magflow vs ultrasonic vs vortex vs Coriolis for flow; radar vs ultrasonic for level)?
- What factors drive selection for hazardous area, SIL, communication protocol, or specific process conditions?
- Any quick “default recommendations” for frequent request types?

**Answers / Notes:**

---

## 5. Typical Quote Lines

**What do we quote as separate line items?**

**Examples:**
- Transmitter
- Sensor / primary element
- Display / local indicator
- Mounting kit
- Manifold
- Cable glands
- Commissioning
- Certificates

**Guiding questions:**
- What components or accessories are typically broken out as separate line items in a Siemens quote?
- Are there common bundles, packages, or “recommended accessories” you often include?
- Any items that are almost always added (e.g. cable glands, sun shades, manifolds)?

**Answers / Notes:**

---

## 6. Pricing Logic

**Pseudo-list price assumptions and rough bands (SGD).**

**Guiding questions:**
- What are rough order-of-magnitude list price ranges (in SGD) for typical configurations?
  - Basic pressure / DP transmitter
  - Higher-end or special-application DP transmitter
  - Complete magflow meter (sensor + transmitter)
  - Radar level transmitter
  - SIPART PS2 positioner
  - Other common items
- What are the main price drivers or multipliers (materials, range, approvals, communication, accuracy, etc.)?
- Any rules of thumb you use when ballparking a quote?

**Answers / Notes:**

---

## 7. Exceptions / Warnings

**Guiding questions:**
- Which products or applications almost always require datasheet review or factory confirmation before quoting?
- Are there situations where factory sizing or additional process data is normally needed?
- Any known obsolete, superseded, or “avoid recommending without checking” models?
- Common pitfalls, gotchas, or caveats when quoting Siemens products (lead time, hazardous approvals, etc.)?

**Answers / Notes:**

---

## 8. Example RFQs And Preferred Responses

**Format example:**

**Customer:**  
[Customer request or RFQ excerpt]

**Preferred Siemens family / models:**  

**Typical accessories / line items:**  

**Notes / reasoning:**  

---

**Guiding prompt:**  
Please provide 4–6 real or realistic example customer requests (anonymized if needed) along with how you would typically respond — preferred family, key accessories, and any notes. These examples are extremely valuable for training the agent on your preferred patterns and response style.

**Answers / Notes:**

---

## Usage Notes

- This file is the **source of truth** for Siemens tacit knowledge.
- After filling, we will review and then extract structured rows for `siemens_catalog.csv` and pseudo-pricing.
- The curated Siemens content will become the **gold-standard example** that Hermes uses to draft catalogs for other brands.
- Uncertain or draft rows can be marked clearly for later human review.

**Ready to begin filling.**  
We can go section by section, family by family, or start with whichever part you prefer. Just tell me where you’d like to start.