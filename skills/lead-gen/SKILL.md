---
name: lead-gen
description: Daily B2B lead generation for Krishipurna Organic makhana exports — find importers, distributors, private-label buyers, and investors; score and append to the CRM. Runs every morning.
---

# Lead Generation

Purpose: grow the CRM with qualified B2B leads for Indian makhana (fox nuts) export.

## Steps
1. Identify target segments:
   - Private-label snack brands / health-food distributors in USA, UK, UAE,
     Canada, Australia, Germany, Singapore, Japan.
   - Bulk importers / wholesalers of nuts, seeds, superfoods.
   - Food/agri investors (VCs, angel, accelerator) interested in Indian superfoods.
2. For each candidate, gather: company, country, type, contact email, LinkedIn,
   website, and a one-line rationale.
3. Score each lead 0–100:
   - Direct makhana/foxnut/superfood buyer = 90–100 (HOT)
   - Adjacent nut/seed distributor = 70–89
   - Investor in agri-food = 80–95
   - Weak/unverified = <70
4. Append NEW leads to the CRM only if the email is not already present:
   `python3 /root/crm/merge_crm.py` after adding, OR append via the CRM JSON
   directly (preserve the existing schema: Lead_ID, Lead_Type, Company_Name,
   Contact_Name, Country, Email, Lead_Source, Lead_Score, Status, Notes,
   Created_Date, Updated_Date).
5. Report: how many new leads found, top 3 by score, any that were skipped as
   duplicates.

## Notes
- Lead_Source should be specific, e.g. "Web Research", "Investor Discovery".
- Status for new leads: "New".
- Never fabricate emails. If unknown, leave Email empty and note it.
- Respect rate limits; this is a local agent, not a scraper farm.
