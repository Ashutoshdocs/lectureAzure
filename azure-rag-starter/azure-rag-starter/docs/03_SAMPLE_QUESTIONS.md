# 03 — Sample questions for testing

Use these in the Foundry playground and in the Streamlit app. Expected answers come from `data/aurora_employee_handbook.md`.

## Simple lookups
| Question | Expected answer |
|---|---|
| How many days of earned leave do I get per year? | 18 days (1.5 per month) |
| What is the WFH internet reimbursement limit? | Up to ₹1,500 per month |
| How long is paternity leave? | 15 working days, within 6 months of birth/adoption |
| What's the IT service desk phone number? | +91-80-4000-1234 (24×7) |
| Minimum password length? | 14 characters, MFA mandatory |
| When are salaries credited? | Last working day of each month |

## Multi-fact / reasoning
| Question | Expected answer |
|---|---|
| I'm a G4 manager travelling to Mumbai. What's my hotel limit? | ₹6,500 + 20% metro uplift = ₹7,800 per night |
| How many days of earned leave can I carry forward and how many can I encash? | Carry forward up to 30; encash up to 10 once a year (March payroll) |
| I lost my laptop at the airport. What do I do and by when? | Report to IT Service Desk within 2 hours; for security incidents report within 1 hour |
| What's my notice period as a Senior Engineer (G3)? | 30 days |
| Can I work from Dubai for two weeks? | Not without written approval from HR, Legal and InfoSec |

## Should be refused / "not found"
| Question | Expected behaviour |
|---|---|
| What's the capital of France? | "I couldn't find that in the company documents." |
| What is the CEO's salary? | Not in the documents |
| What is Aurora's leave policy in the US office? | No US office in the documents → not found |

## Citation check
Every factual answer should cite `aurora_employee_handbook` (PDF or MD).
