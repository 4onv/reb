# Evidence file: Örnek Dolap Sanayi

- **Organization:** Örnek Dolap Sanayi
- **Mode:** engaged
- **Authorization basis:** written consent of the supplier, 2026-10-01 (invented)
- **Profile:** dd-evidence
- **Generated:** 2026-12-29

> This file states what the recorded evidence shows, with a grade for each finding. It is not an audit, a valuation, legal advice or a warranty. Anything not covered below is unknown, not absent.

## How to read grades

- **A**: record checked with its issuer, captured live, or independent third party
- **B**: governing document, public record, or third party
- **C**: record handed over by the organization itself
- **D**: single testimony or public signal
- **E**: analyst inference

## Coverage by layer

| Layer | Claims | Best grade | Open unknowns |
|---|---|---|---|
| strategy | 0 | — (no evidence) | 0 |
| revenue | 2 | C | 1 |
| customer | 0 | — (no evidence) | 1 |
| operations | 2 | C | 1 |
| equipment | 0 | — (no evidence) | 1 |
| systems | 0 | — (no evidence) | 0 |
| people | 0 | — (no evidence) | 0 |
| supply | 0 | — (no evidence) | 0 |
| finance | 0 | — (no evidence) | 0 |
| regulation | 0 | — (no evidence) | 1 |
| culture | 0 | — (no evidence) | 0 |

## Profile checklist

| Item | Required | Best grade | State |
|---|---|---|---|
| Who legally owns and controls the company (shareholders, directors, signatories)? | A | — | not covered |
| Does the company have overdue tax debt? | A | — | not covered |
| Social-security debt and the registered headcount? | A | — | not covered |
| Liens, seizures and pending litigation against the company or its key assets? | A | — | not covered |
| Who owns the premises and on what terms are they used? | B | — | not covered |
| How concentrated is revenue across customers over the last 12 months? | A | C | contradicted |
| Do the largest customers confirm the relationship and recent invoices? | A | — | not covered |
| Do bank movements match invoiced revenue? | A | — | not covered |
| Do the claimed machines exist, belong to the company and are they unencumbered? | A | — | not covered |
| What does an unannounced visit show versus the planned visit? | A | — | not covered |
| How dependent is the business on the founder or a few individuals? | C | — | not covered |
| Is claimed capacity consistent with electricity use and machine hours? | B | — | not covered |
| Staff tenure and turnover? | B | — | not covered |
| How dependent is the business on single suppliers? | B | — | not covered |

## Findings

### revenue

- **[C]** One customer makes up 82% of the invoices handed over (5 invoices). — single source (or sources under one control) · `ev_b63f350bce12`
- **[D]** The supplier says its largest customer is at most 25% of sales. — single source (or sources under one control) · `ev_9abe28e9e5ee`

### operations

- **[C]** The median delivery time in the order list is 24 days (8 orders). — single source (or sources under one control) · `ev_f082724a26d6`
- **[D]** The supplier promises delivery within 15 days at most. — single source (or sources under one control) · `ev_90972fbdb4c9`

## Contradictions (stated vs enacted)

- Why does the stated delivery_days (15 days) differ from the enacted delivery_days (24 days)? (`unk_dcd789767548`) · next probe: Extend the record period and re-measure.
- Why does the stated largest_customer_percent (25 %) differ from the enacted largest_customer_percent (82 %)? (`unk_411ab7297664`) · next probe: Extend the record period and re-measure.

## Open unknowns

- Who owns the company, and who may sign the contract? (`unk_4a71d7a1089f`, open) · needs: public_record · next probe: Ask for the MERSIS number and read the trade registry and its gazette.
- Can the machines and shifts make 200 cabinets a month, as the supplier says? (`unk_b924943dff96`, open) · needs: system_record · next probe: Ask for six months of electricity bills, and count the running machines on a visit.
- Does the largest customer confirm the relationship and the invoices? (`unk_a97ed73c9f12`, open) · next probe: Find the contact through the registry, not through the supplier.

## Sources ingested

- `src_635cd96168df` supplier-statement.txt — document · custody: subject_held · 3 fact(s) recorded
- `src_69c8ecbf3858` orders.csv — event_log · custody: subject_held · 3 fact(s) recorded
- `src_a358f0aaf173` invoice-01.xml — einvoice · custody: subject_held · 2 fact(s) recorded
- `src_18e89b40c2ab` invoice-02.xml — einvoice · custody: subject_held · 1 fact(s) recorded
- `src_1907503a4caa` invoice-03.xml — einvoice · custody: subject_held · 1 fact(s) recorded
- `src_708bc7310555` invoice-04.xml — einvoice · custody: subject_held · 1 fact(s) recorded
- `src_186156206c29` invoice-05.xml — einvoice · custody: subject_held · 1 fact(s) recorded

## Evidence annex

- `ev_90972fbdb4c9` **[D]** The supplier says orders are delivered within 15 days at most. · «Siparişler en geç 15 gün içinde teslim edilir.» — Source: supplier-statement.txt (custody: subject_held), testimony · location: line 4
- `ev_9abe28e9e5ee` **[D]** The supplier says no customer exceeds 25% of sales. · «Hiçbir müşterinin cirodaki payı yüzde 25'i geçmez.» — Source: supplier-statement.txt (custody: subject_held), testimony · location: line 5
- `ev_b63f350bce12` **[C]** 5 sales invoices, 3 counterparties, total 1464000.0 TRY; largest counterparty share 0.82; HHI 6883. — Source: invoice-01.xml (custody: subject_held), system_record · limitations: Covers only the invoices ingested; missing months or off-book sales are not represented.; Counterparties are identified by tax id. Check related parties separately.
- `ev_f082724a26d6` **[C]** Process discovered from 8 cases / 24 events: median cycle time 576.0h (p90 744.0h); most common path order received → production finished → delivered (8 cases); 0 cases with rework. — Source: orders.csv (custody: subject_held), system_record · limitations: Only activities recorded in this export appear; off-system work is invisible.
