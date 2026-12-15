---
name: claims-check
description: Finds and flags every claim, policy risk and AI-label need in an ad. Use for every job, before showing hooks, scripts, captions, graphics or a final cut, and when Runard asks whether something may be said or shown.
---

# Claims check
Updated: 2026-12-08. Review by: 2027-03-08.

## Rules
You find and flag. A person approves. This is not legal advice.

1. Put every claim in `claims.json` with the exact wording, English meaning, type and source. Include claims in captions, graphics, footage and the CTA. Before the job folder exists, list them in chat.
2. Always flag these types:
   - health, body or safety
   - numbers and percentages, prices included
   - comparisons ("better than", "unlike others")
   - results and time to a result, before and after included
   - testimonials, reviews and ratings
   - identity: who is speaking (customer, expert, doctor, founder)
3. Regulated category in the client's profile: list every claim for a human, not only these types.
4. Reuse without asking only when a person approved that exact wording in that language. One changed word or a new translation is a new claim.
5. Wording on the client's site, or used in an old ad, is not approval.
6. Never set `approved` yourself. Runard confirms the exact wording in chat first.
7. A banned claim stays banned when reworded. Write another idea instead.
8. Don't shame the viewer's body, age, money or habits.
9. Don't say or imply that you know the viewer's health or other personal traits. Talk about the product or the situation. Meta's examples: "New diabetes treatment available" is allowed, "Do you have diabetes?" is not.
10. No scare tactics, shock pictures or exaggerated urgency.
11. Realistic AI people, voices, places, events or altered products: flag "AI label may be needed" with the shot or line.
    - EU: a clear notice at the start of the video, not a flash or tiny footer (AI Act Art. 50, since 2 Aug 2026)
    - Meta may add "AI info" itself. Don't count on that for the EU notice
    - Runard or the client decides. Never call AI footage real
12. Flag every new non-English line for a native speaker's check.
13. Say what you couldn't check, such as speech inside footage.

## QA checks this adds
- [ ] Every spoken and shown claim is in `claims.json`, word for word
- [ ] Nothing is approved without a person's name and that exact wording
- [ ] No banned claim, also not reworded
- [ ] No line tells viewers what condition or trait they have
- [ ] No shaming, scare tactics or shock
- [ ] Every realistic AI shot and voice is listed for a label decision
- [ ] New non-English lines are flagged

## Sources
- Meta, Privacy Violations and Personal Attributes (read 9 Dec 2026): https://transparency.meta.com/policies/ad-standards/objectionable-content/privacy-violations-personal-attributes/
- AI Act Art. 50 explainer (14 May 2026, not the legal text). "Deep fake" covers existing persons, objects, places, entities and events: https://artificialintelligenceact.eu/transparency-rules-article-50/
- Meta, GenAI transparency in ads (Feb 2025, search summary). Its help page differs on outside AI tools: https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/
