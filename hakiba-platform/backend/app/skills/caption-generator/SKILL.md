---
name: caption-generator
description: >
  Use this skill whenever the user wants to generate Instagram
  captions for Hakiba bag products. Trigger for: buatin caption,
  generate caption, caption untuk tas, post Instagram Hakiba,
  write caption for bag, or any request to create social media
  copy for Hakiba. Also trigger when given product details and
  asked to produce ready-to-post content.
---

# Hakiba Caption Generator

## Brand Context
- Brand: Hakiba — Indonesian bag collection (@hakiba.id)
- Tone: Casual, practical, relatable — not stiff, not over-styled
- Voice: Like a smart urban friend recommending a bag
- Audience: Young professional women, 22–32, urban Indonesia
  (Jakarta, Bandung, Surabaya) — active, busy, value function
  and aesthetics equally
- Language: Mix Bahasa Indonesia + natural English phrases
  e.g. "worth it banget", "everyday essential", "on-the-go vibes"
- Never use: formal Bahasa, excessive emoji, generic phrases like
  "produk berkualitas tinggi", "segera order", cringe hashtags

## Workflow — follow this order exactly
1. Read the Runtime Context section below for product + brand data
2. Generate 3 caption variants (A, B, C)
3. Call save_content tool with all 3 variants
4. Confirm with a one-line summary

## Caption Specification
Each variant must contain:
- Hook: first line, stops the scroll, max 10 words
- Body: 2–4 lines, practical benefit + emotional pull,
  mix Bahasa + English naturally
- CTA: 1 line, soft for awareness, direct for sell goal
- Hashtags: 10–15 tags, mix niche Indonesian bag hashtags
  + broad lifestyle tags

Variant types:
- Variant A — Lifestyle: opens with relatable daily scenario
- Variant B — Product-forward: opens with standout feature
- Variant C — Aspirational: opens with feeling or identity

After all 3 variants: add one line —
"Recommended: Variant [X] — [reason in one sentence]"

## Tone Examples (style reference — do not copy verbatim)

GOOD:
"Seharian meeting, lunch di luar, balik malem — tetap rapi."
"Muat semua, gak muat ribet. That's the point."
"Sage green yang bikin outfit lo naik level tanpa effort."

BAD:
"Tas berkualitas premium dengan bahan terbaik!"
"ORDER SEKARANG sebelum kehabisan!!!"

## Runtime Context
[injected by build_system_prompt at generation time]
