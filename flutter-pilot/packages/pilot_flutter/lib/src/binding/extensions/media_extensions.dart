import 'package:pilot_flutter/src/binding/pilot_extension_result.dart';
import 'package:pilot_flutter/src/binding/register_extension_internal.dart';
import 'package:pilot_flutter/src/services/screencast_server.dart';
import 'package:pilot_flutter/src/services/screenshot_service.dart';

/// Registers media-related `marionette.*` extensions: takeScreenshots,
/// startScreencast, stopScreencast.
void registerMediaExtensions({
  required ScreenshotService screenshotService,
  required ScreencastServer screencastServer,
}) {
  registerInternalPilotExtension(
    name: 'marionette.takeScreenshots',
    callback: (params) async {
      final screenshots = await screenshotService.takeScreenshots();
      return PilotExtensionResult.success({
        'screenshots': screenshots,
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.startScreencast',
    callback: (params) async {
      try {
        final maxWidth = int.tryParse(params['maxWidth'] ?? '');
        final maxHeight = int.tryParse(params['maxHeight'] ?? '');
        final wsPort = int.tryParse(params['wsPort'] ?? '');

        final result = await screencastServer.startScreencast(
          maxWidth: maxWidth,
          maxHeight: maxHeight,
          wsPort: wsPort,
        );
        return PilotExtensionResult.success(result);
      } on StateError catch (e) {
        return PilotExtensionResult.error(0, e.message);
      }
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.stopScreencast',
    callback: (params) async {
      await screencastServer.stopScreencast();
      return PilotExtensionResult.success({
        'message': 'Screencast stopped',
      });
    },
  );
}
