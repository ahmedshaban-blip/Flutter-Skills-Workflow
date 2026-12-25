import 'package:pilot_flutter/src/binding/pilot_configuration.dart';
import 'package:pilot_flutter/src/binding/pilot_extension_result.dart';
import 'package:pilot_flutter/src/binding/register_extension_internal.dart';
import 'package:pilot_flutter/src/services/text_input_simulator.dart';
import 'package:pilot_flutter/src/services/widget_matcher.dart';

/// Registers text-input `marionette.*` extensions: enterText.
void registerTextExtensions({
  required TextInputSimulator textInputSimulator,
  required PilotConfiguration configuration,
}) {
  registerInternalPilotExtension(
    name: 'marionette.enterText',
    callback: (params) async {
      final matcher = WidgetMatcher.fromJson(params);
      final input = params['input'];

      if (input == null) {
        return PilotExtensionResult.invalidParams(
          'Missing required parameter: input',
        );
      }

      await textInputSimulator.enterText(
        matcher,
        input,
        configuration,
        ancestors: WidgetMatcher.ancestorsFromJson(params),
      );

      return PilotExtensionResult.success({
        'message': 'Entered text into element matching: ${matcher.toJson()}',
      });
    },
  );
}
