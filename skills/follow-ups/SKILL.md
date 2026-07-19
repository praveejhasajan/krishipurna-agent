---
name: follow-ups
description: Send scheduled follow-up emails to leads in the CRM who are due, via the Mailgun relay, and log results. Runs daily.
---

# Follow-Up Campaign

Purpose: nudge leads who haven't converted, on a sensible cadence, without spamming.

## Steps
1. Run the campaign script to see what's due:
   `cd /root/crm && python3 -u follow_up_campaign.py`
   (It computes leads due for follow-up_2 / follow_up_3 stages, sends via Mailgun,
    and logs to /root/crm/followup_logs/.)
2. Confirm the script's summary: sent count, error count.
3. If errors > 0, inspect the log and report which leads failed and why
   (e.g. invalid email, Mailgun reject). Do NOT retry indefinitely.
4. Respect unsubscribes: never email an address present in the unsubscribe list.

## Notes
- ALL outbound email MUST go through the Mailgun relay configured in the script.
  Do NOT use a raw SMTP send or a different provider.
- Cadence is defined in the script (followup_1/2/3 stages). Don't change it here.
- This skill sends real email. Only run during the scheduled window.
