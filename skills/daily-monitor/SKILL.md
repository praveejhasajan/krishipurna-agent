---
name: daily-monitor
description: Check export@makhanabazar.com and info@makhanabazar.com mailboxes for genuine customer/investor replies, filter out bounces/auto-replies/test mail, and report real responses. Runs daily.
---

# Daily Monitor

Purpose: surface genuine human replies to outbound outreach so Kanishka can act fast.

## Steps
1. Run the monitor script:
   `python3 /root/daily_monitor.py`
   (It connects to the two mailboxes over IMAP on localhost, scans today's mail,
    and writes a JSON report.)
2. Read the script's output / report file. Identify only GENUINE replies:
   - Exclude: bounces, "mailer-daemon", auto-replies, out-of-office, "test",
     deferred/delivery-failure, noreply addresses.
3. For each genuine reply, extract: sender, company, country (if stated),
   intent (buyer / investor / partnership / complaint), and a one-line summary.
4. Report concisely:
   - Count of genuine replies.
   - Per-reply: who, what they want, recommended next action.
   - If none: say "No genuine replies today."

## Notes
- Mailboxes: export@makhanabazar.com (outbound outreach), info@makhanabazar.com (general).
- Do NOT send any email. This skill only reads and reports.
- Keep the report short — it may be delivered to WhatsApp/email later by another process.
