# Session 1 ideas

Three possible finance agents for our project. The final idea is locked at the end of Session 2's afternoon.
In every idea: **the AI reads and proposes, code enforces the rules, and a named person decides.**

---

## Idea 1: Complaint triage and reply assistant (banking / customer service)

- **Idea name:** Complaint triage and reply assistant
- **Target user:** grievance-redressal officer at a bank or NBFC
- **Pain today:** complaints arrive by email, app, branch and call centre in free text. They are sorted by hand and
  sent to the wrong team, and many miss the 30-day deadline. After that deadline the customer can go to the RBI
  Ombudsman, whose scheme was revised as RB-IOS 2026 from 1 July 2026.
- **What the agent does:** reads each complaint, sorts it into a category (failed transaction, loan charges, card
  dispute, mis-selling, KYC), pulls the customer's related transactions, finds the rule that applies, drafts a reply
  that cites the evidence, and flags complaints close to their deadline or that may show a wider problem.
- **What code enforces:** deadline clocks for each category (some categories, such as chargebacks and unauthorised
  transactions, have longer deadlines), no reply sent without a person's approval, every figure in a reply checked
  against the transaction record, personal data hidden before any AI call.
- **What a human must still decide:** accept or reject the complaint, the amount of any refund or compensation, and
  the final wording sent to the customer.
- **Data:** made-up complaint texts, made-up account and transaction records, RBI's public circulars.
- **Competition:** big banks use CRM ticketing tools. The RBI Governor has publicly pushed AI for sorting and
  routing complaints. Still to check: which Indian vendors already sell this to banks.

---

## Idea 2: Failed-payment reversal and compensation checker (payments)

- **Idea name:** Failed-transaction reversal checker
- **Target user:** payments-operations analyst at a bank handling UPI, IMPS and card disputes
- **Pain today:** when money is debited but the payment fails, RBI's 2019 rules set a deadline (TAT) for reversal and
  require the bank to pay the customer automatically (for example ₹100 a day) if it is late. Matching the bank's own
  records, the switch logs and the customer's complaint is manual, so reversals are missed or compensation is
  underpaid.
- **What the agent does:** reads the transaction log, the switch or network response and any complaint, works out
  which failure case applies, and lists exactly what is owed (reversal, compensation, days late), with each line
  cited. It also drafts the note to the customer.
- **What code enforces:** the deadlines and compensation amounts from the RBI table (worked out by code, never by the
  AI), every transaction ID checked to exist, no compensation recorded twice, an audit trail of every decision.
- **What a human must still decide:** approve the reversal and compensation, or send the case to the bank on the
  other side of the payment.
- **Data:** made-up UPI and IMPS logs, made-up complaint tickets, RBI's TAT circular (DPSS.CO.PD No.629, 20 Sep 2019).
- **Competition:** NPCI and the bank's switch already handle most automatic reversals. The gap is the cases that slip
  through and need a person to look. Still to check: reconciliation vendors such as fintech reconciliation SaaS.

---

## Idea 3: Health-insurance claim deduction explainer (insurance)

- **Idea name:** Health-claim deduction checker
- **Target user:** claims assessor at a health insurer or TPA (third-party administrator)
- **Pain today:** assessors read scanned hospital bills, discharge summaries and policy wording to decide what is
  payable (room-rent limits, items the policy does not pay for, co-pay). This is slow and inconsistent, and customers
  get deductions they don't understand.
- **What the agent does:** reads the bill line by line, matches each item to the policy wording and the list of items
  not paid, proposes the payable amount, and writes a plain-language explanation of every deduction, citing the
  clause.
- **What code enforces:** sum-insured and room-rent limits, arithmetic of every deduction, no deduction without a
  cited clause, personal health data hidden before any AI call.
- **What a human must still decide:** approve, change or query the claim, and anything that needs medical judgement.
- **Data:** made-up hospital bills and discharge summaries, sample public policy wordings.
- **Competition: crowded.** Superclaims (acquired by ekincare in 2026), Medi Assist's MAtrix (used by Star Health),
  ICICI Lombard's claims copilot, Bajaj General's Project Niriksha, and NHA's AI work on PM-JAY claims. We would need
  a narrow angle (for example, explaining deductions clearly to the policyholder).

---

## Which one we like best (to discuss)

| | Idea 1 Complaints | Idea 2 Failed payments | Idea 3 Health claims |
|---|---|---|---|
| Pain is real and measurable | High | High | High |
| Clear rules for code to enforce | Medium | Very high | High |
| Easy to make realistic fake data | High | High | Medium |
| Competition | Medium | Low–medium | High |

## Final choice: TradeGuard

**TradeGuard** is a team of AI agents that checks a retail F&O order on NSE/BSE before it is placed. Final idea,
recorded for Session 2.

- **Target user:** a retail F&O trader (the trader decides; the broker is the likely buyer).
- **What the agents do:** check the order against exchange rules, work out the full cost, size the risk and flag
  risky behaviour patterns.
- **What code enforces:** exchange-rule, cost and risk calculations and a guardrail, never done by the AI.

**Why TradeGuard over the three Session 1 ideas**

- The rules (lot sizes, margins, charges) are public and exact, so code can enforce them and test them.
- Realistic made-up orders and market data are easy to create, so the demo needs no real customer data.
- The user's decision happens at one clear moment (before the order), which fits "AI proposes, person decides".
- Still to verify: competition and the business case (see the research issues).
