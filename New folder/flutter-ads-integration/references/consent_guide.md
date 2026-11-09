# GDPR Consent (UMP SDK) Integration Guide

Reference for the GDPR consent step in the `flutter-ads-integration` skill.

---

## What is UMP?

Google's **User Messaging Platform (UMP)** SDK handles GDPR consent for EU users automatically. It:
- Detects whether the user is in an EEA region.
- Shows a consent dialog only if required.
- Stores the consent choice locally.
- Blocks ad serving until consent is obtained.

---

## Required Package

```yaml
# pubspec.yaml — UMP is bundled inside google_mobile_ads >= 4.0.0
# No extra package needed — the API is part of google_mobile_ads
```

---

## Android — No Extra Manifest Changes Required
The UMP SDK works automatically with the AdMob manifest entry already added.

---

## Consent Flow — Dart Code Template

```dart
import 'package:google_mobile_ads/google_mobile_ads.dart';

/// Call this BEFORE MobileAds.instance.initialize()
Future<void> checkAndRequestConsent() async {
  final params = ConsentRequestParameters();

  // For testing, force a geography (remove in production):
  // final params = ConsentRequestParameters(
  //   consentDebugSettings: ConsentDebugSettings(
  //     debugGeography: DebugGeography.debugGeographyEea,
  //     testIdentifiers: ['YOUR_TEST_DEVICE_HASHED_ID'],
  //   ),
  // );

  final consentInfo = ConsentInformation.instance;

  await consentInfo.requestConsentInfoUpdate(params);

  // If a consent form is available and required, load and show it
  if (await consentInfo.isConsentFormAvailable()) {
    await ConsentForm.loadAndShowConsentFormIfRequired();
  }

  // Now check if we can request ads
  final canRequestAds = await consentInfo.canRequestAds();
  if (canRequestAds) {
    // Safe to initialize MobileAds
    await MobileAds.instance.initialize();
  }
}
```

---

## Integration Into AdService

```dart
Future<void> initialize() async {
  if (_isInitialized) return;
  try {
    // 1. Request consent first (for EU users)
    await checkAndRequestConsent();

    // 2. Initialize SDK (only if consent allows)
    final canRequestAds = await ConsentInformation.instance.canRequestAds();
    if (!canRequestAds) return;

    await MobileAds.instance.initialize();
    _isInitialized = true;

    // 3. Preload ads
    preloadInterstitialAd();
  } catch (e) {
    if (kDebugMode) print('AdService init error: $e');
  }
}
```

---

## Key Rules

- **Always call consent check before `MobileAds.instance.initialize()`** — initializing first violates GDPR.
- **Non-EU users** — `isConsentFormAvailable()` returns false, the form is skipped, no interruption.
- **Testing consent** — Use `DebugGeography.debugGeographyEea` with your test device hashed ID to force the consent dialog in development.
- **Resetting consent** — Call `ConsentInformation.instance.reset()` for testing purposes only.
- **iOS ATT** — On iOS 14+, you must also request App Tracking Transparency (ATT) permission **before** the consent dialog. Add `NSUserTrackingUsageDescription` to `Info.plist` and use the `app_tracking_transparency` package.

---

## iOS ATT (App Tracking Transparency) — Additional Step for iOS

```yaml
# pubspec.yaml
app_tracking_transparency: ^2.0.4
```

```dart
// In main.dart, before checkAndRequestConsent():
import 'package:app_tracking_transparency/app_tracking_transparency.dart';

Future<void> requestATT() async {
  final status = await AppTrackingTransparency.trackingAuthorizationStatus;
  if (status == TrackingStatus.notDetermined) {
    await AppTrackingTransparency.requestTrackingAuthorization();
  }
}
```

Call order on iOS:
1. `requestATT()`
2. `checkAndRequestConsent()`
3. `MobileAds.instance.initialize()`
