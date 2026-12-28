// Pumps the app and then holds the test open, so `flutter test --start-paused`
// keeps a VM service endpoint alive for fp to drive.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:live_check/main.dart';

void main() {
  testWidgets('hold the app open for fp', (WidgetTester tester) async {
    await tester.pumpWidget(const LiveCheckApp());
    await tester.pumpAndSettle();
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(minutes: 4)),
    );
  });
}
