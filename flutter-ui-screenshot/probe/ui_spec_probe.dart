// Walks the live element tree and writes what is on screen, measured.
//
// Own implementation against the Flutter framework itself: Element and
// RenderObject, plus the MediaQuery and Directionality the app is running
// under. No package, no service extension required.
//
//   final spec = UiSpecProbe().capture();          // whole app
//   final spec = UiSpecProbe().capture(root: el);  // one subtree
//
// The output is a raw dump: every element with a render box of its own.
// Collapsing wrappers is the caller's job (scripts/spec_elements.py), so the
// dump stays honest and lossless.
import 'package:flutter/widgets.dart';

import 'ui_spec_kind.dart';
import 'ui_spec_style.dart';

class UiSpecProbe {
  UiSpecProbe({this.maxNodes = 6000});

  /// Safety valve: a pathological tree stops growing instead of hanging.
  final int maxNodes;

  Map<String, Object?> capture({Element? root, Map<String, Object?>? meta}) {
    final start = root ?? WidgetsBinding.instance.rootElement;
    final elements = <Map<String, Object?>>[];
    if (start != null) {
      _visit(start, null, elements, 0, 0);
    }
    return <String, Object?>{
      'viewport': _viewport(start),
      'loc': start == null ? null : Localizations.maybeLocaleOf(start)?.toLanguageTag(),
      'dir': start == null
          ? null
          : (Directionality.maybeOf(start) == TextDirection.rtl ? 'rtl' : 'ltr'),
      'theme': start == null
          ? null
          : (MediaQuery.maybeOf(start)?.platformBrightness == Brightness.dark
              ? 'dark'
              : 'light'),
      'elements': elements,
      if (meta != null) ...meta,
    };
  }

  Map<String, Object?> _viewport(Element? start) {
    final media = start == null ? null : MediaQuery.maybeOf(start);
    final view = WidgetsBinding.instance.platformDispatcher.views.isEmpty
        ? null
        : WidgetsBinding.instance.platformDispatcher.views.first;
    final size = media?.size ??
        (view == null ? null : view.physicalSize / view.devicePixelRatio);
    return <String, Object?>{
      'w': size?.width ?? 0,
      'h': size?.height ?? 0,
      'dpr': media?.devicePixelRatio ?? view?.devicePixelRatio ?? 1,
    };
  }

  void _visit(Element element, int? parentId, List<Map<String, Object?>> out,
      int depth, int siblingIndex) {
    if (out.length >= maxNodes) return;
    final render = element.renderObject;
    final parentRender = element.parent?.renderObject;
    // An element whose render object is the one its parent already reports is
    // a composition wrapper, not something on screen: it would duplicate the
    // rect of the element below it.
    final ownsRender = render != null && !identical(render, parentRender);
    int? id = parentId;
    if (ownsRender && render is RenderBox && render.hasSize) {
      final entry = _entry(element, render, parentId, siblingIndex);
      if (entry != null) {
        out.add(entry);
        id = entry['id'] as int;
      }
    }
    var index = 0;
    element.visitChildren((child) {
      _visit(child, id, out, depth + 1, index);
      index += 1;
    });
  }

  Map<String, Object?>? _entry(
      Element element, RenderBox render, int? parentId, int siblingIndex) {
    final rect = _rect(render);
    if (rect == null) return null;
    final widget = element.widget;
    final text = specTextOf(element);
    final style = specTextStyleOf(element);
    final surface = specSurfaceOf(element);
    final padding = specPaddingOf(element);
    final kind = specKindOf(widget, render);
    return <String, Object?>{
      'id': _nextId++,
      'parent': parentId,
      'type': widget.runtimeType.toString(),
      'kind': kind,
      'rect': rect,
      'z': siblingIndex,
      'children': _childCount(element),
      if (text != null && text.isNotEmpty) 'text': text,
      if (style != null) 'style': _style(style),
      if (surface.isNotEmpty) ...surface,
      if (padding != null) 'padding': padding,
      if (specIsInteractive(widget)) 'interactive': true,
      if (specIsScrollable(widget)) 'scrollable': true,
      'visible': _visible(render, rect),
    };
  }

  int _nextId = 0;

  int _childCount(Element element) {
    var count = 0;
    element.visitChildren((_) => count += 1);
    return count;
  }

  Map<String, Object?>? _style(TextStyle style) {
    final out = <String, Object?>{
      'family': style.fontFamily,
      'size': style.fontSize,
      'weight': style.fontWeight?.value,
      'lineHeight': style.height == null ? null : _lineHeight(style),
      'letterSpacing': style.letterSpacing,
      'colour': specColour(style.color),
      'italic': style.fontStyle == FontStyle.italic,
      'decoration': style.decoration?.toString(),
    }..removeWhere((key, value) => value == null);
    return out.isEmpty ? null : out;
  }

  /// Flutter stores line height as a multiplier; the spec wants pixels.
  double? _lineHeight(TextStyle style) {
    final size = style.fontSize;
    final height = style.height;
    if (size == null || height == null) return null;
    return double.parse((size * height).toStringAsFixed(2));
  }

  List<double>? _rect(RenderBox render) {
    try {
      final offset = render.localToGlobal(Offset.zero);
      final size = render.size;
      if (size.width <= 0 || size.height <= 0) return null;
      return [
        double.parse(offset.dx.toStringAsFixed(2)),
        double.parse(offset.dy.toStringAsFixed(2)),
        double.parse(size.width.toStringAsFixed(2)),
        double.parse(size.height.toStringAsFixed(2)),
      ];
    } catch (_) {
      return null;
    }
  }

  bool _visible(RenderBox render, List<double> rect) {
    final view = render.owner?.semanticBounds;
    if (view == null) return true;
    return view.overlaps(Rect.fromLTWH(rect[0], rect[1], rect[2], rect[3]));
  }
}
