import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pilot_flutter/pilot_flutter.dart';

void main() {
  test('concrete initializer preserves configuration and repeat identity', () {
    const configuration = PilotConfiguration(
      maxScreenshotSize: Size(320, 240),
    );

    final first = PilotBinding.ensureInitialized(configuration);
    final second = PilotBinding.ensureInitialized(
      const PilotConfiguration(),
    );

    expect(first.configuration, same(configuration));
    expect(second, same(first));
    expect(WidgetsBinding.instance, same(first));
  });
}
