import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:pilot_flutter/src/binding/pilot_ui_library.dart';
import 'package:pilot_flutter/src/binding/pilot_configuration.dart';
import 'package:pilot_flutter/src/binding/pilot_extension_result.dart';
import 'package:pilot_flutter/src/binding/register_extension.dart';
import 'package:pilot_flutter/src/binding/register_extension_internal.dart';
import 'package:pilot_flutter/src/services/element_tree_finder.dart';
import 'package:pilot_flutter/src/services/log_store.dart';
import 'package:pilot_flutter/src/services/widget_finder.dart';
import 'package:pilot_flutter/src/services/widget_matcher.dart';
import 'package:pilot_flutter/src/version.g.dart' as v;

/// Help text returned by `marionette.getLogs` when no log collector has been
/// configured. Carries setup instructions for the user.
const _logCollectorMissingHelp = '''Log collection is not configured.

To enable log collection, provide a LogCollector via PilotConfiguration:

Option 1: Using the "logging" package (pub.dev/packages/logging)
  - Add dependency: flutter pub add marionette_logging
  - Initialize: PilotBinding.ensureInitialized(
      PilotConfiguration(logCollector: LoggingLogCollector()),
    );

Option 2: Using the "logger" package (pub.dev/packages/logger)
  - Add dependency: flutter pub add marionette_logger
  - Initialize: final collector = LoggerLogCollector();
    PilotBinding.ensureInitialized(
      PilotConfiguration(logCollector: collector),
    );
    final logger = Logger(output: MultiOutput([ConsoleOutput(), collector]));

Option 3: Using PrintLogCollector for custom logging
  - Initialize: final collector = PrintLogCollector();
    PilotBinding.ensureInitialized(
      PilotConfiguration(logCollector: collector),
    );
  - Call collector.addLog(message) from your logging listener.

See https://pub.dev/packages/marionette_flutter for more details.''';

/// Registers read-only informational `marionette.*` extensions.
///
/// [logStoreProvider] is read at call time (not capture time) because the
/// log store can be created lazily when the binding is configured with a
/// log collector.
///
/// [widgetFinder] resolves the optional `ancestor_keys` scope of
/// `marionette.interactiveElements`, which limits discovery to one subtree.
void registerInfoExtensions({
  required ElementTreeFinder elementTreeFinder,
  required WidgetFinder widgetFinder,
  required PilotConfiguration configuration,
  required LogStore? Function() logStoreProvider,
  required bool enableSessionReports,
}) {
  registerInternalPilotExtension(
    name: 'marionette.getVersion',
    callback: (params) async {
      return PilotExtensionResult.success({'version': v.version});
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.getConfiguration',
    callback: (params) async {
      return PilotExtensionResult.success({
        'enableSessionReports': enableSessionReports,
        'uiLibraries': [
          for (final library in configuration.uiLibraries)
            switch (library) {
              PilotUiLibrary.materialUi => 'material_ui',
              PilotUiLibrary.cupertinoUi => 'cupertino_ui',
            },
        ],
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.interactiveElements',
    callback: (params) async {
      final compaction = parseCompactionParam(params);
      if (compaction.error case final error?) {
        return error;
      }

      final elements = findScopedInteractiveElements(
        params,
        elementTreeFinder: elementTreeFinder,
        widgetFinder: widgetFinder,
        configuration: configuration,
        compaction: compaction.value,
      );
      return PilotExtensionResult.success({
        'elements': elements,
        'appLifecycleState': coveredAppLifecycleState(),
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.getLogs',
    callback: (params) async {
      final logStore = logStoreProvider();
      if (logStore == null) {
        return PilotExtensionResult.error(0, _logCollectorMissingHelp);
      }
      final logs = logStore.getLogs();
      return PilotExtensionResult.success({
        'logs': logs,
        'count': logs.length,
      });
    },
  );

  registerInternalPilotExtension(
    name: 'marionette.listExtensions',
    callback: (params) async {
      return PilotExtensionResult.success({
        'extensions': [
          for (final ext in customExtensionRegistry)
            {
              'name': ext.name,
              if (ext.description != null) 'description': ext.description,
              if (ext.inputSchema != null)
                'inputSchema': ext.inputSchema!.toJson(),
            },
        ],
      });
    },
  );
}

/// The app's lifecycle state for `marionette.interactiveElements`, on Android
/// and iOS only: there it is not `resumed` while system UI or another screen
/// covers the app, which the widget tree cannot show. Null elsewhere, where
/// an unfocused desktop window or browser tab is not `resumed` either.
@visibleForTesting
String? coveredAppLifecycleState() {
  if (kIsWeb) return null;
  return switch (defaultTargetPlatform) {
    TargetPlatform.android ||
    TargetPlatform.iOS =>
      WidgetsBinding.instance.lifecycleState?.name,
    TargetPlatform.fuchsia ||
    TargetPlatform.linux ||
    TargetPlatform.macOS ||
    TargetPlatform.windows =>
      null,
  };
}

/// Lists the interactive elements of `marionette.interactiveElements`: inside
/// the `ancestor_keys` scope in [params] when there is one, the whole tree
/// otherwise.
///
/// A scope alone is the whole request here, unlike on the matcher tools. It
/// is resolved by [WidgetFinder.resolveScopeRoot], so a key with no element
/// fails the same way, naming the link that broke, instead of listing the
/// whole tree. The scope element itself is listed too: a scope key sitting on
/// an interactive widget would otherwise list nothing.
@visibleForTesting
List<Map<String, dynamic>> findScopedInteractiveElements(
  Map<String, String> params, {
  required ElementTreeFinder elementTreeFinder,
  required WidgetFinder widgetFinder,
  required PilotConfiguration configuration,
  CompactionMode? compaction,
}) {
  return elementTreeFinder.findInteractiveElements(
    startElement: widgetFinder.resolveScopeRoot(
      WidgetMatcher.ancestorsFromJson(params),
      configuration,
    ),
    compaction: compaction,
  );
}

/// Reads the optional `compaction` param of `marionette.interactiveElements`.
///
/// VM service params always arrive as strings, so the caller sends the enum
/// name rather than a Dart value. An absent key means "use the app's
/// `PilotConfiguration.compaction` default", so it maps to null.
@visibleForTesting
({CompactionMode? value, PilotExtensionResult? error})
    parseCompactionParam(
  Map<String, String> params,
) {
  final raw = params['compaction'];
  if (raw == null) {
    return (value: null, error: null);
  }
  return switch (raw) {
    'none' => (value: CompactionMode.none, error: null),
    'compact' => (value: CompactionMode.compact, error: null),
    _ => (
        value: null,
        error: PilotExtensionResult.invalidParams(
          'Parameter "compaction" must be "none" or "compact", got "$raw"',
        ),
      ),
  };
}
