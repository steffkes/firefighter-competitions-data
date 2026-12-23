from util import Spider, ParticipantItem
import scrapy
import re


class CompetitionSpider(Spider):
    name = __name__

    race_id = "199ED82D5A"

    def start_requests(self):
        # the portal does not publish any remaining places, hence no slots
        yield scrapy.FormRequest(
            method="GET",
            url="https://anmeldung.laufauswertung.com/Anmeldung/get_startlist.php",
            formdata={"VID": self.race_id, "reg": "1"},
            callback=self.parse_starters,
        )

    def parse_starters(self, response):
        for name in extractNames(response):
            yield ParticipantItem(competition_id=self.competition_id, names=[name])


def fixName(name):
    return " ".join(" ".join(reversed(name.split(","))).split())


def extractNames(response):
    # the page consists of two concatenated documents, the parser would stop at
    # the end of the first one
    page = scrapy.Selector(text=response.text.replace("</html>", ""))
    rows = page.css("span[id^='line']")

    # the list covers both Tower-Run and Feuerwehr-Lauf, as does its total. An
    # unknown event is answered with status 200 as well, but lacks the entries
    total = re.search(r"\d+", page.css("#div_sum").xpath("string()").get(""))
    if not rows or not total or len(rows) != int(total.group()):
        raise ValueError(
            "found %d of %s entries" % (len(rows), total and total.group())
        )

    return [
        fixName(row.css("[name='sp3']::text").get())
        for row in rows
        if row.css("[name='sp5']::text").get("").strip() == "Feuerwehr-Lauf"
    ]


import pytest


@pytest.mark.parametrize(
    "input,output",
    [
        ("Fröhlich, Tobias", "Tobias Fröhlich"),
        ("Engelhardt, Franz Armin", "Franz Armin Engelhardt"),
        ("Laaser, Jean-Pierre ", "Jean-Pierre Laaser"),
    ],
)
def test_fixName(input, output):
    assert fixName(input) == output


def build_response(total, entries):
    rows = "".join(
        "<span id='line%d'><div name='sp1'>%d</div><div name='sp3'>%s</a></div>"
        "<div name='sp5'>%s</div></span>" % (id, id, name, distance)
        for id, (name, distance) in enumerate(entries)
    )
    return scrapy.http.HtmlResponse(
        "https://example.org",
        body="<html><head></head></html><html><div name='sp5'>Strecke</div>%s%s</html>"
        % (rows, total),
        encoding="utf8",
    )


entries = [
    ("Woythe, Sandy", "Tower-Run"),
    ("T&auml;nzer, Mirko", "Feuerwehr-Lauf"),
]


def test_extractNames():
    response = build_response("<div id='div_sum'><b>2 Meldungen</b></div>", entries)
    assert extractNames(response) == ["Mirko Tänzer"]


@pytest.mark.parametrize(
    "total,entries",
    [
        ("<div id='div_sum'><b>3 Meldungen</b></div>", entries),
        ("<div id='div_sum'><b>0 Meldungen</b></div>", []),
        ("", entries),
        ("", []),
    ],
)
def test_extractNames_incomplete(total, entries):
    with pytest.raises(ValueError):
        extractNames(build_response(total, entries))
