# Ad Unit IDs Reference

Official test IDs and platform configuration snippets for the `flutter-ads-integration` skill.

---

## Google AdMob — Official Test Ad Unit IDs

### Android

| Ad Type       | Test Ad Unit ID                                  |
|---------------|--------------------------------------------------|
| Banner        | `ca-app-pub-3940256099942544/6300978111`         |
| Interstitial  | `ca-app-pub-3940256099942544/1033173712`         |
| Rewarded      | `ca-app-pub-3940256099942544/5224354917`         |
| Native        | `ca-app-pub-3940256099942544/2247696110`         |
| App Open      | `ca-app-pub-3940256099942544/9257395921`         |
| Rewarded Interstitial | `ca-app-pub-3940256099942544/5354046379` |

### iOS

| Ad Type       | Test Ad Unit ID                                  |
|---------------|--------------------------------------------------|
| Banner        | `ca-app-pub-3940256099942544/2934735716`         |
| Interstitial  | `ca-app-pub-3940256099942544/4411468910`         |
| Rewarded      | `ca-app-pub-3940256099942544/1712485313`         |
| Native        | `ca-app-pub-3940256099942544/3986624511`         |
| App Open      | `ca-app-pub-3940256099942544/5575463023`         |
| Rewarded Interstitial | `ca-app-pub-3940256099942544/6978759866` |

---

## AndroidManifest.xml — Full Required Snippet

```xml
<manifest ...>
    <!-- Required internet permission -->
    <uses-permission android:name="android.permission.INTERNET"/>
    <!-- Required for App Open Ads lifecycle -->
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE"/>

    <application ...>
        <!-- AdMob App ID — replace with your actual App ID -->
        <meta-data
            android:name="com.google.android.gms.ads.APPLICATION_ID"
            android:value="ca-app-pub-XXXXXXXXXXXXXXXX~XXXXXXXXXX"/>

        <!-- Delay app measurement (optional, for GDPR compliance) -->
        <meta-data
            android:name="com.google.android.gms.ads.DELAY_APP_MEASUREMENT_INIT"
            android:value="true"/>
    </application>
</manifest>
```

---

## ios/Runner/Info.plist — Full Required Snippet

```xml
<!-- AdMob App ID -->
<key>GADApplicationIdentifier</key>
<string>ca-app-pub-XXXXXXXXXXXXXXXX~XXXXXXXXXX</string>

<!-- Required for iOS 14+ ATT — add this for App Tracking Transparency -->
<key>NSUserTrackingUsageDescription</key>
<string>This identifier will be used to deliver personalized ads to you.</string>

<!-- SKAdNetworkItems — required for iOS ad attribution -->
<key>SKAdNetworkItems</key>
<array>
    <!-- Google AdMob -->
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>cstr6suwn9.skadnetwork</string>
    </dict>
    <!-- Google AdServices -->
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>4fzdc2evr5.skadnetwork</string>
    </dict>
    <!-- Unity Ads -->
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>4pfyvq9l8r.skadnetwork</string>
    </dict>
    <!-- Facebook / Meta -->
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>v9wttpbfk9.skadnetwork</string>
    </dict>
    <!-- AppLovin -->
    <dict>
        <key>SKAdNetworkIdentifier</key>
        <string>ludvb6z3bs.skadnetwork</string>
    </dict>
</array>
```

---

## pubspec.yaml — Package Versions

Always check [pub.dev](https://pub.dev) for the latest stable version before adding.

| Package | pubspec.yaml entry | Notes |
|---|---|---|
| Google AdMob | `google_mobile_ads: ^5.3.0` | Core — always required |
| Unity Ads | `unity_ads_plugin: ^4.0.0` | Optional mediation |
| Facebook Audience Network | `facebook_audience_network: ^1.2.0` | Optional mediation |
| AppLovin MAX | `applovin_max: ^3.0.0` | Optional mediation |

---

## AdMob Mediation Adapter — Android (gradle)

If using mediation adapters, add to `android/app/build.gradle` under `dependencies`:

```gradle
// Unity Ads adapter
implementation 'com.google.ads.mediation:unity:4.9.2.0'
// Facebook audience network adapter
implementation 'com.google.ads.mediation:facebook:6.16.0.0'
// AppLovin adapter
implementation 'com.google.ads.mediation:applovin:12.4.2.0'
```
