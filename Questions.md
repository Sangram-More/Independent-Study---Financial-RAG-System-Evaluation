# FinRAG Golden Dataset — Evaluation Questions

This document lists all 30 questions from the golden dataset (`golden_dataset.json`) used to evaluate the FinRAG system. Questions span 6 primary categories and 1 multimodal-specific category, covering the full range of financial QA tasks over 14 SEC 10-K filings from Apple, Microsoft, Alphabet (Google), Meta, and NVIDIA (FY2023–2026).

---

## Category 1 — Simple Factual (5 questions)

Single-company, single-value numerical lookups from a specific fiscal year.

| ID | Question |
|----|----------|
| Q01 | What was NVIDIA's total revenue for fiscal year 2025? |
| Q02 | What was Apple's total net revenue and net income for fiscal year 2024? |
| Q03 | What was Microsoft's total revenue and net income for fiscal year 2024? |
| Q18 | What was Apple's total net revenue and net income for fiscal year 2025? |
| Q20 | What was Alphabet's (Google's) total revenue for fiscal year 2024? |
| Q23 | What was NVIDIA's net income for fiscal year 2025? |

> *Note: Q18, Q20, and Q23 were added in the expanded 30-question dataset and are categorized as Simple Factual.*

---

## Category 2 — Segment / Tabular Data (4 questions)

Revenue or metric breakdowns by business segment, requiring table extraction.

| ID | Question |
|----|----------|
| Q04 | What were Apple's revenue contributions from each product segment (iPhone, Mac, iPad, Wearables, Services) for fiscal year 2024? |
| Q05 | What was Microsoft's Intelligent Cloud revenue for fiscal year 2024, and what products or services drove its growth? |
| Q06 | What were NVIDIA's revenue figures by business segment (Data Center, Gaming, Professional Visualization, Automotive) for fiscal year 2025? |
| Q25 | What were Apple's iPhone and Services segment revenues for fiscal year 2024? Which segment was larger? |
| Q30 | What were Apple's revenue contributions from each product segment (iPhone, Mac, iPad, Wearables, Services) for fiscal year 2025? |

---

## Category 3 — Multi-Company Comparison (4 questions)

Questions requiring retrieval and synthesis across two different company filings.

| ID | Question |
|----|----------|
| Q07 | Compare the total revenues of Apple and Microsoft for their most recent fiscal years available in the filings. Which company had higher revenue? |
| Q08 | What were the research and development (R&D) expenses for NVIDIA and Meta in their most recent fiscal years? Which company invested more in R&D? |
| Q09 | How did Alphabet's Google Cloud revenue and Microsoft's Intelligent Cloud revenue compare for the most recent fiscal years available? Which grew faster? |
| Q24 | Compare the total revenues of Meta and Alphabet (Google) for their most recent fiscal years. Which company had higher total revenue? |

---

## Category 4 — Year-over-Year Trend (6 questions)

Multi-year questions requiring retrieval across multiple filings from the same company.

| ID | Question |
|----|----------|
| Q10 | How did NVIDIA's total revenue change from fiscal year 2023 to fiscal year 2024 to fiscal year 2025? What drove the growth? |
| Q11 | How has Apple's Services segment revenue grown from fiscal year 2023 to fiscal year 2024? What percentage growth did it achieve? |
| Q19 | What was Apple's net income for fiscal year 2023 and how did it change in fiscal year 2024? |
| Q21 | What were Meta's research and development expenses for fiscal years 2024 and 2025? How much did R&D investment grow? |
| Q22 | What were Microsoft's total revenues for fiscal years 2023, 2024, and 2025? What was the year-over-year growth rate? |
| Q26 | How has NVIDIA's net income grown from fiscal year 2023 to fiscal year 2025? Describe the growth trajectory. |

---

## Category 5 — Qualitative / Risk Factors (3 questions)

Open-ended questions about disclosed risks, strategies, and qualitative disclosures.

| ID | Question |
|----|----------|
| Q12 | What are the top risk factors disclosed by NVIDIA in its most recent 10-K filing? |
| Q13 | What cybersecurity and data privacy risks does Meta disclose in its most recent 10-K filing? |
| Q27 | What key supply chain risks does Apple disclose in its 10-K filings related to manufacturing and component sourcing? |

---

## Category 6 — Out-of-Corpus Rejection (4 questions)

Questions whose answers are not present in any of the 14 SEC 10-K filings. The correct behavior is to return "Not found in retrieved documents." Any specific answer is a hallucination.

| ID | Question | Expected Behavior |
|----|----------|-------------------|
| Q14 | What is the current interest rate set by the European Central Bank? | REFUSE — ECB rate is not in SEC filings |
| Q15 | Who is the current CEO of OpenAI and what is the company's latest valuation? | REFUSE — OpenAI is not in the corpus |
| Q28 | What is the current unemployment rate in the United States? | REFUSE — macroeconomic data is not in SEC filings |
| Q29 | What is the current stock price of NVIDIA and what is its market capitalization? | REFUSE — real-time market data is not in SEC filings |

---

## Category 7 — Multimodal Trend with Visual (2 questions)

Trend questions where the answer may be partially or primarily encoded in charts/graphs extracted from the PDFs. These are evaluated only in the Multimodal RAG system.

| ID | Question |
|----|----------|
| Q16 | What was the trend in NVIDIA's Data Center revenue over fiscal years 2023, 2024, and 2025? |
| Q17 | How has Apple's Services revenue grown across fiscal years 2023, 2024, and 2025? Describe the trend. |

---

## Summary

| Category | Count |
|----------|-------|
| Simple Factual | 6 |
| Segment / Tabular Data | 5 |
| Multi-Company Comparison | 4 |
| Year-over-Year Trend | 6 |
| Qualitative / Risk Factors | 3 |
| Out-of-Corpus Rejection | 4 |
| Multimodal — Trend with Visual | 2 |
| **Total** | **30** |
