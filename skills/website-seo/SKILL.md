---
name: website-seo
description: Maintain and improve SEO for makhanabazar.com and krishipurnaorganic.com — check indexing, fix meta/canonical/OG tags, ensure sitemap coverage, and flag content gaps. Runs on demand or scheduled.
---

# Website SEO Maintenance

Purpose: keep the two export sites indexed and ranking for makhana export keywords.

## Steps
1. Check current state of makhanabazar.com:
   - `curl -sL https://makhanabazar.com/ | grep -iE 'title|description|canonical|og:|twitter:'`
   - Count indexed pages: `curl -sL https://makhanabazar.com/sitemap.xml | grep -c '<loc>'`
   - Confirm GA4 / gtag present.
2. Check krishipurnaorganic.com similarly (it has 376 HTML pages; canonicals must
   be www). Verify 301 non-www -> www and that og:url matches canonical.
3. Verify the sitemap is submitted and covers all live URLs.
4. Flag issues:
   - Missing/duplicate title or meta description.
   - Canonical != og:url.
   - Pages in sitemap but noindex, or vice versa.
   - Broken internal links.
5. Report findings as a prioritized list. Do NOT auto-edit live pages unless
   explicitly asked — propose the fix first.

## Notes
- Sites are static HTML under /var/www/mysite/ (Makhanabazar, Node.js) and
  /var/www/krishipurnaorganic.com/ (Krishipurna).
- Preferred palette for any new pages: deep green #1B4332 / #2D6A4F + gold #C8952C
  + cream. Do not introduce clashing colors.
- When adding country/landing pages, generate original SVG assets (don't hotlink
  external images) and keep clean URLs.
