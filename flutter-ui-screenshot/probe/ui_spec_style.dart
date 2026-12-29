// Text style, fill, radius, stroke and shadow for one element.
//
// Everything comes from the widget and its render object: a resolved
// DefaultTextStyle for text, the BoxDecoration a Container or DecoratedBox
// carries for a surface. Nothing is guessed from a screenshot.
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

/// The text style actually used by a text element, resolved against the
/// inherited DefaultTextStyle so a Text without a style still reports one.
TextStyle? specTextStyleOf(Element element) {
  final widget = element.widget;
  if (widget is Text) {
    // A Text's own style is merged onto the inherited one, exactly as the
    // framework does when it paints: without the merge, a Text that sets only
    // a size loses the family and weight it inherits.
    return DefaultTextStyle.of(element).style.merge(widget.style);
  }
  if (widget is RichText) return widget.text.style;
  if (widget is SelectableText) {
    return DefaultTextStyle.of(element).style.merge(widget.style);
  }
  return null;
}

/// The characters an element shows, or null when it shows none.
String? specTextOf(Element element) {
  final widget = element.widget;
  if (widget is Text) return widget.data ?? widget.textSpan?.toPlainText();
  if (widget is RichText) return widget.text.toPlainText();
  if (widget is SelectableText) {
    return widget.data ?? widget.textSpan?.toPlainText();
  }
  if (widget is EditableText) {
    final text = widget.controller.text;
    return text.isEmpty ? null : text;
  }
  return null;
}

/// Colour as #RRGGBB or #RRGGBBAA, or null when absent or fully transparent.
String? specColour(Color? colour) {
  if (colour == null) return null;
  // ignore: deprecated_member_use
  final argb = colour.value;
  final alpha = (argb >> 24) & 0xFF;
  if (alpha == 0) return null;
  final hex = (argb & 0xFFFFFF).toRadixString(16).padLeft(6, '0').toUpperCase();
  if (alpha == 0xFF) return '#$hex';
  return '#$hex${alpha.toRadixString(16).padLeft(2, '0').toUpperCase()}';
}

/// The surface an element paints: fill, corner radius, stroke and shadow.
Map<String, Object?> specSurfaceOf(Element element) {
  final out = <String, Object?>{};
  final decoration = _decorationOf(element);
  if (decoration is BoxDecoration) {
    out['fill'] = specColour(decoration.color);
    final radius = _radius(decoration.borderRadius, element);
    if (radius != null && radius > 0) out['radius'] = radius;
    final border = decoration.border;
    if (border is Border) {
      out['stroke'] = specColour(border.top.color);
      if (border.top.width > 0) out['strokeWidth'] = border.top.width;
    }
    final shadows = decoration.boxShadow;
    if (shadows != null && shadows.isNotEmpty) {
      final shadow = shadows.first;
      out['shadow'] = {
        'colour': specColour(shadow.color),
        'blur': shadow.blurRadius,
        'spread': shadow.spreadRadius,
        'dx': shadow.offset.dx,
        'dy': shadow.offset.dy,
      };
    }
  }
  final widget = element.widget;
  if (widget is ColoredBox) out['fill'] = specColour(widget.color);
  if (out['fill'] == null && widget is Material && widget.color != null) {
    out['fill'] = specColour(widget.color);
  }
  if (widget is Opacity && widget.opacity < 1) out['opacity'] = widget.opacity;
  return out;
}

Decoration? _decorationOf(Element element) {
  final widget = element.widget;
  if (widget is Container) {
    return widget.decoration ??
        (widget.color == null ? null : BoxDecoration(color: widget.color));
  }
  if (widget is DecoratedBox) return widget.decoration;
  final render = element.renderObject;
  if (render is RenderDecoratedBox) return render.decoration;
  return null;
}

double? _radius(BorderRadiusGeometry? geometry, Element element) {
  if (geometry == null) return null;
  final direction = Directionality.maybeOf(element) ?? TextDirection.ltr;
  return geometry.resolve(direction).topLeft.x;
}

/// Padding in logical pixels as [left, top, right, bottom], or null.
List<double>? specPaddingOf(Element element) {
  final widget = element.widget;
  EdgeInsetsGeometry? padding;
  if (widget is Padding) padding = widget.padding;
  if (widget is Container) padding = widget.padding;
  if (widget is SingleChildScrollView) padding = widget.padding;
  if (widget is ListView) padding = widget.padding;
  final render = element.renderObject;
  if (padding == null && render is RenderPadding) padding = render.padding;
  if (padding == null) return null;
  final direction = Directionality.maybeOf(element) ?? TextDirection.ltr;
  final resolved = padding.resolve(direction);
  if (resolved.left == 0 && resolved.top == 0 &&
      resolved.right == 0 && resolved.bottom == 0) {
    return null;
  }
  return [resolved.left, resolved.top, resolved.right, resolved.bottom];
}
