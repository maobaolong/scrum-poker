"""Web addresses in ticket text become links (issue #56), in a real browser.

Cases JC-21 and JC-22, on a copy of the fake backlog whose first ticket holds addresses.
"""

import json

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import BACKLOG, Table, serve
from tests.e2e.test_phone_e2e import as_phone, open_menu

DESIGN = "https://example.com/designs/order-confirmation?v=2"
LONG = "https://example.com/" + "a-very-long-path-segment/" * 8 + "end"


def with_addresses() -> list[dict]:
    backlog = json.loads(BACKLOG.read_text())
    first = next(t for t in backlog if t["key"] == "SHOP-134")
    first["summary"] = f"Order confirmation page redesign, mock-up at {DESIGN}"
    first["rendered_description"] = (
        f"<p>See {DESIGN}. Long one: {LONG}</p>"
        '<p>Jira linked <a href="https://example.com/spec">the spec</a> already.</p>'
        "<p>Never javascript:alert(1) or data:text/html,hi, nor ftp://example.com/x.</p>"
        "<pre>curl https://example.com/in-code</pre>"
    )
    return backlog


@pytest.fixture
def linked(browser, tmp_path):
    with serve(tmp_path, backlog=with_addresses()) as base:
        table = Table(browser, base)
        yield table
        table.close()


def test_jc21_addresses_in_the_summary_and_description_are_links(linked):
    ana = linked.join("Ana")
    card = ana.page.get_by_role("region", name="Current ticket")

    heading = card.get_by_role("heading", name="Order confirmation page redesign")
    in_title = heading.get_by_role("link", name=DESIGN)
    expect(in_title).to_have_attribute("href", DESIGN)
    expect(in_title).to_have_attribute("target", "_blank")
    expect(in_title).to_have_attribute("rel", "noopener noreferrer")

    card.get_by_role("button", name="Show more").click()
    description = card.locator("#ticket-description")
    # The sentence's full stop is not part of the address.
    expect(description.get_by_role("link", name=DESIGN, exact=True)).to_have_attribute(
        "href", DESIGN
    )
    expect(description.get_by_role("link", name=LONG)).to_have_attribute("href", LONG)
    expect(description.get_by_role("link", name="the spec")).to_have_attribute(
        "href", "https://example.com/spec"
    )
    # Only http and https become links; code stays as it is.
    expect(description.locator("a")).to_have_count(3)
    expect(description.get_by_text("javascript:alert(1)")).to_be_visible()

    # On a phone, the long address wraps instead of widening the card.
    as_phone(ana)
    width = ana.page.evaluate("document.documentElement.scrollWidth")
    assert width <= ana.page.viewport_size["width"]


def test_jc22_remote_view_links_an_address_in_the_summary(linked):
    linked.join("Fay", facilitator=True)
    ana = linked.join("Ana")
    as_phone(ana)
    open_menu(ana).get_by_role("menuitemcheckbox", name="Remote view").click()
    remote = ana.page.get_by_role("region", name="Remote view")
    link = remote.get_by_role("heading").get_by_role("link", name=DESIGN)
    expect(link).to_have_attribute("href", DESIGN)
    expect(link).to_have_attribute("rel", "noopener noreferrer")
