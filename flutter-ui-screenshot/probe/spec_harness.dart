// Copy this file next to your own widget tests, then call captureSpec() from a
// testWidgets block. It pumps the screen at a fixed viewport, measures it and
// writes one JSON spec per variant. No device and no running app needed.
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'ui_spec_probe.dart';

/// One measured variant of one screen.
Future<Map<String, Object?>> captureSpec(
  WidgetTester tester, {
  required Widget app,
  required String screen,
  String state = 'default',
  Size size = const Size(390, 844),
  double dpr = 3,
  double textScale = 1,
  Brightness brightness = Brightness.light,
  TextDirection direction = TextDirection.ltr,
  String outDir = 'uispec-out',
  bool golden = false,
}) async {
  tester.view.physicalSize = Size(size.width * dpr, size.height * dpr);
  tester.view.devicePixelRatio = dpr;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(
    MediaQuery(
      data: MediaQueryData(
        size: size,
        devicePixelRatio: dpr,
        textScaler: TextScaler.linear(textScale),
        platformBrightness: brightness,
      ),
      child: Directionality(
        textDirection: direction,
        child: app,
      ),
    ),
  );
  await tester.pumpAndSettle();

  final spec = UiSpecProbe().capture(meta: <String, Object?>{
    'screen': screen,
    'state': state,
    'scroll': 0,
  });
  final dir = Directory(outDir);
  if (!dir.existsSync()) dir.createSync(recursive: true);
  final file = File('$outDir/$screen.$state.json');
  file.writeAsStringSync(const JsonEncoder.withIndent(' ').convert(spec));
  if (golden) {
    // Flutter resolves a relative golden path against the test file, not the
    // directory you ran from, so the PNG would land somewhere else than the
    // JSON. An absolute URI puts both in the same place.
    final png = File('$outDir/$screen.$state.png').absolute.uri;
    await expectLater(find.byType(MaterialApp), matchesGoldenFile(png));
  }
  return spec;
}
