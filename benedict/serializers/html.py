from __future__ import annotations

from xml.parsers.expat import ExpatError

try:
    from bs4 import BeautifulSoup
    from bs4.dammit import EntitySubstitution
    from bs4.formatter import HTMLFormatter

    html_installed = True
except ModuleNotFoundError:  # pragma: no cover
    html_installed = False

from typing import Any, NoReturn

from benedict.extras import require_html
from benedict.serializers.abstract import AbstractSerializer
from benedict.serializers.xml import XMLSerializer


class HTMLSerializer(AbstractSerializer[str, dict[str, Any]]):
    """
    This class describes a html serializer.
    """

    def __init__(self) -> None:
        super().__init__(
            extensions=[
                "html",
            ],
        )

    def decode(self, s: str, **kwargs: Any) -> dict[str, Any]:
        require_html(installed=html_installed)
        html_content = s
        soup = BeautifulSoup(html_content, "html.parser")
        xml_content = soup.prettify()
        xml_serializer = XMLSerializer()
        try:
            data = xml_serializer.decode(xml_content)
        except ExpatError:
            xml_formatter = HTMLFormatter(
                entity_substitution=EntitySubstitution.substitute_xml,
                cdata_containing_tags=[],
            )
            xml_content = soup.prettify(formatter=xml_formatter)
            data = xml_serializer.decode(xml_content)
        return data

    def encode(self, d: dict[str, Any], **kwargs: Any) -> NoReturn:
        raise NotImplementedError
