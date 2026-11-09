---
name: flutter-ads-integration
description: >
  Integrate ads into a Flutter app. Use when the user wants to add, configure,
  or monetize a Flutter app with ads — including Google AdMob, Unity Ads,
  Facebook Audience Network, or AppLovin. Covers all ad types: Banner,
  Interstitial, Rewarded, Native, and App Open ads. Also use when the user
  mentions ad unit IDs, AdMob App ID, test ads, frequency capping, GDPR
  consent, premium ad-free tier, or ad placement on specific screens.
---

# Flutter Ads Integration

Five steps, in order. Never skip a step. Each step has a completion criterion — check it before moving on.

---

## Step 1 — Discover

Scan the project before asking the user anything.

1. Read `pubspec.yaml` — detect any existing ad packages (`google_mobile_ads`, `unity_ads_plugin`, `facebook_audience_network`, `applovin_max`).
2. Check `AndroidManifest.xml` — look for existing AdMob `APPLICATION_ID` meta-data.
3. Check `ios/Runner/Info.plist` — look for existing `GADApplicationIdentifier`.
4. Scan `lib/screens/` (or `lib/pages/`, `lib/features/`, whichever exists) — list every `*_screen.dart` / `*_page.dart` file found.
5. Check `lib/main.dart` — detect any existing ad SDK initialization.
6. Check `lib/services/` — detect any existing `AdService` or equivalent.

**Completion criterion**: You have a list of every screen file, a list of already-installed ad packages, and a flag for whether any ad infrastructure already exists.

---

## Step 2 — Interview

Ask all questions **before writing any code**. Use `ask_question` for multi-choice questions. Collect every piece of data in this step — do not ask the user again during execution.

Ask in this order, skipping questions already answered by the Discover step:

### 2a. Ad Network(s)
Which ad network(s) to use? (Multi-select)
- Google AdMob (`google_mobile_ads`) ← recommend this first
- Unity Ads (`unity_ads_plugin`)
- Facebook Audience Network (`facebook_audience_network`)
- AppLovin MAX (`applovin_max`)

### 2b. Ad Types
Which ad types to integrate? (Multi-select)
- Banner Ad — fixed strip at top or bottom of a screen
- Interstitial Ad — full-screen ad shown between actions
- Rewarded Ad — user watches ad to unlock a feature
- Native Ad — ad embedded inline in a list or page
- App Open Ad — ad shown when app launches or resumes

### 2c. Screen Placement
Present the screen list from Discover as a numbered list. For each selected ad type, ask:
- Which screens should show this ad type? (Multi-select from discovered screens)
- For Banner: top or bottom of screen?
- For Interstitial/Rewarded: which user action triggers it? (e.g. "after PDF export", "when navigating away")
- For Interstitial/Rewarded: frequency capping — show every N actions (ask for N, recommend 2)
- For Native: where inside the screen? (e.g. inside a ListView after every N items)
- For App Open: on cold launch only, or also on app resume?

### 2d. AdMob App IDs
Ask for:
- AdMob App ID — Android (`ca-app-pub-XXXXXXXXXXXXXXXX~XXXXXXXXXX`)
- AdMob App ID — iOS (if iOS support needed)

### 2e. Production Ad Unit IDs
For each selected ad type, ask for:
- Production Ad Unit ID — Android
- Production Ad Unit ID — iOS (if iOS support needed)

(Inform the user: test IDs will be used automatically in `kDebugMode`. See `references/ad_unit_ids.md` for the official test IDs.)

### 2f. Optional Features
Ask (multi-select):
- GDPR Consent (UMP SDK) — required for EU users. See `references/consent_guide.md` for details.
- Premium ad-free tier — skip all ads for users who have purchased premium.

If GDPR selected: ask whether to show the consent dialog on every cold launch, or only if consent is unknown/expired.

If Premium ad-free selected: ask how premium status is determined (e.g. a boolean from a SharedPreferences key, a Provider/Bloc value, or a Firestore flag).

**Completion criterion**: You have — ad networks, ad types, screen placements with positions and triggers, AdMob App IDs (Android + iOS), production ad unit IDs for every ad type on every platform, frequency capping values, and answers to all optional features. No missing data.

---

## Step 3 — Plan

Create an implementation plan artifact listing every file to create or modify. For each file: state what changes and why.

Present the artifact to the user and **wait for explicit approval** before writing any code. Do not proceed to Step 4 until the user approves.

**Completion criterion**: Implementation plan artifact exists AND the user has approved it.

---

## Step 4 — Execute

After approval, create or modify every file in the plan. Order:

### 4a. Dependencies (`pubspec.yaml`)
Add selected ad network packages under `dependencies`. Use latest stable versions. Do not remove existing packages.

### 4b. Android Platform Config (`android/app/src/main/AndroidManifest.xml`)
Inside `<application>`, add:
```xml
<meta-data
    android:name="com.google.android.gms.ads.APPLICATION_ID"
    android:value="YOUR_ADMOB_APP_ID_ANDROID"/>
```
Replace the placeholder with the actual App ID from the interview. If it already exists, update the value.

Also add `INTERNET` permission if not already present:
```xml
<uses-permission android:name="android.permission.INTERNET"/>
```

### 4c. iOS Platform Config (`ios/Runner/Info.plist`)
Add inside the root `<dict>`:
```xml
<key>GADApplicationIdentifier</key>
<string>YOUR_ADMOB_APP_ID_IOS</string>
<key>SKAdNetworkItems</key>
<array>
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>cstr6suwn9.skadnetwork</string>
    </dict>
</array>
```
See `references/ad_unit_ids.md` for the full SKAdNetworkItems list.

### 4d. AdService (`lib/services/ad_service.dart`)
Create (or update) a Singleton `AdService`. For every ad type selected, implement:
- **Banner**: `createBannerAd()` returning a `BannerAd` loaded with test ID in debug, production ID in release.
- **Interstitial**: `preloadInterstitialAd()` + `showInterstitialAdIfReady({required VoidCallback onComplete})` with frequency capping counter.
- **Rewarded**: `preloadRewardedAd()` + `showRewardedAdIfReady({required Function(RewardItem) onUserEarnedReward, required VoidCallback onComplete})` with frequency capping.
- **Native**: `createNativeAd({required NativeAdListener listener})`.
- **App Open**: `AppOpenAdManager` inner class or separate file — `loadAd()` + `showAdIfAvailable()`, lifecycle-aware.

Always switch IDs via `kDebugMode`: test IDs in debug, production IDs in release. See `references/ad_unit_ids.md` for all official Google test IDs.

If GDPR selected: add `checkConsent()` method using UMP SDK. Show ad only after consent is obtained. See `references/consent_guide.md`.

If Premium ad-free selected: add `isPremium` getter. Every show method returns early if `isPremium` is true.

Use `references/ad_unit_ids.md` and `examples/ad_service_example.dart` as implementation templates.

### 4e. Ad Widgets
- **Banner**: create `lib/widgets/ads/banner_ad_widget.dart` — stateful widget managing `BannerAd` lifecycle. Use `examples/banner_widget_example.dart` as template.
- **Native**: create `lib/widgets/ads/native_ad_widget.dart` if Native selected. Use `examples/native_ad_widget_example.dart` as template.

### 4f. Screen Injection
For each screen selected by the user:
- **Banner**: inject `BannerAdWidget` at the chosen position (top/bottom). Prefer `bottomNavigationBar` slot or wrapping the `Scaffold` body in a `Column`.
- **Interstitial/Rewarded**: wrap the trigger action (button `onPressed`, navigation callback, etc.) with `AdService.instance.showInterstitialAdIfReady(onComplete: () { /* original action */ })`.
- **Native**: inject `NativeAdWidget` inside the appropriate list/column at the specified position.
- **App Open**: register the `AppOpenAdManager` lifecycle listener in `main.dart` via `WidgetsBindingObserver`.

### 4g. Main Initialization (`lib/main.dart`)
Add `await AdService.instance.initialize();` before `runApp()`.
If GDPR selected: call `await AdService.instance.checkConsent();` before `initialize()`.
If App Open selected: register `AppOpenAdManager` as a `WidgetsBindingObserver`.

**Completion criterion**: Every file listed in the approved plan has been created or modified. Ad IDs, placements, and optional features all match the interview answers exactly.

---

## Step 5 — Summarize

Create or update a walkthrough artifact documenting:
- Ad types integrated and which screens they appear on.
- How to replace test IDs with production IDs (they are already wired — just confirm the interview IDs were entered correctly).
- How the frequency capping works and how to change the interval.
- How to enable the premium ad-free tier (which value to set).
- GDPR consent flow summary (if selected).
- Reminder: new AdMob ad units take up to 24 hours to serve live ads.
- Reminder: publish `app-ads.txt` on the developer website to unlock premium ad fill rates.

**Completion criterion**: Walkthrough artifact is written and covers every point above that applies to the current integration.
