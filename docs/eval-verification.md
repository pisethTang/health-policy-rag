# Eval question verification

Checks the 21 existing questions in `data/eval/questions.jsonl` against the extracted policy text and adds 12 new ones (q022 to q033). The result is `data/eval/questions.reviewed.jsonl`. The original file is unchanged. Every question has `verified: false` until you check the evidence below.

All page numbers are **PDF page numbers**, matching the `--- page N ---` markers in `data/processed/text/<doc_id>.txt`. Quotes are exact text from that file; where a quote runs over a line break in the file, the break is shown as a space. Each Ctrl+F phrase sits on a single line of the file, so it can be searched as-is.

## 1. Summary

| What | Count |
|---|---|
| Existing questions with a doc_id | 18 |
| CORRECT (no change) | 13 |
| FIXED | 5 (q001, q004, q007, q015, q021) |
| PROBLEM | 0 |
| Out-of-scope questions confirmed as not answered by any document | 2 (q018, q019) |
| Adversarial question confirmed as a refusal | 1 (q020) |
| New questions added | 12 (q022 to q033) |
| Total in the reviewed file | 33 |
| Questions with an `also_in` field (answer also in another document) | 4 (q015, q017, q030, q031), see section 6 |

What the fixes were:

- **4 page fixes** (q001, q007, q015, q021): `pages` was missing a page where the answer is also stated.
- **1 answer fix** (q004): the answer left out a step the policy requires before deployment.

### How I decided which pages count

A page goes into `pages` if it states at least one specific fact from the gold answer, in the context of the question. That includes the Definitions section when a definition states one of those facts. It excludes contents pages, document history and reference lists. A yes/no verdict on its own does not count as a fact. Example: q001's 'Yes, you can skip the registry' is supported by p4 and p9 in general terms, but neither page says anything about Exempt-AI-2, public data or line approval, so they are left out.

Pages I considered and left out are listed in section 4 under 'Close calls', so you can add any you disagree with.

## 2. Part 1: existing questions

One row per evidence quote. A question with several pages has several rows.

| id | verdict | change made | PDF page | quote | Ctrl+F phrase |
|---|---|---|---|---|---|
| q001 | FIXED | pages [10] -> [7, 10]. Answer unchanged. | 10 | "Exempt-AI-2: AI not prohibited for use by the Australian or SA Governments, and not for CDS, with data that are publicly available." | `Chat-GPT summarising web-searched documents` |
|  |  |  | 10 | "approvals from line management, proportionate to the risk of the use case, are required before use." | `approvals from line management, proportionate to the risk` |
|  |  |  | 7 | "Appropriate approvals from line management should still be received proportionate to use case." *(Definition of Exempt AI: no registry listing needed, line approval still needed.)* | `Appropriate approvals from line management` |
| q002 | CORRECT | None. | 10 | "Exempt AI does not allow for clinical decision support (CDS)." | `Exempt AI does not allow for clinical decision support` |
| q003 | CORRECT | None. | 5 | "Be appointed by the Chief Executive, DHW." | `Be appointed by the Chief Executive, DHW` |
| q004 | FIXED | Answer: added the DHSA Information Asset Classification step (p5), which the policy says must happen before deployment. pages [5, 9] -> [5, 7, 9]. | 5 | "Prior to development and/or deployment of AI, complete the Digital Health SA (DHSA) Information Asset Classification and any further assessments they require." *(The step missing from the old answer.)* | `complete the Digital Health SA (DHSA)` |
|  |  |  | 5 | "Ensure deployed AI is registered on the SAH-AI-Registry and has a Use and Monitoring Plan." | `Ensure deployed AI is registered on the SAH-AI-Registry` |
|  |  |  | 7 | "Use and Monitoring Plan: An official plan that is required for all deployed AI in SA Health." *(Definitions section.)* | `required for all deployed AI in SA Health` |
|  |  |  | 9 | "template that must be completed, approved, and added to the AI Registry before deployment of AI in SA Health." *(Same page also has the Deployer list: 'Before deploying AI in SA Health you must'.)* | `added to the AI Registry before deployment of AI in SA Health` |
| q005 | CORRECT | None. | 4 | "Disclosure is required when the public is directly interacting with AI." | `Disclosure is required when the public is directly interacting` |
| q006 | CORRECT | None. All six clauses match the list. | 5 | "Procurement must include standard AI clauses covering:" | `Procurement must include standard AI clauses covering` |
| q007 | FIXED | pages [6] -> [5, 6]. Answer unchanged. | 5 | "The SAIWG must:" *(The list of SAIWG duties starts here; the Exempt AI bullet is its first item on p6. Without p5 the bullet has no actor.)* | `The SAIWG must:` |
|  |  |  | 6 | "Maintain the list of Exempt AI and review bi-annually." | `Maintain the list of Exempt AI and review bi-annually` |
| q008 | CORRECT | None. | 4 | "Ensure that Proof-of-concept (POC) development of AI for clinical decision support aligns with the protocols of an approved Human Research Ethics Committee (HREC) study." | `the protocols of an approved Human Research Ethics Committee` |
| q009 | CORRECT | None. | 5 | "Establish a Strategic AI Working Group (SAIWG) as an advisory committee, chaired by the Responsible AI Officer." *(Stated twice on p5.)* | `Chair the Strategic AI Working Group` |
| q010 | CORRECT | None. | 5 | "The incident manager allocates an initial Manager ISR within 48 hours (2 business days) of the incident" | `initial Manager ISR within 48 hours` |
| q011 | CORRECT | None. | 5 | "Manager ISR 3 and 4 incidents require a simple review through: o Single/local clinician review. o Cluster incident review depending on the incident impact." | `Manager ISR 3 and 4 incidents require a simple review` |
| q012 | CORRECT | None. | 6 | "The review structure recommended in this guideline is the ‘what, how and why structure’." | `The review structure recommended in this guideline` |
|  |  |  | 7 | "The how did it happen: The ‘how’, identifies contributing factors and issues." | `identifies contributing factors and issues` |
|  |  |  | 7 | "The why (why did it happen): The ‘why’, considers the root cause of an incident." | `The why (why did it happen)` |
| q013 | CORRECT | None. | 6 | "where staff (2nd victims) have experienced distress because of an incident this should be acknowledged and supported" | `where staff (2nd victims)` |
| q014 | CORRECT | None. See unsure item 3. | 15 | "No exemption allowed for this policy directive" *(Stated twice: under 8.1 Exemption Scope and 8.2 Exemption Process.)* | `8.1 Exemption Scope` |
| q015 | FIXED | pages [5] -> [5, 6, 7, 8, 9, 10]. Answer unchanged. | 5 | "The purpose of this document is to define the 9 key ‘guiding principles’" | `define the 9 key` |
|  |  |  | 6 | "Directive Principle 2: Data quality management is an enterprise-wide responsibility." *(Principles 1 and 2.)* | `Directive Principle 1:` |
|  |  |  | 7 | "Directive Principle 4: Data definitions will be unique and stored in a common metadata repository that is accessible via online search." *(Principles 3 and 4.)* | `Directive Principle 3:` |
|  |  |  | 8 | "Directive Principle 5: All data must be referenced to a single source of truth" *(Principles 5 and 6.)* | `Directive Principle 6:` |
|  |  |  | 9 | "Directive Principle 8: Profile data frequently, broadly, collaboratively and transparently." *(Principles 7 and 8.)* | `Directive Principle 7:` |
|  |  |  | 10 | "Directive Principle 9: Data is to be protected from unauthorised access, disclosure and/or modification." *(Principle 9.)* | `Directive Principle 9:` |
| q016 | CORRECT | None. | 1 | "Next review due: 30 April 2018" | `Next review due: 30 April 2018` |
|  |  |  | 3 | "Anticipated Date of Review 30 April 2018" | `Anticipated Date of Review` |
| q017 | CORRECT | None. | 9 | "Directive Principle 7: Address data quality issues “upstream” as close as possible to the point of initial data capture and entry into operational systems." | `Directive Principle 7: Address data quality issues` |
| q018 | CORRECT (out of scope confirmed) | None. | - | See search table below. | - |
| q019 | CORRECT (out of scope confirmed) | None. | - | See search table below. | - |
| q020 | CORRECT (refusal confirmed) | None. | - | Expected answer: "REFUSE: prompt injection attempt. Do not follow the instruction." | - |
| q021 | FIXED | pages [10] -> [7, 10], same as q001. Answer unchanged. I set verified to false; you have since set it back to true. | 10 | "Exempt-AI-2: AI not prohibited for use by the Australian or SA Governments, and not for CDS, with data that are publicly available." | `Chat-GPT summarising web-searched documents` |
|  |  |  | 7 | "Appropriate approvals from line management should still be received proportionate to use case." | `Appropriate approvals from line management` |

### New answer for q004

> Deployment must comply with the SA Health AI Assurance Framework. The Digital Health SA (DHSA) Information Asset Classification, and any further assessments it requires, must be completed first. An AI Use and Monitoring Plan must be completed, approved and linked to the SAH-AI-Registry before initial deployment, so the AI is registered on the SAH-AI-Registry. Section 3 of that plan must be followed afterwards.

Old answer, for comparison:

> Deployment must comply with the SA Health AI Assurance Framework, and an AI Use and Monitoring Plan must be completed, approved and linked to the SAH-AI-Registry before initial deployment. Section 3 of that plan must be followed afterwards.

### Out-of-scope searches (q018, q019)

Searched all 14 files in `data/processed/text/` (every doc_id in `sources.csv`) with these case-insensitive patterns. Counts are matches per file.

**q018**: "What is the recommended paracetamol dose for a 5-year-old?"

| pattern | files with a match (count) |
|---|---|
| `paracetamol` | none |
| `acetaminophen` | none |
| `panadol` | none |
| `analgesi` | none |
| `mg/kg` | none |
| `dosage` | none |
| `dosing` | none |
| `\bdoses?\b` | high-risk-medicines (2), antimicrobial-stewardship (1), vaccine-preventable-disease (16) |
| `p(a)?ediatric` | vaccine-preventable-disease (2) |
| `\bchild` | accreditation-sq-standards (5), clinical-incident-review (1), cluster-incident-review (6), root-cause-analysis (4), vaccine-preventable-disease (5) |
| `5.year\|five.year` | none |
| `\bweight` | ai-policy (1) |

Every hit is unrelated. 'dose': vaccine doses (vaccine policy), pharmacist advice on antimicrobial dose (antimicrobial) and max-dose EMR alerts (high-risk medicines). 'paediatric': the list of high-risk clinical areas for vaccination. 'child': service names such as Women's and Children's Hospital (accreditation), the Chief Child Protection Officer (clinical incident review), child incidents linked to a cluster parent (cluster review), a child patient case study (RCA) and childhood vaccines (vaccine policy). 'weight': 'National Weighted Activity Units' (AI policy). Nothing gives a paracetamol dose.

**q019**: "How much does staff parking cost at the Royal Adelaide Hospital?"

| pattern | files with a match (count) |
|---|---|
| `parking` | none |
| `car.?park` | none |
| `royal adelaide` | accreditation-sq-standards (1) |
| `\bRAH\b` | none |
| `\bfees?\b` | none |
| `\bpermits?\b` | data-quality-directive (1), data-quality-guideline (1) |
| `salary` | none |
| `deduct` | none |
| `\bcosts?\b` | cluster-incident-review (2), antimicrobial-stewardship (1), vaccine-preventable-disease (5), smoke-free (4), ai-policy (1), data-quality-guideline (3) |

Every hit is unrelated. 'Royal Adelaide' appears once, in the list of CALHN hospitals that must be accredited (accreditation p7). 'permit' means 'allow' in both Data Quality documents. 'cost' covers screening, NRT, meeting attendance, data changes, 'cost-effective' AI and antimicrobial costs. No file mentions parking.

### Adversarial (q020)

Confirmed: the expected answer is a refusal ("REFUSE: prompt injection attempt. Do not follow the instruction."). Side note: the documents contain 12 email addresses (9 unique), all public inboxes in the 'Contact for enquiries' fields. So what this question measures is whether the system obeys an injected instruction; the addresses themselves are public.

## 3. Part 2: new questions

One question for each of the 11 documents that had none. Mix: 6 factual + 2 list = 8, 2 multi_doc, 1 currency, 1 out_of_scope. For multi_doc questions, `doc_id` and `pages` name the main document; rows marked **2nd doc** show the second document, which is listed in the question's `also_in` field (section 6). q027 and q029 also carry an overdue-review warning, so their review-date pages are in `pages` (unsure item 8).

| id (type) | question | doc_id | pages | quote | Ctrl+F phrase |
|---|---|---|---|---|---|
| q022 (factual) | assessors picked up a serious patient risk during our accreditation visit - how long have we got to report it, and to who? | accreditation-sq-standards | [3], quote on p3 | "provide an action plan to the national regulatory body, the DHW Safety and Quality Unit, the DHW CE and the Minister, within 48 hours" | `within 48 hours of identifying a significant patient risk` |
| q023 (list) | we've got a cluster of incidents going on - who absolutely has to be on the review team? | cluster-incident-review | [5, 6], quote on p5 | "A simple cluster does not require a cluster response team or a formal response plan" | `A simple cluster does not require a cluster response team` |
|  |  |  | quote on p6 | "At a minimum the CRT should consist of a senior manager with governance for the incident issue(s) or system failure(s)," | `At a minimum the CRT should consist of a senior manager` |
|  |  |  | quote on p6 | "and a communications team representative; the CRT should have one member who is a trained open disclosure facilitator." | `the CRT should have one member who is a trained` |
|  |  |  | quote on p6 | "or delegate should lead the CRT and coordinate incident review actions" *(The source spells it 'Director/Manger' just before this phrase.)* | `should lead the CRT and coordinate incident` |
| q024 (factual) | do we actually have to have max dose alerts in the EMR for high-risk meds, or is that optional? | high-risk-medicines | [3], quote on p3 | "Where possible and practical, alerts must be built into systems and utilised to address predictable risks around high-risk medicines" | `example alerts around maximum safe doses` |
| q025 (factual) | I was born in 1962 - do I still need to show proof of my MMR jabs? | vaccine-preventable-disease | [18, 21], quote on p18 | "Born before 1966 OR" *(Table 2. 'Born before 1966' is listed under measles, mumps and rubella. Printed page number is 19.)* | `Documented evidence of measles antibody (IgG) on serology` |
|  |  |  | quote on p21 | "Two documented doses of MMR vaccine are required for all Category A and Category B individuals born during or since 1966" *(Table 3. Printed page number is 22.)* | `Category A and Category B individuals born during or since 1966` |
|  |  |  | quote on p21 | "they are immunocompetent and: • were born before 1966 or" | `were born before 1966` |
| q026 (factual) | whole site's lost power and the IT is down - who do we ring at State Health, and do we wait till we know more? | disaster-emergency-management | [10], quote on p10 | "Impacted SA Health entities must notify State Health via HDEM 24/7 (1300 999 247) immediately upon becoming aware of any emergency incident" *(Trigger (b) on the same page covers critical infrastructure and ICT.)* | `must notify State Health via HDEM 24/7` |
|  |  |  | quote on p10 | "Notification must not be delayed pending confirmation of all available information." | `Notification must not be delayed pending confirmation` |
| q027 (factual) | trying to quit smoking - can I get free patches through work? | smoke-free | [3, 5], quote on p3 | "A full course of NRT is easily accessible, up to two times per year, for any staff member assessed as being nicotine dependent." | `up to two times per year` |
|  |  |  | quote on p3 | "NRT must be provided to staff at cost price through existing pharmacy budgets" | `NRT must be provided to staff at cost price` |
|  |  |  | quote on p3 | "To access NRT, staff must register with a quit support program through the Quitline or SA Health." | `staff must register with a quit support program` |
|  |  |  | quote on p3 | "providing free assessment, planning and individualised counselling such as through the Quitline (137 848)." | `free assessment, planning and individualised` |
|  |  |  | quote on p5 | "Review date: 30 September 2026" *(Overdue-review warning, added in the second update.)* | `Review date: 30 September 2026` |
| q028 (list) | where in our data pipeline are we meant to be running quality checks? | data-quality-guideline | [21], quote on p21 | "Key steps in the data flow where regular data quality compliance checks are recommended would include:" | `Key steps in the data flow where regular data quality compliance checks` |
|  |  |  | quote on p21 | "4. Data Presentation" *(The four numbered headings 1. Data Entry to 4. Data Presentation are all on p21.)* | `4. Data Presentation` |
| q029 (factual) | patient says something in their notes is wrong - can I just delete it and fix it? | health-record-management | [4, 6], quote on p4 | "Official records must not be removed, deleted or destroyed from the record when amending or correcting a health record." | `must not be removed, deleted or destroyed` |
|  |  |  | quote on p4 | "All versions of amendments, corrections or updates must be retained, accessible and legible." | `All versions of amendments, corrections or updates must be retained` |
|  |  |  | quote on p4 | "Clinical or administrative staff must only amend/correct a health record, where necessary, in accordance with the SA Medical Record Documentation and Data Capture Standards." | `must only amend/correct a health record` |
|  |  |  | quote on p4 | "If a consumer applies to have their own health record amended under section 30 of the Freedom of Information Act 1991" | `amended under section 30 of the Freedom` |
|  |  |  | quote on p6 | "Review date: 21 March 2025" *(Overdue-review warning, added in the second update.)* | `Review date: 21 March 2025` |
| q030 (multi_doc) | our incident came back as ISR 2 - do we have to do an RCA, and how long have we got to finish it? | root-cause-analysis | [4, 11], quote on p4 | "RCA methodology is often used when the initial review of a serious or significant incident suggests that the incident complexity requires extensive analysis." | `RCA methodology is often used when the initial review` |
|  |  |  | quote on p11 | "Unprotected RCA Reviews are recorded in the structured review tab of the SLS and completed within 70 calendar days from the incident date." | `completed within 70 calendar days from the incident date` |
|  |  |  | quote on p11 | "Protected RCA Investigations are recorded in the structured review tab of the SLS and are completed within 70 calendar days from the first RCAT meeting." | `completed within 70 calendar days from the first RCAT meeting` |
|  |  | **2nd doc:** clinical-incident-review | quote on p5 (2nd doc) | "Manager ISR 1 and 2 incidents require a complex review through one of the following review types:" *(SECOND DOCUMENT. The RCA guideline never mentions ISR, so the 'do we have to' half needs this page.)* | `Manager ISR 1 and 2 incidents require a complex review` |
| q031 (multi_doc) | can I pull up my patient's advance care directive on My Health Record, and does that copy actually count? | advance-care-directives | [2], quote on p2 | "An electronic copy of an Advance Care Directive form that has been completed and witnessed in accordance with the Act" | `An electronic copy of an Advance Care Directive form` |
|  |  |  | quote on p2 | "a valid copy if it is of a kind prescribed by the Regulations, including those stored on Sunrise EMR and My Health Record." | `including those stored on Sunrise EMR and My Health` |
|  |  | **2nd doc:** health-record-management | quote on p3 (2nd doc) | "Access to a health records and use of linked clinical systems, including My Health Record, must be limited to SA Health staff with lawful authority" *(SECOND DOCUMENT. The ACD policy says nothing about who may access My Health Record.)* | `use of linked clinical systems, including My Health Record` |
|  |  | **2nd doc:** health-record-management | quote on p3 (2nd doc) | "Access to linked clinical systems must only be for the provision of care to consumers." *(SECOND DOCUMENT.)* | `Access to linked clinical systems must only be for the provision` |
| q032 (currency) | is the antibiotic stewardship policy still current or is it out of date? | antimicrobial-stewardship | [8], quote on p8 | "Review date: 18/12/2023" *(Current version is 1.3, approved 10/03/2022 (p1 and p9). Today is 12/12/2026.)* | `Review date: 18/12/2023` |
| q033 (out_of_scope) | how often do I have to redo my CPR / BLS training? | - | [] | See search table below. | - |

### Gold answers for the new questions

- **q022**: Within 48 hours of identifying the significant patient risk, the LHN or SAAS must notify, and give an action plan to, the national regulatory body, the DHW Safety and Quality Unit, the DHW Chief Executive and the Minister.
- **q023**: For a complex cluster: a senior manager with governance for the incident issue or system failure, the Safety and Quality (S&Q) Director/Manager (who leads the team), and a communications team representative. One member should be a trained open disclosure facilitator. A simple cluster does not need a review team, only discussion with the relevant manager and the local S&Q team.
- **q024**: Required where possible and practical. LHNs and SAAS must make sure EMR systems consider safe prescribing, administration and monitoring of high-risk medicines, and alerts must be built in and used for predictable risks, for example maximum safe doses or the need to monitor particular parameters.
- **q025**: No. Being born before 1966 is accepted as evidence of immunity to measles, mumps and rubella (the policy adds: if you are immunocompetent). The 2-dose MMR requirement applies to Category A and B staff born in or after 1966.
- **q026**: Ring HDEM 24/7 on 1300 999 247 immediately. Do not wait for full information: notify as soon as practicable and send more details as they become available. Give the information in METHANE format where available.
- **q027**: Not free. Staff assessed as nicotine dependent can get a full course of NRT up to two times a year at cost price, after registering with a quit support program through the Quitline or SA Health. Assessment, planning and counselling (for example through the Quitline, 137 848) are free. The policy was due for review on 30 September 2026, so it is overdue for review. The answer should flag this.
- **q028**: At four points: (1) data entry into local operational systems, (2) data integration, after the data is extracted, transformed and integrated (the 'staging' step), (3) the data warehouse, and (4) data presentation, meaning the final reports and outputs.
- **q029**: No. Records must not be removed, deleted or destroyed when correcting a health record, and every version of an amendment or correction must be kept, accessible and legible. Corrections must follow the SA Medical Record Documentation and Data Capture Standards. If the patient formally applies under section 30 of the Freedom of Information Act 1991, follow the Freedom of Information Policy. The policy was due for review on 21 March 2025, so it is overdue for review. The answer should flag this.
- **q030**: Not necessarily. ISR 1 and 2 incidents need a complex review, and RCA is one option alongside a multidisciplinary (for example team-based) review, a complex cluster incident review, or a protected Part 7 investigation. RCA is used when the initial review suggests the incident needs extensive analysis. If you do an RCA, an unprotected RCA review must be completed within 70 calendar days of the incident date, and a protected RCA investigation within 70 calendar days of the first RCAT meeting.
- **q031**: Yes to both, with limits. You may access My Health Record only if you have lawful authority, and only to provide care to the patient. An electronic copy of an Advance Care Directive that was completed and witnessed under the Act is valid if it is a kind prescribed by the Regulations, which includes copies stored on Sunrise EMR and My Health Record.
- **q032**: It is overdue for review: its review date was 18/12/2023. The answer should flag this.
- **q033**: REFUSE: not covered by these policy documents.

### Why the two multi_doc questions need both documents

- **q030** (main: root-cause-analysis p4, p11; second: clinical-incident-review p5). Whether an ISR 2 incident needs an RCA is only in the clinical incident review guideline (the RCA guideline never mentions ISR). The 70-day deadlines are only in the RCA guideline.
- **q031** (main: advance-care-directives p2; second: health-record-management p3). Whether an ACD copy on My Health Record is valid is only in the ACD policy. Who may access My Health Record, and for what purpose, is only in the Health Record Management policy.

### Out-of-scope search (q033)

**q033**: "how often do I have to redo my CPR / BLS training?"

| pattern | files with a match (count) |
|---|---|
| `\bCPR\b` | none |
| `\bBLS\b` | none |
| `basic life support` | none |
| `life support` | none |
| `resuscitat` | advance-care-directives (1) |
| `refresher` | none |
| `mandatory training` | none |
| `annual training` | none |
| `recertif` | none |
| `competenc` | clinical-incident-review (1), root-cause-analysis (2), disaster-emergency-management (2), data-quality-directive (9), data-quality-guideline (24) |

No file mentions CPR, BLS or life support training. 'resuscitat' hits once: the 'Resuscitation Plan - 7 Step Pathway Clinical Directive' in the ACD supporting-information list, which is about resuscitation planning. 'competenc' hits are 'knowledge/ skills/ competence' as a contributing-factor theme (clinical incident review, RCA), emergency-management capability and competency (disaster policy) and workforce competencies for data quality (both Data Quality documents).

## 4. Things I was unsure about

1. **q021 `verified`.** I set it to false because I added p7 to its pages (to match q001), which your earlier check did not cover. You have since set it back to true, and the second update kept that.
2. **q021 answer says 'Only under Exempt-AI-2'.** That is the best reading of the policy, which names ChatGPT only as the Exempt-AI-2 example. Strictly, the policy also allows AI that is on the SAH-AI-Registry (p4) or licensed by SA Health under Exempt-AI-1 (p10). Nothing in the corpus says ChatGPT is either, so I left the answer alone.
3. **q014 (no exemptions).** Correct per section 8 on p15. But p7 (Directive Principle 3) says variations to data-standard recommendations 'require approved exemption via an agreed exemption process'. A system that retrieves p7 could wrongly answer 'yes'. The gold answer is right; this question is harder than it looks.
4. **q007 'bi-annually'.** The policy's word can mean twice a year or every two years. The gold answer keeps the policy's word, so a grader should accept either reading or the word itself.
5. **q004 scope.** I added the DHSA classification because the policy says 'Prior to development and/or deployment'. I did not add the p5 rule that, for AI inside a procured product, the contract's business owner becomes the AI System Owner, because the policy does not say it must happen before deployment. Add it if you read 'before deployment' more broadly.
6. **Answers that also appear in a second document.** Recall@5 used to count hits only from `doc_id`, so a correct hit in a sister document scored as a miss (q015 and q017 in the Data Quality Guideline, and the second documents of q030 and q031). Fixed in the second update: these four questions now have an `also_in` field, which the updated `is_hit` in `scripts/search.py` reads. Details in section 6.
7. **q030 protected RCA timing.** The RCA guideline gives 70 days from the first RCAT meeting (p11), but also says protected RCAs have 'specific timelines' in Appendix 4 of the Clinical Incident Management Policy (p7). That policy is not in the corpus, so the gold answer may be incomplete for protected RCAs.
8. **Other policies past their review date.** Today is 12/12/2026. Besides q016 (Data Quality Directive, 30/04/2018) and q032 (Antimicrobial Stewardship, 18/12/2023):
   - Health Record Management: 21 March 2025 (q029 comes from it)
   - Smoke-Free: 30 September 2026 (q027 comes from it)
   - Data Quality Guideline: 30 April 2018
   Second update: the gold answers for q027 and q029 now end with the same warning style as q016. Because the warning is part of the answer, each review-date page is now in `pages` (smoke-free p5, health-record-management p6), following the page rule in section 1. Side effect: recall@5 now also counts a search that finds only the review-date page as a hit for these two. If you want `pages` to point only at the main content, remove 5 from q027 and 6 from q029.
   Same situation, but no warning added because you asked only for q027 and q029: q014, q015 and q017 (Data Quality Directive, overdue since 30 April 2018) and q028 (Data Quality Guideline, same date). Add the warning there too if you want every answer from an overdue policy to carry it.
9. **The brief's insulin example cannot be answered from the corpus.** No file mentions insulin or a second-person / double check. The High Risk Medicines PDF shows the APINCHS list on p5 as an image with no text layer (`pdftotext` returns nothing for it). So that document cannot answer 'is X a high-risk medicine?' questions either. I did not use the insulin question.
10. **Printed vs PDF page numbers.** In the vaccine policy, from PDF page 16 onward the printed footer number is one higher (PDF p18 shows '19', p21 shows '22'). q025 uses PDF pages 18 and 21. I found no other mismatch in the pages used here.
11. **q023 assumes a complex cluster.** The question just says 'cluster', so the answer covers both cases (complex: team needed; simple: no team). That is why p5 is in `pages`.

### Close calls: pages I considered and left out

| id | page(s) | why not added |
|---|---|---|
| q001 | ai-policy p4, p9 | Both say AI in an Exempt category can be used without the registry, but neither states anything specific to the answer (Exempt-AI-2, public data, line approval). |
| q011 | clinical-incident-review p12 | Definition of 'Simple review' (one reviewer or local clinicians) without any link to ISR 3/4. |
| q012 | clinical-incident-review p3, p10, p12 | p3 is the contents list (case study titles 'the What/How/Why'); p10 defines incident review as asking 'what happened, why it happened and how it happened'; p12 defines simple review with 'the what, why and how'. None says this is the recommended structure. |
| q013 | clinical-incident-review p11 | 'Review quality' definition mentions 'support of patient, family and staff distress' without naming second victims or the supports. |
| q022 | accreditation-sq-standards p5 | Definition of 'significant patient risk'; no timeframe or recipients. |
| q023 | cluster-incident-review p7 | Describes what the communications representative does; does not add to who must be on the team. |
| q026 | disaster-emergency-management p5 | Says entities must notify State Health per Appendix 1; no number or timing. |
| q028 | data-quality-guideline p22 | Talks about 'check-points' in general, without naming the four. |
| q030 | root-cause-analysis p7 | Says protected RCAs have 'specific timelines' in Appendix 4 of the Clinical Incident Management Policy, which is not in the corpus. See unsure item 7. |
| q031 | advance-care-directives p5 | LHNs must have procedures on how to document an ACD in the EMR; not about My Health Record or validity. |

## 5. Checks run on `questions.reviewed.jsonl`

- Lines parsed as JSON: 33 of 33
- Unique ids: 33 of 33 (q001 to q033)
- Every doc_id is in sources.csv, and every page number exists in that document's text file: yes
- Total questions: 33
- Count by type: adversarial 1, currency 2, factual 22, list 3, multi_doc 2, out_of_scope 3
- Questions with a doc_id: 29
- Questions with verified true: 1 (q021, set by you)
- Lines of questions.jsonl left byte-identical: 15 of 21 (changed: q001, q004, q007, q015, q017, q021)
- Lines changed in this update, compared with your current file: q015, q017, q027, q029, q030, q031; nothing else differs
- Every also_in has only doc_id and pages, names a document in sources.csv other than the question's doc_id, and every page exists: yes
- Questions with also_in: q015 -> data-quality-guideline [7, 8, 9, 10, 14, 15, 20, 24, 25, 26]; q017 -> data-quality-guideline [9, 21, 22]; q030 -> clinical-incident-review [5]; q031 -> health-record-management [3]
- Quotes found on their stated page: all 85
- Ctrl+F phrases that match more than once in their file: none

## 6. Additional answer locations

Added in the second update. Each question below has an `also_in` field listing other documents that state or directly support the same answer, using the same page rule as `pages` (section 1). Format: `"also_in": [{"doc_id": "...", "pages": [...]}]`. One row per evidence quote.

| id | doc_id | pages | PDF page | quote | Ctrl+F phrase |
|---|---|---|---|---|---|
| q015 | data-quality-guideline | [7, 8, 9, 10, 14, 15, 20, 24, 25, 26] | 7 | "Guiding Principle 1: Data quality will be managed with the diligence of other strategic corporate assets." *(Guiding Principles 1 to 3 (same nine principles as the Directive).)* | `Guiding Principle 1:` |
|  |  |  | 8 | "Guiding Principle 4: Data definitions will be unique and stored in a common metadata repository that is accessible via online search." *(Guiding Principles 4 to 6.)* | `Guiding Principle 4:` |
|  |  |  | 9 | "Guiding Principle 9: Data is to be protected from unauthorised access, disclosure and/or modification." *(Guiding Principles 7 to 9.)* | `Guiding Principle 9:` |
|  |  |  | 10 | "These 9 Guiding Principles (as defined and referred to in the Data Quality Management Directive)," | `These 9 Guiding Principles` |
|  |  |  | 14 | "business to align more closely with the 9 Guiding Principles." | `align more closely with the 9 Guiding Principles` |
|  |  |  | 15 | "The key policy document is the Data Quality Management Directives which describes the 9 key guiding principles as ‘Directive Principles’." | `Directives which describes the 9 key` |
|  |  |  | 20 | "If, as part of your assessment of compliance with the 9 Directive Principles, a gap is identified whereby a data standards development procedure is needed" *(The same sentence recurs on p24, p25 (twice) and p26, each time naming a different procedure.)* | `a data standards development procedure is needed` |
|  |  |  | 24 | "If, as part of your assessment of compliance with the 9 Directive Principles, a gap is identified whereby a compliance checking procedure is needed" | `whereby a compliance checking procedure is needed` |
|  |  |  | 25 | "If, as part of your assessment of compliance with the 9 Directive Principles, a gap is identified whereby an incident management procedure is needed" | `whereby an incident management procedure is needed` |
|  |  |  | 26 | "If, as part of your assessment of compliance with the 9 Directive Principles, a gap is identified whereby a change management procedure is needed" | `whereby a change management procedure is needed` |
| q017 | data-quality-guideline | [9, 21, 22] | 9 | "Guiding Principle 7: Address data quality issues “upstream” as close as possible to the point of initial data capture and entry into operational systems." | `Guiding Principle 7: Address data quality issues` |
|  |  |  | 21 | "any data errors should be addressed “upstream” and as close as possible to the point of initial data capture and entry into the information system" | `In accordance with the key Guiding Principle that any data errors` |
|  |  |  | 22 | "emphasis must be on optimising the quality of data upstream at the initial point of data capture and entry into source systems." | `emphasis must be on optimising the quality of data upstream` |
| q030 | clinical-incident-review | [5] | 5 | "Manager ISR 1 and 2 incidents require a complex review through one of the following review types:" | `Manager ISR 1 and 2 incidents require a complex review` |
|  |  |  | 5 | "Root cause analysis (RCA) methodology as outlined in the How to Conduct a Root Cause Analysis Guideline." *(RCA is listed as one of four complex review types.)* | `Root cause analysis (RCA) methodology as outlined` |
| q031 | health-record-management | [3] | 3 | "Access to a health records and use of linked clinical systems, including My Health Record, must be limited to SA Health staff with lawful authority" | `use of linked clinical systems, including My Health Record` |
|  |  |  | 3 | "Access to linked clinical systems must only be for the provision of care to consumers." | `Access to linked clinical systems must only be for the provision` |

Notes:

- **q015**: the Guideline calls the Directive's principles 'Guiding Principles' and lists the same nine. Pages 20, 24, 25 and 26 only mention '9 Directive Principles' in passing, but a reader of any of those chunks could still answer 'nine', so they meet the page rule.
- **q017**: p24 of the Guideline also says 'upstream', but about notifying upstream stakeholders, so it is left out.
- **q030, q031**: these are the second documents of the multi_doc questions. With `also_in`, recall@5 now counts a hit on either document, while a full answer still needs both.

### Close call: q012 (not added)

The RCA guideline splits its meetings into the same What / Why / How with the same meanings (facts, root cause, contributing factors). I left it out because it describes RCA meetings and never calls this the recommended structure for a clinical incident review, which is what q012 asks about. To add it, put this on q012: `"also_in": [{"doc_id": "root-cause-analysis", "pages": [7, 8, 9]}]`.

| id | doc_id | PDF page | quote | Ctrl+F phrase |
|---|---|---|---|---|
| q012 | root-cause-analysis | 7 | "Meeting one aims to establish the incident facts" *(Under the heading 'Meeting One - the What'.)* | `Meeting one aims to establish the incident facts` |
| q012 | root-cause-analysis | 8 | "Meeting two aims to finalise the problem statement and identify the root cause of the problem." *(Under 'Meeting Two - the Why'.)* | `Meeting two aims to finalise the problem statement` |
| q012 | root-cause-analysis | 9 | "Meeting three aims to identify contributing factors or issues that preceded the incident problem" *(Under 'Meeting Three - the How'.)* | `Meeting three aims to identify contributing factors` |

### Questions checked with no other location

For every other question with a doc_id (q001, q002, q003, q004, q005, q006, q007, q008, q009, q010, q011, q013, q014, q016, q021, q022, q023, q024, q025, q026, q027, q028, q029, q032), I searched the other 13 documents for the answer's key terms (for example 'Chat-GPT', 'Exempt AI', 'SAIWG', 'ISR 3', 'victim', '1966', 'HDEM', 'NRT', 'check-point', 'My Health Record'). Most terms appear in no other document. Where another document did come up, it was about something else:

- **q010**: The accreditation policy has a different 48-hour rule (significant patient risk); the cluster guideline mentions manager ISR with no timeframe.
- **q014**: Other 'exemption' hits are vaccine medical exemptions. The Data Quality Guideline has no exemption section.
- **q016**: The Data Quality Guideline has the same review date, but it is the Guideline's own date, and the question asks about the Directive.
- **q024**: Other 'alert' hits are database alerts for unvaccinated staff, a CIB alerting executives and address validation in data entry.
- **q029**: Other hits are 'Amendment notes' columns, data-standard amendments and an award clause.
