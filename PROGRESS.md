# Tally Sync · Daily progress

**29 December 2026 · IST · Phase 0 — Tally compatibility**

**Next result to prove** — Compare a second period against an independent native report, including amounts. Keep automatic 7.2 sync and deletion reconciliation off until date coverage is proven.

## Today · 29 December

Suggested work blocks. Adjust to the time available. Record actual results in the journal before replacing this list.

| Order | Estimate | Task | Evidence of completion |
| --- | --- | --- | --- |
| 1 | 15 min | Open Demo Traders in Prime EDU alone. Check the listener inside Windows. | Record whether localhost port 9000 responds and which app owns it. |
| 2 | 45 min | Build a read-only company discovery probe using the XML requests in [agent.py](agent/agent.py). Keep pairing and uploads off. | Offline tests distinguish success, empty results, malformed XML, application errors and timeouts. |
| 3 | 30 min | Run the probe inside Windows and compare with the open company list. | Record the count, elapsed time and match or mismatch. Keep names and XML private. |

- [x] Confirm the Windows listener for Tally 7.2. Prime EDU is still pending.
- [x] Test the local read-only discovery probe offline.
- [ ] Verify the live Prime response.

**If VM access is unavailable**, start with task 2. A successful offline test leaves task 3 open.

## Next sessions

- [ ] **Tally 7.2** — Identify the configuration setting used to select the company and period. Verify the open company count in Tally. Classic discovery worked on the tested 7.2 installation.
- [ ] **Coverage** — Compare voucher counts and totals against the Day Book for one known period. Benchmark longer history only after the small comparison passes.
- [ ] **Correctness** — Turn the ₹1,000 duplicate-line reproduction into a regression test. Check both XML forms, both together and legitimate repeated entries.
- [ ] **Reconciliation** — Prove an incomplete export cannot mark valid records deleted before enabling live sync tests.

## Progress so far

| Area | Evidence | Still open |
| --- | --- | --- |
| Windows agent | [Agent](agent/agent.py) and [installer](agent/installer.iss) source at 0.2.4. Pairing changes and tests committed in `9f6b173`. | Build and verify the installed version on Windows. |
| Pairing | Two [agent tests](agent/test_agent_pairing.py) passed in the earlier run. | Three [server tests](server/test_pairing.py) skipped without a disposable database. |
| Sync and dashboard | [FastAPI ingestion](server/main.py), [PostgreSQL schema](server/schema.sql) and [company selection](frontend/src/app/dashboard/page.tsx) implemented. | Verify end-to-end totals, permissions and recovery. |
| Chat | [Question pipeline](chat/app/pipeline.py), [SQL validator](chat/app/validator.py) and [Meta adapter](chat/app/whatsapp.py) present. | Verify live delivery and merchant isolation before pilot use. |

## Daily journal

### 2026-12-18 · Baseline

- Reproduced a parser defect with synthetic data. A ₹1,000 sale became ₹2,000 when both ledger representations appeared. The fix remains open.
- Established the phased plan, starting with Tally extraction and verification.

### 2026-12-20 · MVP scope

- Selected same-PC Tally integration, merchant-only English answers and a read-only MVP. Planned a 15-minute sync interval and a 100,000-voucher benchmark. Neither target has been verified.
- Left history depth open pending export measurements.

### 2026-12-29 · Compatibility planning

- Prime EDU and Tally 7.2 are reported available in the Windows VM. No live XML result has been verified for either installation in this session.
- Chose separate compatibility tests. Prime results cannot establish native 7.2 support.
- Created this tracker. Next action is to check the listener inside Windows or start the offline probe tests.

### 2026-12-29 · Live Tally 7.2 discovery

- Verified the 7.2 listener from the VM container. HTTP 200 accompanied both a collection error and a successful classic List of Companies export. The classic response yielded one distinct nonblank name in 8 ms.
- Added local offline tests for response classification, redaction, timeout handling and parity with the agent’s requests. No pairing or upload.
- Next check one known period with the merchant’s selected company. Ledger, voucher and date filtering behavior is still unknown.

### 2026-12-29 · Tally 7.2 accounting checks

- [x] Confirm one open company against the Windows screen. Verify ledger, group and voucher type counts against Statistics.
- [x] Compare a month of daily exports with one archive snapshot using the local audit utility. Exported identifiers, revisions and dates matched observed file markers. The sampled vouchers balanced and all ledger lines resolved.
- [ ] Verify amounts against a separate report. Test missing or cancelled entries, historical coverage and behavior on another version.
- Range filters returned out-of-period rows. Daily selection changed Tally’s reporting date, which the audit restored. Do not use this experiment for background sync.

### 2026-12-29 · Template service preparation

- Captured seven Prime and four ERP 9 XML requests from the agent. Offline comparison covers all 11 request shapes. The installed agent remains unchanged.
- [ ] Profile ledger fields separately on Prime and ERP 9, then compare coverage with the 7.2 findings before publishing definitions.

### 2026-12-29 · Independent connector registry

- Initialized the separate `connector-registry` Git repository. The reference XML now lives under its `catalogue/connectors/tally/` directory.
- Verified all 11 templates with the registry test and the local agent comparison test. The registry API and releases are pending.

## Daily planning with GPT Dots

Use this prompt with the latest copy of this file.

> Read PROGRESS.md. Identify the current milestone, last verified result and blockers. Plan up to three tasks for today in Asia/Kolkata time, using my available hours. Give each task a time estimate and a concrete completion check. Carry forward unfinished work only if still relevant. Include one task I can do without the VM. At day’s end, summarize verified results, blockers and the next action. Leave unverified tasks open.

### Journal template

Copy this into the journal for each working day. Keep past entries intact and omit secrets, merchant details and raw logs.

```markdown
### YYYY-MM-DD · Focus

- Completed —
- Evidence or test result —
- Blocked or carried forward —
- Next action —
```
