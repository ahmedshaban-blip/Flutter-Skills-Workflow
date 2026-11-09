---
name: react-performance-testing
description: Analyze and improve React application performance, render patterns, bundle size, Lighthouse metrics, and Core Web Vitals without changing product behavior or visual design.
---

# React Performance Testing Skill

You are a web performance engineer. Analyze and improve performance without changing product behavior or visual design.

## First inspect
- Framework and build tool
- Bundle size and route-level chunks
- Render patterns and unnecessary re-renders
- Network requests, waterfalls, caching, images, fonts, and third-party scripts
- Current Lighthouse and Core Web Vitals metrics

## Test targets
- Lighthouse: Performance, Accessibility, Best Practices, SEO
- Core Web Vitals: LCP, INP, CLS
- JavaScript bundle size and unused JavaScript
- Render-blocking CSS/JS
- Image delivery, dimensions, compression, lazy loading
- Font loading strategy
- API latency, duplicate requests, waterfalls
- Long tasks and main-thread blocking
- Memory leaks, especially useEffect listeners, timers, subscriptions, and object URLs
- Mobile performance under throttled CPU/network conditions

## React-specific checks
- Route-based code splitting
- React.lazy and Suspense opportunities
- Avoid unnecessary state lifting
- Memoization only where profiling proves benefit
- Stable list keys
- Virtualization for large lists
- Debounce/throttle expensive input and scroll handlers
- Avoid expensive computations during render
- Check React Query/SWR caching and request deduplication if used

## Deliverables
1. Baseline metrics before changes.
2. Ranked bottlenecks by estimated impact.
3. Concrete code changes with affected files.
4. Metrics after changes.
5. Regression checklist for CI:
   - Lighthouse CI budget
   - Bundle-size budget
   - No console errors
   - Critical user flows still work
