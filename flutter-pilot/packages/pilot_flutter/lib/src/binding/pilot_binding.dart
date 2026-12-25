import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:pilot_flutter/src/binding/extensions/device_config_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/gesture_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/info_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/keyboard_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/media_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/navigation_extensions.dart';
import 'package:pilot_flutter/src/binding/extensions/text_extensions.dart';
import 'package:pilot_flutter/src/binding/pilot_configuration.dart';
import 'package:pilot_flutter/src/services/composited_size.dart';
import 'package:pilot_flutter/src/services/create_screencast_server.dart';
import 'package:pilot_flutter/src/services/device_config_service.dart';
import 'package:pilot_flutter/src/services/element_tree_finder.dart';
import 'package:pilot_flutter/src/services/gesture_dispatcher.dart';
import 'package:pilot_flutter/src/services/keyboard_simulator.dart';
import 'package:pilot_flutter/src/services/log_store.dart';
import 'package:pilot_flutter/src/services/screencast_server.dart';
import 'package:pilot_flutter/src/services/screencast_service.dart';
import 'package:pilot_flutter/src/services/screenshot_service.dart';
import 'package:pilot_flutter/src/services/scroll_simulator.dart';
import 'package:pilot_flutter/src/services/text_input_simulator.dart';
import 'package:pilot_flutter/src/services/widget_finder.dart';

/// A custom binding that extends Flutter's default binding to provide
/// integration points for the Pilot MCP.
///
/// To combine Pilot with another binding, use [PilotBindingMixin]
/// instead.
class PilotBinding extends WidgetsFlutterBinding
    with PilotBindingMixin {
  PilotBinding._(this.configuration);

  @override
  final PilotConfiguration configuration;

  /// Creates and initializes the binding with the given configuration.
  ///
  /// Returns the singleton instance of [PilotBinding].
  ///
  /// Flutter only allows a single [WidgetsBinding] instance per app, so this
  /// must be called before any other plugin has a chance to install its own
  /// binding subclass. A common way to trip over this without realizing it
  /// is calling `SentryFlutter.init()` first: it installs a
  /// `WidgetsFlutterBindingIntegration` that initializes `WidgetsBinding`
  /// itself before running `appRunner`, so by the time this method runs
  /// inside `appRunner`, the "real" binding is already spoken for. Flutter's
  /// binding constructor then fails an internal assertion, and — because
  /// that happens inside Sentry's error-capturing zone — the failure is
  /// swallowed rather than surfaced, leaving the app hung on the splash
  /// screen with no exception, crash, or log output. See
  /// https://github.com/leancodepl/marionette_mcp/issues/96.
  ///
  /// To avoid this, call [ensureInitialized] early in `main()`, before any
  /// other plugin initialization that might touch `WidgetsBinding`, and keep
  /// binding initialization and `runApp` in the same Flutter zone. When a
  /// plugin installs the binding from inside a callback it runs for you (as
  /// `SentryFlutter.init()` does with its `appRunner`), calling this method
  /// inside that callback throws in the plugin's error-catching zone. That
  /// zone may swallow the error and leave startup hanging, as in #96. Sentry
  /// can reuse an existing Pilot binding, but its binding-specific frame
  /// instrumentation is not preserved; use that setup only when this trade-off
  /// is acceptable.
  static PilotBinding ensureInitialized([
    PilotConfiguration configuration = const PilotConfiguration(),
  ]) {
    return PilotBindingMixin.ensureInitialized(
      () => PilotBinding._(configuration),
    );
  }

  /// The singleton instance of [PilotBinding].
  ///
  /// Throws if the installed binding is not a [PilotBinding]. Use
  /// [PilotBindingMixin.instance] to also reach a custom binding that
  /// mixes in [PilotBindingMixin].
  static PilotBinding get instance {
    final binding = PilotBindingMixin.instance;
    if (binding case final PilotBinding concreteBinding) {
      return concreteBinding;
    }
    throw FlutterError(
      'The installed binding is ${binding.runtimeType}, not PilotBinding. '
      'Use PilotBindingMixin.instance to access a combined binding.',
    );
  }

  /// See [PilotBindingMixin.maybeDeviceConfigService].
  static DeviceConfigService? get maybeDeviceConfigService =>
      PilotBindingMixin.maybeDeviceConfigService;
}

/// Adds the Pilot MCP integration points to a [WidgetsBinding].
///
/// Use this to combine Pilot with another binding that would otherwise
/// compete with [PilotBinding] for the single binding slot:
///
/// ```dart
/// import 'package:flutter/foundation.dart';
///
/// class AppBinding extends WidgetsFlutterBinding
///     with OtherBindingMixin, PilotBindingMixin {
///   AppBinding(this.configuration);
///
///   @override
///   final PilotConfiguration configuration;
/// }
///
/// void main() {
///   if (kDebugMode) {
///     PilotBindingMixin.ensureInitialized(
///       () => AppBinding(const PilotConfiguration()),
///     );
///   } else {
///     WidgetsFlutterBinding.ensureInitialized();
///   }
///   runApp(const MyApp());
/// }
/// ```
///
/// Like [PilotBinding.ensureInitialized], the binding must be created
/// early in `main()`, before any other plugin touches [WidgetsBinding].
mixin PilotBindingMixin
    on
        BindingBase,
        GestureBinding,
        SchedulerBinding,
        ServicesBinding,
        PaintingBinding,
        SemanticsBinding,
        RendererBinding,
        WidgetsBinding {
  /// Creates or returns the binding that includes Pilot.
  ///
  /// The factory is called only when no [WidgetsBinding] has been installed.
  /// If another binding is already installed, this throws before calling the
  /// factory, because Flutter supports one binding per process.
  static T ensureInitialized<T extends PilotBindingMixin>(
    T Function() create,
  ) {
    final existing = _existingWidgetsBinding();
    if (existing != null) {
      if (existing is T) {
        return existing;
      }
      throw FlutterError.fromParts([
        ErrorSummary(
          '${T.toString()} (for example, PilotBinding.ensureInitialized()) '
          'cannot be initialized after a '
          '${existing.runtimeType} was already installed as the WidgetsBinding.',
        ),
        ErrorDescription(
          'Flutter supports one WidgetsBinding per process. Create one '
          'binding class that includes both binding mixins before startup.',
        ),
      ]);
    }
    return create();
  }

  static WidgetsBinding? _existingWidgetsBinding() {
    try {
      return WidgetsBinding.instance;
    } catch (_) {
      return null;
    }
  }

  /// The singleton instance of [PilotBindingMixin].
  static PilotBindingMixin get instance =>
      BindingBase.checkInstance(_instance);
  static PilotBindingMixin? _instance;

  /// The device config service, or `null` when the binding was never
  /// installed — a release build, or an app that doesn't use Pilot.
  ///
  /// Unlike [instance] this never throws, so `PilotDeviceConfig` can
  /// degrade to a pass-through instead of taking the app down with it.
  static DeviceConfigService? get maybeDeviceConfigService =>
      _instance?._deviceConfigService;

  /// Configuration for the Pilot extensions.
  PilotConfiguration get configuration => const PilotConfiguration();

  // Service instances
  late final DeviceConfigService _deviceConfigService;
  late final ElementTreeFinder _elementTreeFinder;
  late final GestureDispatcher _gestureDispatcher;
  late final KeyboardSimulator _keyboardSimulator;
  LogStore? _logStore;
  late final ScreenshotService _screenshotService;
  late final ScrollSimulator _scrollSimulator;
  late final TextInputSimulator _textInputSimulator;
  late final ScreencastServer _screencastServer;
  late final WidgetFinder _widgetFinder;

  @visibleForTesting
  LogStore? get logStore => _logStore;

  @visibleForTesting
  ScreencastServer get screencastServer => _screencastServer;

  @override
  void initInstances() {
    super.initInstances();
    _instance = this;
    _deviceConfigService = DeviceConfigService();
    _widgetFinder = WidgetFinder();
    _elementTreeFinder = ElementTreeFinder(configuration);
    _gestureDispatcher = GestureDispatcher();
    _screenshotService = ScreenshotService(
      maxScreenshotSize: configuration.maxScreenshotSize,
    );
    _screencastServer = createScreencastServer(
      screencastServiceFactory: ({Size? maxSize}) =>
          ScreencastService(maxSize: maxSize),
      viewportSizeProvider: () {
        final renderView = renderViews.firstOrNull;
        return renderView == null
            ? Size.zero
            : compositedPhysicalSize(renderView);
      },
    );
    _scrollSimulator = ScrollSimulator(_gestureDispatcher, _widgetFinder);
    _textInputSimulator = TextInputSimulator(_widgetFinder);
    _keyboardSimulator = KeyboardSimulator();

    if (configuration.logCollector != null) {
      _logStore = LogStore();
      configuration.logCollector!.start(_logStore!.add);
    }
  }

  @override
  void initServiceExtensions() {
    super.initServiceExtensions();

    registerInfoExtensions(
      elementTreeFinder: _elementTreeFinder,
      widgetFinder: _widgetFinder,
      configuration: configuration,
      logStoreProvider: () => _logStore,
      // TODO(KrzysztofMamak): Consider flag
      enableSessionReports: configuration.enableSessionReports,
    );
    registerGestureExtensions(
      gestureDispatcher: _gestureDispatcher,
      widgetFinder: _widgetFinder,
      scrollSimulator: _scrollSimulator,
      configuration: configuration,
    );
    registerTextExtensions(
      textInputSimulator: _textInputSimulator,
      configuration: configuration,
    );
    registerKeyboardExtensions(keyboardSimulator: _keyboardSimulator);
    registerMediaExtensions(
      screenshotService: _screenshotService,
      screencastServer: _screencastServer,
    );
    registerDeviceConfigExtensions(deviceConfigService: _deviceConfigService);
    // This acts like a normal, non-predictive back. For details, see
    // https://github.com/flutter/flutter/blob/main/packages/flutter/lib/src/widgets/binding.dart#L1196
    registerNavigationExtensions(handlePopRoute: handlePopRoute);
  }

  @override
  Future<void> performReassemble() async {
    logStore?.clear();
    await screencastServer.stopScreencast();
    return super.performReassemble();
  }
}
