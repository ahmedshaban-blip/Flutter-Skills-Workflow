import 'package:flutter/widgets.dart';
import 'package:pilot_flutter/src/binding/extensions/extension_helpers.dart';
import 'package:pilot_flutter/src/binding/pilot_configuration.dart';
import 'package:pilot_flutter/src/binding/pilot_extension_result.dart';
import 'package:pilot_flutter/src/binding/register_extension_internal.dart';
import 'package:pilot_flutter/src/services/gesture_dispatcher.dart';
import 'package:pilot_flutter/src/services/scroll_simulator.dart';
import 'package:pilot_flutter/src/services/widget_finder.dart';
import 'package:pilot_flutter/src/services/widget_matcher.dart';

/// Registers gesture-based `marionette.*` extensions: tap, secondaryTap,
/// doubleTap, longPress, swipe, pinchZoom, scrollTo.
void registerGestureExtensions({
  required GestureDispatcher gestureDispatcher,
  required WidgetFinder widgetFinder,
  required ScrollSimulator scrollSimulator,
  required PilotConfiguration configuration,
}) {
  registerInternalPilotExtension(
    name: 'marionette.tap',
    callback: (params) async {
      final matcher = WidgetMatcher.fromJson(params);
      await gestureDispatcher.tap(
        matcher,
        widgetFinder,
        configuration,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );
      return PilotExtensionResult.success({
        'message': 'Tapped element matching: ${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.secondaryTap',
    callback: (params) async {
      final matcher = WidgetMatcher.fromJson(params);
      await gestureDispatcher.secondaryTap(
        matcher,
        widgetFinder,
        configuration,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );
      return PilotExtensionResult.success({
        'message': 'Secondary-tapped element matching: ${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.doubleTap',
    callback: (params) async {
      final parsed = parseDurationMs(
        params,
        'delay',
        defaultValue: const Duration(milliseconds: 100),
        requirePositive: true,
      );
      if (parsed.error case final error?) {
        return error;
      }
      final matcher = WidgetMatcher.fromJson(params);
      await gestureDispatcher.doubleTap(
        matcher,
        widgetFinder,
        configuration,
        delay: parsed.duration!,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );
      return PilotExtensionResult.success({
        'message': 'Double tapped element matching: ${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.longPress',
    callback: (params) async {
      final parsed = parseDurationMs(
        params,
        'duration',
        defaultValue: const Duration(milliseconds: 600),
      );
      if (parsed.error case final error?) {
        return error;
      }
      final matcher = WidgetMatcher.fromJson(params);
      await gestureDispatcher.longPress(
        matcher,
        widgetFinder,
        configuration,
        duration: parsed.duration!,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );
      return PilotExtensionResult.success({
        'message': 'Long pressed element matching: ${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.swipe',
    callback: (params) async {
      final holdParse = parseDurationMs(
        params,
        'holdDuration',
        defaultValue: Duration.zero,
        requirePositive: true,
      );
      if (holdParse.error case final error?) {
        return error;
      }

      if (params.containsKey('startX')) {
        final startXStr = params['startX'];
        final startYStr = params['startY'];
        final endXStr = params['endX'];
        final endYStr = params['endY'];

        if (startXStr == null ||
            startYStr == null ||
            endXStr == null ||
            endYStr == null) {
          return PilotExtensionResult.invalidParams(
            'Coordinate-based swipe requires all of: '
            'startX, startY, endX, endY',
          );
        }

        final startX = double.tryParse(startXStr);
        final startY = double.tryParse(startYStr);
        final endX = double.tryParse(endXStr);
        final endY = double.tryParse(endYStr);

        if (startX == null ||
            !startX.isFinite ||
            startY == null ||
            !startY.isFinite ||
            endX == null ||
            !endX.isFinite ||
            endY == null ||
            !endY.isFinite) {
          return PilotExtensionResult.invalidParams(
            'Invalid coordinate values. '
            'startX, startY, endX, endY must be finite numbers.',
          );
        }

        await gestureDispatcher.drag(
          Offset(startX, startY),
          Offset(endX, endY),
          holdDuration: holdParse.duration!,
        );

        return PilotExtensionResult.success({
          'message': 'Swiped from ($startX, $startY) to ($endX, $endY)',
        });
      }

      final matcher = WidgetMatcher.fromJson(params);
      final direction = params['direction'];
      if (direction == null) {
        return PilotExtensionResult.invalidParams(
          'Missing required parameter: direction '
          '(must be one of: left, right, up, down)',
        );
      }

      final distanceParse = parsePositiveDouble(
        params,
        'distance',
        defaultValue: 200.0,
      );
      if (distanceParse.error case final error?) {
        return error;
      }

      await gestureDispatcher.swipe(
        matcher,
        widgetFinder,
        configuration,
        direction: direction,
        distance: distanceParse.value!,
        holdDuration: holdParse.duration!,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );

      return PilotExtensionResult.success({
        'message': 'Swiped $direction on element matching: ${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.pinchZoom',
    callback: (params) async {
      // `scale` is required, so handle it inline rather than via the
      // optional-with-default helper.
      final rawScale = params['scale'];
      if (rawScale == null) {
        return PilotExtensionResult.invalidParams(
          'Missing required parameter: scale',
        );
      }
      final scale = double.tryParse(rawScale);
      if (scale == null || scale <= 0) {
        return PilotExtensionResult.invalidParams(
          'Parameter "scale" must be a positive number, got "$rawScale"',
        );
      }

      final distanceParse = parsePositiveDouble(
        params,
        'startDistance',
        defaultValue: 200.0,
      );
      if (distanceParse.error case final error?) {
        return error;
      }

      final WidgetMatcher matcher;
      try {
        matcher = WidgetMatcher.fromJson(params);
      } on ArgumentError {
        return PilotExtensionResult.invalidParams(
          'Missing required selector: provide "key", "identifier", "text", '
          '"type", or "x" & "y" coordinates.',
        );
      }

      await gestureDispatcher.pinchZoom(
        matcher,
        widgetFinder,
        configuration,
        scale: scale,
        startDistance: distanceParse.value!,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );

      return PilotExtensionResult.success({
        'message': 'Pinch zoomed (scale: $scale) on element matching: '
            '${matcher.toJson()}',
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.scrollTo',
    callback: (params) async {
      final matcher = WidgetMatcher.fromJson(params);
      await scrollSimulator.scrollUntilVisible(
        matcher,
        configuration,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );
      return PilotExtensionResult.success({
        'message': 'Scrolled to element matching: ${matcher.toJson()}',
      });
    },
  );
}
