---
name: crm-merge
description: Union the Krishipurna website-form leads and the Makhanabazar Node.js leads into one deduplicated unified CRM, then mirror to the web store copy. Runs frequently (every 15 min).
---

# CRM Merge

Purpose: keep `/root/crm/unified_crm.json` as the single source of truth,
combining leads from two sources without duplicates.

## Steps
1. Run the merge:
   `python3 /root/crm/merge_crm.py`
   (It unions Krishipurna web-form leads and Makhanabazar Node leads,
    dedupes by email/Lead_ID, and writes unified_crm.json + a web copy.)
2. Verify the result:
   - `python3 -c "import json;d=json.load(open('/root/crm/unified_crm.json'));print('total',len(d['leads']))"`
   - Confirm `metadata.total_leads` matches `len(leads)`.
3. If the script reports errors (e.g. a source file missing), report the error
   and do NOT overwrite with partial data.

## Notes
- Source A: Krishipurna web forms  -> /root/crm/unified_crm.json (Krishipurna web=263)
- Source B: Makhanabazar Node.js   -> /var/www/mysite/data/leads.json (node=8)
- Dedup key priority: email (lowercased) > Lead_ID.
- The web copy lives under /var/www/krishipurnaorganic.com/assets/forms/data/.
- Do not invent leads. Only merge what exists in the sources.
