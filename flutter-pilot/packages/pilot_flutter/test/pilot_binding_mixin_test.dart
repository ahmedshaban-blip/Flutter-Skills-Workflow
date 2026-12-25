import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pilot_flutter/pilot_flutter.dart';

import 'screencast_test_helpers.dart';

class _CombinedBinding extends WidgetsFlutterBinding
    with _OtherBindingMixin, PilotBindingMixin {
  _CombinedBinding(this._configuration);

  final PilotConfiguration _configuration;

  @override
  PilotConfiguration get configuration => _configuration;

  @override
  ViewConfiguration createViewConfigurationFor(RenderView renderView) =>
      ScaledViewConfiguration();
}

void main() {
  test(
      'a custom binding mixing in PilotBindingMixin is installed with '
      'its configuration', () {
    const configuration = PilotConfiguration(
      maxScreenshotSize: Size(100, 100),
    );
    final binding = PilotBindingMixin.ensureInitialized(
      () => _CombinedBinding(configuration),
    );

    expect(PilotBindingMixin.instance, same(binding));
    expect(WidgetsBinding.instance, same(binding));
    expect(binding.configuration, same(configuration));
    expect(PilotBindingMixin.maybeDeviceConfigService, isNotNull);
    expect(binding.instancesInitialized, isTrue);
    expect(binding.extensionsInitialized, isTrue);
    final calls = <int>[];
    final second = PilotBindingMixin.ensureInitialized(() {
      calls.add(1);
      return _CombinedBinding(const PilotConfiguration());
    });
    expect(second, same(binding));
    expect(calls, isEmpty);

    expect(
      () => PilotBinding.instance,
      throwsA(
        predicate<FlutterError>(
          (error) =>
              error.toString().contains('not PilotBinding') &&
              error.toString().contains('PilotBindingMixin.instance'),
        ),
      ),
    );

    final service = PilotBindingMixin.maybeDeviceConfigService!;
    expect(service.setOverrides(textScale: 1.5).textScale, 1.5);
  });

  test(
      'the screencast viewport is the composited size when the binding scales '
      'the root into another surface', () async {
    final binding = PilotBindingMixin.ensureInitialized(
      () => _CombinedBinding(const PilotConfiguration()),
    );
    runApp(const SizedBox());
    await binding.endOfFrame;
    expect(
      binding.renderViews.single.flutterView.physicalSize,
      isNot(const Size(400, 400)),
    );

    final server = binding.screencastServer;
    addTearDown(server.stopScreencast);
    final info = await server.startScreencast();

    expect(info['viewportWidth'], 400);
    expect(info['viewportHeight'], 400);
  });
}

mixin _OtherBindingMixin on WidgetsBinding {
  bool instancesInitialized = false;
  bool extensionsInitialized = false;

  @override
  void initInstances() {
    super.initInstances();
    instancesInitialized = true;
  }

  @override
  void initServiceExtensions() {
    super.initServiceExtensions();
    extensionsInitialized = true;
  }
}
