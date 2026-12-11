import re
import xml.etree.ElementTree as ET

MAX_SVG_BYTES = 64 * 1024

_FORBIDDEN_TAGS = {"script", "foreignobject", "iframe", "object", "embed", "audio", "video"}
_EVENT_ATTR_RE = re.compile(r"^on[a-z]+$", re.IGNORECASE)
_DANGEROUS_URI_RE = re.compile(r"(javascript:|data:text/html|vbscript:|https?://)", re.IGNORECASE)


def sanitize_and_validate_svg(svg_text: str) -> str:
    """Validate and sanitize an uploaded SVG string.

    Rejects scripts, event handlers, foreignObject, and external resource URLs.
    """
    raw = svg_text.strip()
    if not raw:
        raise ValueError("SVG content cannot be empty")
    if len(raw.encode("utf-8")) > MAX_SVG_BYTES:
        raise ValueError("SVG exceeds maximum allowed size (64 KB)")

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError(f"Malformed SVG XML: {exc}")

    root_tag = root.tag.split("}")[-1].lower()
    if root_tag != "svg":
        raise ValueError("Root element must be <svg>")

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag in _FORBIDDEN_TAGS:
            raise ValueError(f"Forbidden SVG element: <{tag}>")

        for attr_name, attr_val in list(elem.attrib.items()):
            local_attr = attr_name.split("}")[-1]
            if _EVENT_ATTR_RE.match(local_attr):
                raise ValueError(f"Forbidden inline event handler: {local_attr}")
            if _DANGEROUS_URI_RE.search(attr_val or ""):
                raise ValueError(f"Forbidden URI reference in attribute '{local_attr}'")

    return raw
