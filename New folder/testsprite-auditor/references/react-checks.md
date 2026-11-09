# React & Next.js Audit Reference Checklist

Use this checklist during Step 3 of the `testsprite-auditor` skill when inspecting React.js / Next.js codebases.

---

## 1. React Hooks & Lifecycle Correctness
- [ ] **Dependency Array Completeness**: Ensure `useEffect`, `useCallback`, and `useMemo` arrays include all referenced variables to prevent stale closures or infinite re-render loops.
- [ ] **Direct State Mutation**: Verify state variables are never mutated directly (e.g. `state.push()`, `state.item = x`) but updated using functional setters or immutable updates.
- [ ] **Memory Leaks in Effects**: Ensure `useEffect` cleanup functions unsubscribe from subscriptions, clear timers (`clearInterval`, `clearTimeout`), and abort pending fetch requests (`AbortController`).

---

## 2. Next.js & Hydration Safety
- [ ] **SSR Hydration Mismatch**: Detect HTML mismatched between server and client (e.g., rendering `new Date()`, random IDs, or checking `window !== undefined` inside render JSX without `useEffect`).
- [ ] **Client Boundary Enforcement**: Check that hooks (`useState`, `useEffect`, `useRouter`, event handlers) live in components marked with `'use client'`.
- [ ] **Server Secret Leakage**: Verify secret keys (database tokens, private API keys) are not exposed to client bundles or prefixed with `NEXT_PUBLIC_` / `VITE_` dangerously.

---

## 3. Accessibility (a11y) & Semantic Markup
- [ ] **Accessible Names on Controls**: Ensure icon buttons, link icons, and interactive elements have explicit text or `aria-label` attributes.
- [ ] **Keyboard Navigability**: Verify custom interactive elements (`div` / `span` with `onClick`) have `role="button"`, `tabIndex={0}`, and `onKeyDown` handlers for Enter/Space keys.
- [ ] **Image Alt Text**: Ensure all decorative images have `aria-hidden="true"` or empty `alt=""`, and content images have descriptive `alt` text.
- [ ] **Heading Hierarchy**: Enforce a clean semantic hierarchy (single `<h1>` per page, sequential `<h2>`, `<h3>`).

---

## 4. Per-Page & Component Performance (Render & Assets)
- [ ] **Component Re-render Cascades**: Detect unnecessary re-render triggers caused by inline object literals (`style={{...}}`, `config={{...}}`) or inline arrow functions passed as props to memoized child components without `useCallback` or `useMemo`.
- [ ] **Context Provider Value Memoization**: Ensure values passed to Context Providers are wrapped in `useMemo` so context changes don't force whole-tree re-renders of all consumer components.
- [ ] **Heavy Computations in Render**: Verify complex calculations (sorting, filtering, expensive data transformations) are wrapped in `useMemo` or executed outside render.
- [ ] **Route-Level & Heavy Component Code Splitting**: Check that non-critical modal dialogs, heavy charts, code editors, or route components use dynamic imports (`React.lazy` or Next.js `dynamic()`) to reduce initial JS bundle payload.
- [ ] **DOM Node Overload & List Virtualization**: Ensure long data lists (100+ items) use virtualization libraries (`react-window`, `tanstack-virtual`) rather than rendering massive DOM trees that degrade scrolling and DOM layout speed.
- [ ] **Core Web Vitals & Asset Optimization**:
  - **LCP (Largest Contentful Paint)**: Hero images and critical fonts preloaded; images using `<Image>` component with proper `priority` and modern WebP/AVIF formats.
  - **CLS (Cumulative Layout Shift)**: Aspect ratio containers or explicit width/height dimensions set on dynamic elements, images, and embeds.
  - **INP (Interaction to Next Paint)**: Heavy event handlers refactored to defer non-critical state updates using `startTransition` or `useDeferredValue`.
- [ ] **Dependency Tree & Bundle Bloat**: Detect oversized npm imports (e.g. importing full `lodash` instead of `lodash-es` or specific functions, un-shaken icon packages).

---

## 5. Forms, Routing & State Boundaries
- [ ] **Submission Feedback & Loading States**: Ensure submit buttons are disabled during API pending state and show loading feedback.
- [ ] **Error Boundaries**: Verify page routes or feature modules are wrapped in React `<ErrorBoundary>` or Next.js `error.js` components to catch runtime crashes gracefully.
- [ ] **Form State Consistency**: Check for switching inputs between uncontrolled (`value={undefined}`) and controlled (`value={state}`).

---

## 6. Automated Verification Commands
Run in terminal when auditing React/Next.js projects:
```bash
# Linter & Typecheck
npm run lint
npx tsc --noEmit

# Unit & Integration tests
npm run test

# End-to-End tests
npx playwright test

# Production Build & Bundle Validation
npm run build
```
