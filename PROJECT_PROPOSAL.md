# Anonymous LGBTQ Pen-Pal MVP — Build Proposal

## 1) Product Summary
A privacy-first, topic-based pen-pal matching platform where participants:
1. Sign up with alias + secure contact details.
2. Choose one or more discussion topics.
3. Get matched with someone on a shared topic.
4. Submit letters to your organization (blind relay model).

No direct user-to-user messaging or address sharing is exposed in the product.

---

## 2) Recommended MVP Stack (3–4 week timeline)

### Primary recommendation: **Next.js + Supabase + Resend**
- **Frontend:** Next.js (App Router) + Tailwind CSS
- **Backend:** Next.js Route Handlers + server actions
- **Database/Auth:** Supabase Postgres + Row-Level Security + encrypted fields
- **Storage:** Supabase Storage (for scanned handwritten uploads)
- **Email:** Resend (or Postmark) for transactional notifications
- **Hosting:** Vercel

### Why this stack
- Easy to maintain and hand off.
- Fast iteration with modern developer ergonomics.
- Reliable managed Postgres and object storage.
- Fine-grained data protections (RLS + server-only operations).

---

## 3) Core Pages & User Flows

## A. Homepage (Landing)
- Hero section with trust-forward copy.
- “How it works” 3-step visual flow.
- Safety/privacy callouts.
- Primary CTA: **Join the Program**.

## B. Sign-Up Form
Collect:
- Display alias
- Email
- Mailing address (never publicly visible)
- Age confirmation (18+)
- Preferred topic(s) from curated list
- Letter format preference:
  - Handwritten mail-in
  - Digital submission

Validation:
- Required fields, email format, address completeness.
- Must confirm 18+ and policy acceptance.

## C. Topics Page
- 5–7 curated topics.
- Each topic includes:
  - Description
  - 2–3 sample prompts

## D. Match Notification
When a new compatible pair is formed:
- Send each participant an email containing:
  - Pen-pal alias
  - Shared topic
  - Suggested writing prompt
  - Next step instructions

## E. Letter Submission Page
For matched users only:
- Type letter directly into secure form **or** upload scanned handwritten letter.
- Optional metadata (round #, notes to admin).
- Submission routes to admin dashboard queue.

## F. Admin Dashboard
Admin-only features:
- View all participants.
- View all matches + statuses.
- Read/download letter submissions.
- Update status:
  - matched
  - letter received
  - letter mailed
  - round complete
- Flag/suspend/remove users.

---

## 4) Matching Logic (MVP)

### Matching rule
- Match users on an overlapping topic.
- Prefer users in `waiting` status.
- Avoid rematching the same pair in immediate consecutive rounds.

### Suggested algorithm (simple, deterministic)
1. New signup enters waiting queue by selected topics.
2. For each topic in priority order:
   - Find earliest waiting user with same topic and no active match.
3. Create match record for both users.
4. Send paired notification emails.

This supports first 50–100 participants with minimal complexity.

---

## 5) Privacy & Security Controls

Because this service handles sensitive identity/contact data:

- **Address data encrypted at rest** (application-level encryption + KMS secret).
- **Strict admin-only access** to PII fields.
- **No public profile pages.**
- **Audit logs** for admin actions.
- **File upload checks:** MIME/type whitelist + size caps + malware scan hook.
- **Rate limiting + bot protection** on forms (Turnstile/hCaptcha).
- **Data retention policy** documented in FAQ and terms.

---

## 6) Proposed Data Model (MVP)

### `participants`
- id (uuid)
- alias
- email
- mailing_address_encrypted
- is_18_confirmed
- letter_preference (`digital` | `handwritten`)
- status (`waiting` | `matched` | `flagged` | `removed`)
- created_at

### `topics`
- id
- slug
- title
- description

### `participant_topics`
- participant_id
- topic_id

### `matches`
- id
- participant_a_id
- participant_b_id
- topic_id
- status (`active` | `letter_received` | `letter_mailed` | `round_complete`)
- prompt_used
- created_at

### `letters`
- id
- match_id
- submitted_by_participant_id
- format (`typed` | `upload`)
- body_text (nullable)
- file_path (nullable)
- review_status (`new` | `reviewed` | `mailed`)
- created_at

### `admin_notes`
- id
- entity_type
- entity_id
- note
- created_by_admin
- created_at

---

## 7) Delivery Plan (3–4 weeks)

### Week 1
- Brand/UI direction and wireframes.
- Set up project, DB schema, auth, core layout.
- Build homepage + topics page.

### Week 2
- Build signup flow + validation + secure data handling.
- Implement matching service + email notifications.

### Week 3
- Build letter submission flow + upload pipeline.
- Build admin dashboard (participants, matches, letters, status updates).
- Mobile polish and accessibility pass.

### Week 4 (buffer / launch prep)
- QA/UAT fixes.
- Security/privacy checklist.
- Analytics + error monitoring.
- Deployment + handoff docs + walkthrough.

---

## 8) Success Metrics for MVP
- Signup completion rate.
- Time from signup to first match.
- % matched users submitting first letter.
- Admin processing time per letter.
- Drop-off points in signup/submission funnel.

---

## 9) Handoff Artifacts
- Clean README with local setup and deployment steps.
- Data schema + migration history.
- Admin operating guide (status workflow, moderation process).
- Security checklist + environment variable reference.

---

## 10) Future Enhancements (Post-MVP)
- Multi-round cadence automation.
- Topic capacity controls and waitlist balancing.
- Optional language preferences.
- Guided reflection prompts by round.
- Anonymous participant feedback loop.

