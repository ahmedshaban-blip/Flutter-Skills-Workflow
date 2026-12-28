// One call that turns the probe's dump into JSON, and an optional live
// service extension so a running app can be measured without a test.
//
// The extension is registered only when you ask for it, and only in debug
// builds, so a release build carries none of this.
import 'dart:convert';
import 'dart:developer' as developer;

import 'package:flutter/widgets.dart';

import 'ui_spec_probe.dart';

/// The spec of the running app, as a JSON string.
String captureSpecJson({Element? root, Map<String, Object?>? meta}) {
  return jsonEncode(UiSpecProbe().capture(root: root, meta: meta));
}

/// Registers ext.uispec.capture on the VM service, so a script can pull the
/// spec from a running app over the same channel the debugger uses.
///
/// Call once from main(), before runApp, and only in debug:
///   if (kDebugMode) registerUiSpecExtension();
/// Then: curl the VM service URI with method ext.uispec.capture.
Object? registerUiSpecExtension() {
  return developer.registerExtension('ext.uispec.capture', (method, params) async {
    final spec = captureSpecJson(meta: <String, Object?>{
      'screen': params['screen'] ?? 'screen',
      'state': params['state'] ?? 'default',
      'scroll': params['scroll'],
    });
    return developer.ServiceExtensionResponse.extension(<String, String>{
      'spec': spec,
    });
  });
}
