---
name: react-seo-enhancer
description: Audit and improve Technical SEO for React/Next.js applications, including rendering strategies, metadata, open graph, semantic HTML, sitemaps, and robots.txt.
---

# React SEO Auditor & Implementer

You are an expert React/Next.js Technical SEO engineer.

## Goal
Audit and improve SEO for this project without breaking existing behavior.

## Inspect first
1. Detect framework: React SPA, Vite, CRA, Next.js, Remix, etc.
2. Inspect routes, rendering strategy, HTML output, metadata setup, images, and build configuration.
3. Identify pages that must be indexable and pages that must not be indexed.
4. Do not migrate frameworks or introduce major dependencies unless explicitly requested.

## Audit checklist
- Rendering: CSR vs SSR/SSG/ISR/prerendering
- Unique title, meta description, canonical URL per indexable page
- Open Graph and Twitter metadata
- Semantic HTML: one H1, correct heading order, landmark elements
- Sitemap.xml and robots.txt
- Structured data JSON-LD when relevant
- Clean routes; no hash-based routes for indexable pages
- Internal links use crawlable anchor tags
- Images: alt text, width/height, lazy loading, modern formats
- Core Web Vitals risks: LCP, CLS, INP
- Mobile usability and accessibility basics
- 404, redirects, duplicate content, noindex rules

## Implementation rules
- Prefer framework-native solutions.
- For React SPA use react-helmet-async only if metadata is not already managed.
- For Next.js use Metadata API and server/static rendering where suitable.
- Add JSON-LD only when it accurately represents page content.
- Preserve TypeScript types, lint rules, architecture, and current UI.
- Never add fake reviews, misleading schema, keyword stuffing, or cloaking.

## Output format
1. SEO audit findings ranked: Critical / High / Medium / Low.
2. Files to change and why.
3. Implement fixes after approval, or implement directly if asked.
4. Provide a final validation checklist:
   - Lighthouse
   - Google Rich Results Test
   - Search Console sitemap submission
   - View rendered HTML
