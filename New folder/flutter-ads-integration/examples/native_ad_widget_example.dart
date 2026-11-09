// native_ad_widget_example.dart
//
// Reusable NativeAdWidget for the flutter-ads-integration skill.
// Uses Google's NativeTemplateStyle so no custom layout XML is needed.
// Manages NativeAd lifecycle (load, show, dispose).
// Hides itself gracefully if the ad fails to load.

import 'package:flutter/material.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import '../services/ad_service.dart'; // adjust import path

enum NativeAdTemplateSize {
  small,  // TemplateType.small  — ~360x120, good for lists
  medium, // TemplateType.medium — ~360x280, good for standalone cards
}

class NativeAdWidget extends StatefulWidget {
  final NativeAdTemplateSize templateSize;

  const NativeAdWidget({
    super.key,
    this.templateSize = NativeAdTemplateSize.small,
  });

  @override
  State<NativeAdWidget> createState() => _NativeAdWidgetState();
}

class _NativeAdWidgetState extends State<NativeAdWidget> {
  NativeAd? _nativeAd;
  bool _isAdLoaded = false;

  @override
  void initState() {
    super.initState();
    _loadNativeAd();
  }

  void _loadNativeAd() {
    if (AdService.instance.isPremium) return;

    final ad = AdService.instance.createNativeAd(
      listener: NativeAdListener(
        onAdLoaded: (_) {
          if (mounted) setState(() => _isAdLoaded = true);
        },
        onAdFailedToLoad: (ad, error) {
          ad.dispose();
          if (mounted) setState(() => _isAdLoaded = false);
        },
      ),
    );
    ad.load();
    _nativeAd = ad;
  }

  TemplateType get _templateType {
    switch (widget.templateSize) {
      case NativeAdTemplateSize.small:
        return TemplateType.small;
      case NativeAdTemplateSize.medium:
        return TemplateType.medium;
    }
  }

  double get _adHeight {
    switch (widget.templateSize) {
      case NativeAdTemplateSize.small:
        return 120.0;
      case NativeAdTemplateSize.medium:
        return 280.0;
    }
  }

  @override
  void dispose() {
    _nativeAd?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_isAdLoaded || _nativeAd == null || AdService.instance.isPremium) {
      return const SizedBox.shrink();
    }

    return ConstrainedBox(
      constraints: BoxConstraints(
        minHeight: _adHeight,
        maxHeight: _adHeight,
      ),
      child: AdWidget(ad: _nativeAd!),
    );
  }
}

// ---------------------------------------------------------------------------
// Usage examples
// ---------------------------------------------------------------------------
//
// 1. Inside a ListView, inject every N items:
//
// ListView.builder(
//   itemCount: items.length + (items.length ~/ 5), // +1 slot per 5 items
//   itemBuilder: (context, index) {
//     final adjustedIndex = index - (index ~/ 6);
//     if (index != 0 && index % 6 == 0) {
//       return const NativeAdWidget(templateSize: NativeAdTemplateSize.small);
//     }
//     return MyItemWidget(item: items[adjustedIndex]);
//   },
// )
//
// 2. As a standalone card between sections:
//
// Column(
//   children: [
//     SectionOne(),
//     const NativeAdWidget(templateSize: NativeAdTemplateSize.medium),
//     SectionTwo(),
//   ],
// )
//
// 3. Custom styling via NativeTemplateStyle (in AdService.createNativeAd):
//
// nativeTemplateStyle: NativeTemplateStyle(
//   templateType: TemplateType.small,
//   mainBackgroundColor: Colors.white,
//   cornerRadius: 12.0,
//   callToActionTextStyle: NativeTemplateTextStyle(
//     textColor: Colors.white,
//     backgroundColor: Colors.blue,
//     style: NativeTemplateFontStyle.bold,
//     size: 14.0,
//   ),
//   primaryTextStyle: NativeTemplateTextStyle(
//     textColor: Colors.black,
//     style: NativeTemplateFontStyle.normal,
//     size: 14.0,
//   ),
// )
