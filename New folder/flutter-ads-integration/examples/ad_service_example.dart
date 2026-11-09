// ad_service_example.dart
//
// Reference implementation for the flutter-ads-integration skill.
// Covers all 5 ad types: Banner, Interstitial, Rewarded, Native, App Open.
// Features: test/prod ID switching, frequency capping, GDPR consent, premium bypass.
//
// The agent uses this file as a template during Step 4 — Execute.
// Replace all placeholder IDs with the user's actual production IDs.

import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

// ---------------------------------------------------------------------------
// AdService — Singleton
// ---------------------------------------------------------------------------

class AdService {
  static final AdService _instance = AdService._internal();
  factory AdService() => _instance;
  AdService._internal();
  static AdService get instance => _instance;

  bool _isInitialized = false;
  bool _isPremium = false; // Set this via setPremium() when user upgrades

  // ── Interstitial ──────────────────────────────────────────────────────────
  InterstitialAd? _interstitialAd;
  bool _isInterstitialLoading = false;
  int _interstitialCounter = 0;
  final int interstitialFrequency = 2; // show every N actions

  // ── Rewarded ──────────────────────────────────────────────────────────────
  RewardedAd? _rewardedAd;
  bool _isRewardedLoading = false;
  int _rewardedCounter = 0;
  final int rewardedFrequency = 1; // show every N actions

  // ── App Open ──────────────────────────────────────────────────────────────
  AppOpenAd? _appOpenAd;
  bool _isShowingAppOpenAd = false;
  DateTime? _appOpenLoadTime;

  // ---------------------------------------------------------------------------
  // Ad Unit IDs — test in debug, production in release
  // ---------------------------------------------------------------------------

  static String get _bannerIdAndroid => kDebugMode
      ? 'ca-app-pub-3940256099942544/6300978111' // test
      : 'REPLACE_WITH_PRODUCTION_BANNER_ANDROID';

  static String get _bannerIdIos => kDebugMode
      ? 'ca-app-pub-3940256099942544/2934735716' // test
      : 'REPLACE_WITH_PRODUCTION_BANNER_IOS';

  static String get bannerAdUnitId =>
      Platform.isAndroid ? _bannerIdAndroid : _bannerIdIos;

  static String get _interstitialIdAndroid => kDebugMode
      ? 'ca-app-pub-3940256099942544/1033173712' // test
      : 'REPLACE_WITH_PRODUCTION_INTERSTITIAL_ANDROID';

  static String get _interstitialIdIos => kDebugMode
      ? 'ca-app-pub-3940256099942544/4411468910' // test
      : 'REPLACE_WITH_PRODUCTION_INTERSTITIAL_IOS';

  static String get interstitialAdUnitId =>
      Platform.isAndroid ? _interstitialIdAndroid : _interstitialIdIos;

  static String get _rewardedIdAndroid => kDebugMode
      ? 'ca-app-pub-3940256099942544/5224354917' // test
      : 'REPLACE_WITH_PRODUCTION_REWARDED_ANDROID';

  static String get _rewardedIdIos => kDebugMode
      ? 'ca-app-pub-3940256099942544/1712485313' // test
      : 'REPLACE_WITH_PRODUCTION_REWARDED_IOS';

  static String get rewardedAdUnitId =>
      Platform.isAndroid ? _rewardedIdAndroid : _rewardedIdIos;

  static String get _nativeIdAndroid => kDebugMode
      ? 'ca-app-pub-3940256099942544/2247696110' // test
      : 'REPLACE_WITH_PRODUCTION_NATIVE_ANDROID';

  static String get _nativeIdIos => kDebugMode
      ? 'ca-app-pub-3940256099942544/3986624511' // test
      : 'REPLACE_WITH_PRODUCTION_NATIVE_IOS';

  static String get nativeAdUnitId =>
      Platform.isAndroid ? _nativeIdAndroid : _nativeIdIos;

  static String get _appOpenIdAndroid => kDebugMode
      ? 'ca-app-pub-3940256099942544/9257395921' // test
      : 'REPLACE_WITH_PRODUCTION_APPOPEN_ANDROID';

  static String get _appOpenIdIos => kDebugMode
      ? 'ca-app-pub-3940256099942544/5575463023' // test
      : 'REPLACE_WITH_PRODUCTION_APPOPEN_IOS';

  static String get appOpenAdUnitId =>
      Platform.isAndroid ? _appOpenIdAndroid : _appOpenIdIos;

  // ---------------------------------------------------------------------------
  // Premium bypass
  // ---------------------------------------------------------------------------

  void setPremium(bool value) => _isPremium = value;
  bool get isPremium => _isPremium;

  // ---------------------------------------------------------------------------
  // Initialize
  // ---------------------------------------------------------------------------

  Future<void> initialize() async {
    if (_isInitialized) return;
    try {
      // If GDPR consent is needed, call checkAndRequestConsent() here first.
      // See references/consent_guide.md for the full implementation.

      await MobileAds.instance.initialize();
      _isInitialized = true;
      if (kDebugMode) print('[AdService] Initialized');

      preloadInterstitialAd();
      preloadRewardedAd();
      loadAppOpenAd();
    } catch (e) {
      if (kDebugMode) print('[AdService] Init error: $e');
    }
  }

  // ---------------------------------------------------------------------------
  // Banner
  // ---------------------------------------------------------------------------

  /// Returns a loaded BannerAd. Caller is responsible for disposing.
  BannerAd createBannerAd({
    AdSize size = AdSize.banner,
    required void Function() onAdLoaded,
    required void Function(Ad, LoadAdError) onAdFailedToLoad,
  }) {
    return BannerAd(
      adUnitId: bannerAdUnitId,
      size: size,
      request: const AdRequest(),
      listener: BannerAdListener(
        onAdLoaded: (_) => onAdLoaded(),
        onAdFailedToLoad: (ad, error) {
          ad.dispose();
          onAdFailedToLoad(ad, error);
        },
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // Interstitial
  // ---------------------------------------------------------------------------

  void preloadInterstitialAd() {
    if (_interstitialAd != null || _isInterstitialLoading) return;
    _isInterstitialLoading = true;
    InterstitialAd.load(
      adUnitId: interstitialAdUnitId,
      request: const AdRequest(),
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          _interstitialAd = ad;
          _isInterstitialLoading = false;
          if (kDebugMode) print('[AdService] Interstitial loaded');
        },
        onAdFailedToLoad: (error) {
          _interstitialAd = null;
          _isInterstitialLoading = false;
          if (kDebugMode) print('[AdService] Interstitial failed: $error');
        },
      ),
    );
  }

  void showInterstitialAdIfReady({required VoidCallback onComplete}) {
    if (_isPremium) { onComplete(); return; }

    _interstitialCounter++;
    if (_interstitialCounter % interstitialFrequency != 0) {
      onComplete();
      return;
    }

    if (_interstitialAd == null) {
      preloadInterstitialAd();
      onComplete();
      return;
    }

    _interstitialAd!.fullScreenContentCallback = FullScreenContentCallback(
      onAdDismissedFullScreenContent: (ad) {
        ad.dispose();
        _interstitialAd = null;
        preloadInterstitialAd();
        onComplete();
      },
      onAdFailedToShowFullScreenContent: (ad, error) {
        ad.dispose();
        _interstitialAd = null;
        preloadInterstitialAd();
        onComplete();
      },
    );
    _interstitialAd!.show();
  }

  // ---------------------------------------------------------------------------
  // Rewarded
  // ---------------------------------------------------------------------------

  void preloadRewardedAd() {
    if (_rewardedAd != null || _isRewardedLoading) return;
    _isRewardedLoading = true;
    RewardedAd.load(
      adUnitId: rewardedAdUnitId,
      request: const AdRequest(),
      rewardedAdLoadCallback: RewardedAdLoadCallback(
        onAdLoaded: (ad) {
          _rewardedAd = ad;
          _isRewardedLoading = false;
          if (kDebugMode) print('[AdService] Rewarded loaded');
        },
        onAdFailedToLoad: (error) {
          _rewardedAd = null;
          _isRewardedLoading = false;
          if (kDebugMode) print('[AdService] Rewarded failed: $error');
        },
      ),
    );
  }

  void showRewardedAdIfReady({
    required void Function(RewardItem reward) onUserEarnedReward,
    required VoidCallback onComplete,
  }) {
    if (_isPremium) { onComplete(); return; }

    _rewardedCounter++;
    if (_rewardedCounter % rewardedFrequency != 0) {
      onComplete();
      return;
    }

    if (_rewardedAd == null) {
      preloadRewardedAd();
      onComplete();
      return;
    }

    _rewardedAd!.fullScreenContentCallback = FullScreenContentCallback(
      onAdDismissedFullScreenContent: (ad) {
        ad.dispose();
        _rewardedAd = null;
        preloadRewardedAd();
        onComplete();
      },
      onAdFailedToShowFullScreenContent: (ad, error) {
        ad.dispose();
        _rewardedAd = null;
        preloadRewardedAd();
        onComplete();
      },
    );
    _rewardedAd!.show(onUserEarnedReward: (ad, reward) => onUserEarnedReward(reward));
  }

  // ---------------------------------------------------------------------------
  // Native
  // ---------------------------------------------------------------------------

  NativeAd createNativeAd({required NativeAdListener listener}) {
    return NativeAd(
      adUnitId: nativeAdUnitId,
      listener: listener,
      request: const AdRequest(),
      nativeTemplateStyle: NativeTemplateStyle(
        templateType: TemplateType.medium,
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // App Open
  // ---------------------------------------------------------------------------

  bool _isAppOpenAdAvailable() {
    if (_appOpenAd == null) return false;
    final now = DateTime.now();
    final loadTime = _appOpenLoadTime ?? now;
    // App Open Ads expire after 4 hours
    return now.difference(loadTime).inHours < 4;
  }

  void loadAppOpenAd() {
    AppOpenAd.load(
      adUnitId: appOpenAdUnitId,
      request: const AdRequest(),
      adLoadCallback: AppOpenAdLoadCallback(
        onAdLoaded: (ad) {
          _appOpenAd = ad;
          _appOpenLoadTime = DateTime.now();
          if (kDebugMode) print('[AdService] App Open loaded');
        },
        onAdFailedToLoad: (error) {
          _appOpenAd = null;
          if (kDebugMode) print('[AdService] App Open failed: $error');
        },
      ),
    );
  }

  void showAppOpenAdIfAvailable() {
    if (_isPremium) return;
    if (!_isAppOpenAdAvailable() || _isShowingAppOpenAd) {
      loadAppOpenAd();
      return;
    }

    _appOpenAd!.fullScreenContentCallback = FullScreenContentCallback(
      onAdShowedFullScreenContent: (_) => _isShowingAppOpenAd = true,
      onAdDismissedFullScreenContent: (ad) {
        _isShowingAppOpenAd = false;
        ad.dispose();
        _appOpenAd = null;
        loadAppOpenAd();
      },
      onAdFailedToShowFullScreenContent: (ad, error) {
        _isShowingAppOpenAd = false;
        ad.dispose();
        _appOpenAd = null;
        loadAppOpenAd();
      },
    );
    _appOpenAd!.show();
  }

  void dispose() {
    _interstitialAd?.dispose();
    _rewardedAd?.dispose();
    _appOpenAd?.dispose();
  }
}

// ---------------------------------------------------------------------------
// AppOpenAdManager — WidgetsBindingObserver for lifecycle-aware App Open ads
// Register in main.dart: WidgetsBinding.instance.addObserver(AppOpenAdManager());
// ---------------------------------------------------------------------------

class AppOpenAdManager with WidgetsBindingObserver {
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      AdService.instance.showAppOpenAdIfAvailable();
    }
  }
}
