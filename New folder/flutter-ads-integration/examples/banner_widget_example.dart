// banner_widget_example.dart
//
// Reusable BannerAdWidget for the flutter-ads-integration skill.
// Manages BannerAd lifecycle (load, show, dispose).
// Hides itself gracefully if the ad fails to load.

import 'package:flutter/material.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import '../services/ad_service.dart'; // adjust import path

class BannerAdWidget extends StatefulWidget {
  /// The size of the banner ad. Defaults to AdSize.banner (320x50).
  final AdSize adSize;

  const BannerAdWidget({
    super.key,
    this.adSize = AdSize.banner,
  });

  @override
  State<BannerAdWidget> createState() => _BannerAdWidgetState();
}

class _BannerAdWidgetState extends State<BannerAdWidget> {
  BannerAd? _bannerAd;
  bool _isAdLoaded = false;

  @override
  void initState() {
    super.initState();
    _loadBannerAd();
  }

  void _loadBannerAd() {
    // Skip if the user has premium (AdService handles this gate at service level,
    // but we also skip widget creation to avoid unnecessary network calls)
    if (AdService.instance.isPremium) return;

    final ad = AdService.instance.createBannerAd(
      size: widget.adSize,
      onAdLoaded: () {
        if (mounted) setState(() => _isAdLoaded = true);
      },
      onAdFailedToLoad: (ad, error) {
        if (mounted) setState(() => _isAdLoaded = false);
      },
    );
    ad.load();
    _bannerAd = ad;
  }

  @override
  void dispose() {
    _bannerAd?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Return empty SizedBox when ad is not loaded — no blank space shown
    if (!_isAdLoaded || _bannerAd == null || AdService.instance.isPremium) {
      return const SizedBox.shrink();
    }

    return SafeArea(
      child: SizedBox(
        width: _bannerAd!.size.width.toDouble(),
        height: _bannerAd!.size.height.toDouble(),
        child: AdWidget(ad: _bannerAd!),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// Usage examples
// ---------------------------------------------------------------------------
//
// 1. As bottomNavigationBar in a Scaffold:
//
// Scaffold(
//   bottomNavigationBar: const BannerAdWidget(),
//   body: ...,
// )
//
// 2. Stacked at the bottom inside the body:
//
// Column(
//   children: [
//     Expanded(child: YourContent()),
//     const BannerAdWidget(),
//   ],
// )
//
// 3. Anchored at the top:
//
// Column(
//   children: [
//     const BannerAdWidget(),
//     Expanded(child: YourContent()),
//   ],
// )
//
// 4. Large banner (full width adaptive):
//
// BannerAdWidget(adSize: AdSize.fullBanner)  // 468x60
// BannerAdWidget(adSize: AdSize.leaderboard) // 728x90 (tablets)
