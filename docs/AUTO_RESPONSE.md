# Automatic email response: the design

> **Status (2026-12-31): agreed by the owner (PT-C.0, DEC-120).** Nothing here is built; building starts after the client has answered. The app sends no
> email today. Lines marked **Client** wait for the client's answer.

Part 1 is what it does, in plain words. Part 2 is how it is built and kept safe.

## Part 1: What it does

### 1. Two phases

| | Phase 1: the pilot | Phase 2: automatic response |
|---|---|---|
| Emails to vendors | The app writes drafts. A person sends one by pressing **Send** in the app, or not at all | The app sends the kinds that are switched on. Every other kind stays a draft |
| Emails to a colleague at the client, when the app is unsure | Sent by the app | The same |
| Feedback on drafts, to us | Sent when the client presses **Send feedback** | The same, for kinds that are still drafts |
| Why | We learn from real emails what to say, and when to say nothing | It saves the work, in words the client has already approved |
| Starts when | The client and its administrator agree to the send permission | A kind of email has passed the test in section 4, and the client says yes to that kind |

### 2. The emails

| Kind | To | When | Words today |
|---|---|---|---|
| Please confirm the PO | Vendor | No confirmation 2 business days after the PO was sent | Written |
| When will it arrive? | Vendor | The promised date has passed | Written |
| The date moved | Vendor | A new confirmation gives a later date | Written |
| The quantity differs | Vendor | The vendor confirmed another quantity than we ordered | Written |
| The invoice differs | Vendor | The price or the quantity is above the PO | Written, but shown only by the Assistant |
| Thank you | Vendor | A confirmation or shipment notice was accepted with nothing to question | New |
| A PO has arrived | **Client:** the vendor, or the buyer | At least 5 minutes after the PO arrives | New. **Client:** what it says |
| We need a person | A colleague at the client | The app is unsure (section 5) | New |
| Feedback on a draft | Us, one fixed address | The client marks a draft | New |

**Client:** which of these they want. Only those are built. Other kinds can be added the same way later.

The words are fixed texts, filled in from the app's own records. No AI writes them, so an email cannot contain an invented
date or price. Letting Claude write free answers to any email is possible later, as a kind of its own that starts as drafts
and passes the same test.

Lines of the same PO with the same question go in **one** email, not one email for each line.

### 3. The Drafts page (phase 1)

Every email the app would have sent is listed, with the reason for it and the PO. The person can:

- change the words and press **Send**;
- mark it **Good**, **Wrong** or **Not needed**, with a short comment, and press **Send feedback**.

The app keeps the draft, the changes, the answer, who gave it and when. The feedback email to us holds the PO number, the
kind, the answer and the comment, and not the draft. The comment is free text, so the page reminds people that it leaves the company.

### 4. When a kind is switched on

- **20 drafts of that kind in a row are marked Good, and were not changed.** "Wrong", "Not needed" or a changed draft starts the
  count again. So does a change to the fixed text.
- The client then says yes, and an admin switches on that one kind.
- **What 20 in a row proves:** with a true error rate of 1 in 7, a run of 20 good ones still happens about 1 time in 20. It is a fair start
  for reminders, and not proof that nothing will go wrong. So the checking continues: each sent email can still be marked Wrong,
  and **one Wrong puts that kind back to drafts** until someone has looked.
- An email with money in it (the invoice differs) should be switched on last.

### 5. When the app is unsure

It sends the vendor nothing. It emails a colleague at the client and raises a flag in the app.

- **Unsure means:** the vendor has no email address on file; two reminders had no answer; or a vendor's email about a known PO could not be
  matched. **Client:** which others. The list grows from real examples only.
- **The email holds** the PO, the vendor, what the vendor wrote, what the app's records say, why the app is unsure, and "please follow
  up, and clear the flag the next time you sign in".
- **The flag stays** until a person presses **Clear** and writes what was done. Nothing clears it by email. If it is still there after
  2 business days, the app reminds the colleague once.
- **Client:** who gets these emails, and who covers when that person is away.

### 6. Waiting before it answers

After an email arrives, the app waits **at least 5 minutes**. If another email about the same PO arrives in that time, the wait
starts again, up to 30 minutes in all. Just before sending, the app checks that the reason still holds; if the vendor has answered
meanwhile, nothing is sent.

Reminders do not follow an email, so they go out in office hours on working days. **Client:** the hours.

### 7. Switching it off

- **One switch stops all sending** at once, for every admin to use. It is off when the app is installed.
- Each kind, and each vendor, can be switched off too.
- **Limits:** one email for each PO and kind in 5 business days; at most two reminders, then a person; at most 20 emails to vendors a day. At
  a limit the app stops, keeps drafts and says so on Home.
- **A sent email cannot be taken back.** If one was wrong, a person sends a correction from the same page, and that kind goes back to drafts.

### 8. What the client has to approve

One new permission: to send **from the purchasing mailbox only**. The administrator adds it with one command; the sign-in and the
certificate stay as they are. Microsoft limits which mailbox the app sends from. **It does not limit whom it sends to; the app
does that** (section 10).

Get the yes at the next visit. Run the command when the build that sends is installed, not before: a permission that nothing
uses only helps someone who steals the key.

### 9. Questions still open

| For | Question |
|---|---|
| Client | Which kinds (section 2); what happens when a PO arrives, and to whom; who gets the "we need a person" emails; office hours; how the emails are signed |
| Client | May the feedback come to our address; the send permission; are 5 minutes enough |

## Part 2: How it is built and kept safe

### 10. Rules the code enforces

1. **Recipients come from records, never from an email.** A vendor email goes only to the contact on the vendor's record. A colleague's
   address is set by an admin and must be at the company's own domain. Our feedback address is set at installation and cannot be changed in
   the app. Nobody types a recipient. No Cc, no Bcc, no attachments.
2. **Microsoft's "reply" call is not used.** It answers whatever Reply-To address the incoming email gives, so a forged email could choose the
   recipient. The app sends a new email to the address on record.
3. **The reason is a rule in code** (an alert), never the model's opinion and never words in an email (DEC-09, DEC-70 (2)).
4. **A vendor's words appear only in the email to a colleague:** as plain text, marked as the vendor's, at most 1,500 characters, with links
   written so that they cannot be pressed.
5. **No answer to machines:** nothing is sent because of an automatic reply, a bounce, a mailing list or the app's own email.
6. **A learned address waits.** The app saves new vendors by itself (DEC-115). In phase 2, the first email to an address nobody has confirmed
   stays a draft; a person's Send confirms the address.

### 11. Parts

- **`src/po_dashboard/outbound/`**, new. `outbox.py` decides and records; `graph_send.py` is the only file that can send, and makes one kind
  of request: `POST /users/{the mailbox}/sendMail` to Microsoft's fixed host. `mail/` stays read-only. DEC-07's test then allows
  that one file and nothing else.
- **`outbound_message`**, one row for each email: kind, PO and lines, vendor, recipient, subject, body, the facts it rests on, the version of the
  fixed text, state, not-before time, who pressed Send (empty when the app did), times, and a random reference. Unique on PO, kind and
  the fact it rests on, so the same reason never makes two.
- **`draft_review`**: the message, Good, Wrong or Not needed, the comment, whether the words were changed, who and when.
- **`person_flag`**: what the app was unsure about, the PO, who was told, and who cleared it with which note.
- **Settings:** the main switch; draft, automatic or off for each kind; off for a vendor; the limits; the colleagues' addresses. Every change is audited.

### 12. States, and never sending twice

`draft → queued → sending → sent`, or `cancelled`, `failed`, `unknown`.

- `sending` is saved **before** the request. Microsoft answers only "accepted" (202), with no id and no proof of delivery.
- If the app stops or the line drops in between, the email becomes `unknown` and is **never sent again by itself**. The app reads Sent Items already: when
  its reference turns up there, the state becomes `sent`. After an hour without it, a person decides.
- A clear refusal (403, 400) is `failed` and shows on Home. "Too many requests" (429) waits as Microsoft asks.
- An email still queued after the PC was off for a day goes back to draft.

### 13. The app's own emails come back

Sent Items are read, so the app will see every email it sends, and these name PO numbers. Each carries a header with its random
reference. A message in Sent Items with a reference the app knows is linked to its row and is not read as a document: no model call, no PO, no alert.
A colleague's answer to a "we need a person" email is shown with the flag and changes nothing.

### 14. The permission

```
New-ManagementRoleAssignment -App "PO Dashboard" -Role "Application Mail.Send" -CustomResourceScope "PO Dashboard mailbox"
```

Then `Test-ServicePrincipalAuthorization`, as for reading: allowed for the purchasing mailbox, not for another. `Mail.Send` must **not** be granted in
Microsoft Entra as well: that grant covers every mailbox and is added to this one.

### 15. Order of work

- [ ] **Build 4,** about a week after v0.1.3 is installed: saved drafts and the Drafts page; the three answers; the sending file; feedback to us; the email to a
  colleague and its flag; Send by a person. Each kind of sending has its own switch, off when installed.
- [ ] **Security review** of the sending code, before build 4 is released.
- [ ] **Phase 1 runs.** The counts of each kind are shown on Health, and serve the return on investment too.
- [ ] **Build 5:** automatic sending for the first kind that passed, with the waiting time, the limits and the return to drafts. Then one kind at a time.

**Must be proved by tests:** nothing leaves while the switch is off; no address from an email is ever a recipient; no second send after a
crash at each step; the app's own email makes no document; an answer that arrives during the wait cancels the email; one Wrong puts the kind
back to drafts; only the one file can send.

### 16. To check while building

- That the reference header survives in Sent Items as the app reads them.
- Whether vendors see the email in the same conversation as theirs. It is sent as a new email, so perhaps not.
- How the limit to one mailbox shows up when the app itself tests it, without sending from another mailbox.

### Sources

Microsoft Learn, read 2026-12-31: [Role Based Access Control for Applications](https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac),
[user: sendMail](https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0),
[message: reply](https://learn.microsoft.com/en-us/graph/api/message-reply?view=graph-rest-1.0).
