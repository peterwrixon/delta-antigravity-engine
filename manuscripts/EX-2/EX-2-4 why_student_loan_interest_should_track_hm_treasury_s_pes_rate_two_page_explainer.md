# Why Student Loan Interest Should Track HM Treasury's PES Rate: A Plain-English Explainer

**Project DELTA | Pillar 2 — Higher Education & Student Finance**

*Two-Page Proof-of-Concept Note | Reconciled to Research Paper 2 (Model v0.4.1) | December 2026*

> **Independent Commission Notice:** Project DELTA is an independent analytical research workstream. No UK political party, government department, statutory regulator, or external institute has commissioned or endorsed this note. All figures below reconcile to Project DELTA Research Paper 2 (Model v0.4.1) using publicly available UK data as of December 2026, intended to test the case in principle and invite scrutiny.

## 1. The Perplexing Annual Statement

Anyone who has checked their Student Loans Company annual statement will recognise the most perplexing feature of the English system: why does the government bother showing a seemingly abstract interest figure, when monthly repayments are limited to 9% of earnings above the threshold and any unpaid balance is cancelled after 30 or 40 years?

It is a fair question—and answering it might help lower the temperature on any possible fears graduates hold about student finance. Keeping the **9% repayment rate**, the **statutory earnings threshold** (£25,000 today, rising with inflation to £26,025 in April 2027), and the **40-year cancellation rule** completely untouched, that printed interest rate still has three real-world consequences:

* **For lower-earning graduates, it raises no extra cash:** Under Plan 2 (2012–2023 starters), **81%** of borrowers are expected to have the remainder of their loan cancelled 30 years after graduation; under Plan 5 (post-2023 starters), nearly half (**48%**) will have theirs cancelled after 40 years. Showing a balance compounding at 4.1% to 6.0% a year does not collect an extra penny from these graduates, yet it can still create potential stress or confusion where communications fall short.

* **For middle- and higher-earning graduates, lifetime repayments can exceed the government's own cost:** Just over half of Plan 5 starters are expected to clear their loan in full. Under Plan 2, some graduates pay back more over their lifetime—when valued on the government's own accounting terms—than the loan cost to provide, even if high interest stops their balance from visibly reaching zero. In practice, the interest rate decides how many extra years graduates keep paying 9%, and whether they end up paying an additional surcharge.

* **Inside Whitehall, two differing accounting frameworks complicate the debate:** Because two different public bodies value student loans using two different interest rates, the UK government currently publishes two seemingly contradictory official figures for the taxpayer cost of the exact same debt. While each account serves a different specified purpose, the split makes conversations much harder to follow both in and out of Westminster.

## 2. Whitehall's "Two Sets of Books" Problem

Imagine asking two accountants to value the exact same £100 IOU, and one says *"you will lose £38"* while the other says *"you will lose £53"*. That is what happens in Whitehall today.

* **The Department for Education (DfE)** values its student loan book under **IFRS 9** using HM Treasury's **PES financial instruments discount rate**—currently **2.45% nominal** under *PES (2025) 09*. Published once a year under a fixed Treasury methodology, this rate is a **10-year rolling average of long-term UK government borrowing rates**, giving departments a stable benchmark for fair valuation of long-term public financial assets without distorting annual accounts whenever bond markets fluctuate.

* **The Office for National Statistics (ONS)** values the exact same student repayments using whatever **contractual interest rate** is printed on the student's loan statement (**4.10% nominal** on Plan 5 in 2026–27; up to **6.00% nominal** on Plan 2).

Whenever the interest rate charged to students drifts away from HM Treasury's PES benchmark, the two official subsidy numbers pull apart mechanically—opening a **2.0 percentage point gap** on Plan 5 (32% DfE vs. 30% ONS) and a **14 percentage point gap** on Plan 2 (38% DfE vs. 53% ONS).

## 3. Locking Student Loan Interest to the Floating PES Rate

The cleanest fix is also the simplest: **link student loan interest directly to whatever HM Treasury's floating annual PES discount rate is each year**. Because the PES rate follows a fixed, transparent methodology—the closest smoothed average of historical UK government borrowing rates, already used by the DfE under IFRS 9 for fair valuation of the loan stock—this removes political guesswork from setting student loan interest.

Under *PES (2025) 09*, HM Treasury publishes a flat **2.45% nominal** discount rate alongside its indicative RPI path of **3.00% up to February 2030** and **2.10% thereafter** (reflecting the planned 2030 RPI reform). In simple real terms, that sits around **RPI − 0.55% up to February 2030** and **RPI + 0.35% from February 2030 onward**—meaning the interest rate remains a variable rate linked to the Treasury's published benchmark, shifting smoothly after 2030 as the PES paper sets out.

Rather than choosing between two flawed extremes—charging **0% interest** (which hands a large taxpayer giveaway mainly to the highest-earning 10% of graduates, since lower earners have unpaid balances cancelled anyway) or charging **punitive RPI+3% rates** (which acts as a stealth surcharge on middle-to-upper earners)—tracking the floating PES rate turns student loans into transparent public social insurance:

*Note on figures: All columns above are preliminary estimates produced by Project DELTA's open-source model so that current law and the proposed reforms are compared strictly like-for-like on identical earnings and inflation assumptions. They are independent model estimates rather than official DfE or ONS forecasts, though the baseline is closely calibrated to DfE's official July 2026 publication (which forecasts a 33% RAB charge and 55% full repayment for Plan 5, and a 39% RAB charge for Plan 2).*

| Student Loan Metric (Constant 2026 Prices, English FT Undergraduates) | Plan 2 Baseline *(6.00% Cap, 30-Yr)* | Plan 5 Baseline *(4.10% in 2026–27, 40-Yr)* | PES Alignment Alone *(Plan 5 Terms, Layer 1)* | Combined Package *(PES + Housing + Grants + TRAC)* | Plain-English Impact | 
| ----- | ----- | ----- | ----- | ----- | ----- | 
| **Contractual Nominal Interest Rate (2026–27)** | Up to **6.00%** | **4.10%** *(RPI)* | **2.45%** *(Current PES)* | **2.45%** *(Current PES)* | Cuts nominal interest by **1.65 to 3.55 percentage points** today. | 
| **RAB Subsidy Estimate (DfE Methodology)** | 38% | 32% | **31%** | **30%** | PES alignment alone trims subsidy slightly; pairing with lower debt (£38,925 mean) lowers it further. | 
| **D.99 National Accounts Subsidy Estimate (ONS Methodology)** | 53% | 30% | **31%** | **30%** | Exact **0.0 percentage point gap** between DfE and ONS methodologies in both reformed columns. | 
| **Subsidy on Full Repayers** | Additional surcharge | Small mismatch | **Exact 0.0%** | **Exact 0.0%** | Full repayers neither overpay a stealth surcharge nor receive a rich-earner windfall. | 
| **Share of Borrowers Clearing in Full** | 19% | 53% | **51%** | **55%** | PES alignment alone keeps full repayment near half; the full package lifts it to 55% by cutting debt. | 

With the two rates locked together, **every single remaining penny of public subsidy** (31% under PES alignment alone, falling to 30% across the combined package) goes strictly to genuine income-contingent credit insurance for lower-earning graduates—rather than loan policy interest rate and discount rate differences. Under the combined package, expected unpaid loan write-offs for middle earners in Lifetime Earnings Decile 5 fall by **7.3 percentage points** (from 23% to 16%) without adding a single penny to individual monthly payslip deductions.

## 4. Why a Floating Rate Beats a Fixed Rate—and Three Candid Trade-Offs

Because the PES rate updates once a year, a natural follow-up question is why student loan interest should float annually rather than being locked for life at the rate in force when a student starts university. Model testing shows that a **floating annual rate** wins on three counts: it treats every year's entrants equally, it never alters the size of an individual monthly 9% PAYE deduction (even though interest rates still affect how many years full repayers continue paying and their total lifetime amount repaid), and under **ONS Section 5.4 accounting rules**, routine annual PES resets score cleanly as **balance-sheet revaluations** rather than creating sudden swings in the Chancellor's annual borrowing deficit.

### Three Candid Trade-Offs to Acknowledge

* **The Live Gilt Lag (The Rate Will Drift Upward Gradually):** Transparency matters here. HM Treasury's current 2.45% PES rate is a backward-looking 10-year rolling average that sits more than two percentage points below live 2026 UK government borrowing rates (4.50% to 5.30% nominal). As higher post-2022 borrowing costs roll into that 10-year average, the floating PES rate will drift gently upward over time—meaning borrowers will see smooth, predictable adjustments rather than a permanent 2.45% freeze.

* **Prospective Reform Only (Legacy Plan 2 Borrowers):** These recommendations apply to new cohorts entering under the reformed system rather than rewriting existing loan contracts retroactively. Any separate relief for legacy Plan 2 graduates—such as unfreezing repayment thresholds ahead of April 2030—would need to be legislated and funded transparently as its own parliamentary decision.

* **Clearer Communication Remains Essential:** Even at a lower, fairer interest rate, balances will still grow slowly during periods of low earnings. Pairing PES-linked interest with clearer annual statements—explaining plainly how 9% income-contingent protection works—is essential to lowering the temperature around student finance.

*For the full mathematical proof of DfE-to-ONS convergence, 100-basis-point interest-rate stress tests, and open-source Python code, see Project DELTA Research Paper 2 (RP-2) and Policy Paper 2 (PP-2).*