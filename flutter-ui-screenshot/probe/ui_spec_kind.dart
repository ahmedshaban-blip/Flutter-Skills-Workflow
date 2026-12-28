// What an element is, from the widget that built it and the render object
// behind it. Kinds are the closed set the spec format uses.
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

/// The kind of one element: text, box, row, col, stack, scroll, image, icon,
/// input, button, divider, spacer, canvas or unknown.
String specKindOf(Widget widget, RenderObject? render) {
  if (widget is Text || widget is RichText || widget is SelectableText) {
    return 'text';
  }
  if (widget is EditableText || widget is TextField || widget is TextFormField) {
    return 'input';
  }
  if (widget is Icon) return 'icon';
  if (widget is Image || widget is FadeInImage) return 'image';
  if (widget is Divider || widget is VerticalDivider) return 'divider';
  if (widget is SizedBox || widget is LimitedBox || widget is Spacer) {
    return 'spacer';
  }
  if (widget is Flex) {
    return widget.direction == Axis.horizontal ? 'row' : 'col';
  }
  if (widget is Stack || widget is IndexedStack || widget is Overlay) {
    return 'stack';
  }
  if (specIsScrollable(widget)) return 'scroll';
  if (specIsInteractive(widget)) return 'button';
  if (render is RenderCustomPaint && render is! RenderParagraph) {
    return 'canvas';
  }
  return 'box';
}

/// Whether this element is something a person can act on.
bool specIsInteractive(Widget widget) {
  return widget is ButtonStyleButton ||
      widget is IconButton ||
      widget is FloatingActionButton ||
      widget is CupertinoButton ||
      widget is InkWell ||
      widget is GestureDetector ||
      widget is ListTile ||
      widget is Checkbox ||
      widget is Switch ||
      widget is Radio ||
      widget is Chip ||
      widget is ToggleButtons ||
      widget is DropdownButton ||
      widget is PopupMenuButton;
}

/// Whether this element scrolls its children.
bool specIsScrollable(Widget widget) {
  return widget is Scrollable ||
      widget is ListView ||
      widget is GridView ||
      widget is SingleChildScrollView ||
      widget is CustomScrollView ||
      widget is PageView;
}
