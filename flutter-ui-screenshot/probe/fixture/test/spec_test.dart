// Measures the known screen and writes uispec-out/fixture.default.json.
// Run: flutter test --update-goldens   (from probe/fixture)
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:uispec_fixture/main.dart';

import '../../spec_harness.dart';

void main() {
  testWidgets('measures the known screen', (tester) async {
    await captureSpec(
      tester,
      app: const FixtureApp(),
      screen: 'fixture',
      size: const Size(390, 844),
      dpr: 3,
      outDir: 'uispec-out',
      golden: true,
    );
  });
}
